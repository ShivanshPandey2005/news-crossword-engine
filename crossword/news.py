"""One day's news, from News18's public dated sitemap (robots.txt allows it).

An "edition" is a fixed set of that day's articles. The creator writes from it and
the personas read it, so a puzzle can never depend on a story nobody could have seen.
Editions are cached in data/news/ (git-ignored: article text is not ours to republish).
"""
import html, json, re, urllib.error, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CACHE = Path("data/news")
SITEMAP = "https://www.news18.com/commonfeeds/v1/eng/sitemap/daily/{}.xml"
AGENT = {"User-Agent": "crossword-engine/0.1"}
PER_TOPIC = 14
OFFLINE = "To check the submitted run with no network and no key: python run.py replay"
TOPIC = {"cricket": "sports", "sports": "sports", "football": "sports",
         "movies": "entertainment", "entertainment": "entertainment", "music": "entertainment",
         "india": "current_affairs", "world": "current_affairs", "business": "current_affairs",
         "tech": "current_affairs", "politics": "current_affairs", "elections": "current_affairs"}
# Not news, or no readable text: live tickers, listicles, betting tips, rape/suicide reports etc.
SKIP = re.compile(r"live|video|photo|horoscope|lottery|dream11|prediction|watch-|wishes|quotes|"
                  r"how-to|rape|suicide|molest|sexual|bikini|sexy|porn|gold-rate|petrol|box-office-day|"
                  r"streaming|playing-xi|weather-today|explained|quiz|wordle|under-rs|doorbell|best-deals|amazon-sale", re.I)
WORD = re.compile(r"[a-z]{4,}")


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
        return r.read().decode("utf-8", "ignore")


def _article(url):
    for block in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", _get(url), re.S):
        try:
            data = json.loads(block, strict=False)
        except ValueError:
            continue
        for x in data if isinstance(data, list) else [data]:
            if isinstance(x, dict) and x.get("@type") == "NewsArticle" and x.get("articleBody"):
                text = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(x[k]))).encode("utf-8", "ignore").decode().strip()
                return {"title": text("headline"), "body": text("articleBody"),
                        "published": x.get("datePublished", "")}


def _try_article(url):
    try:
        return _article(url)
    except Exception:
        return None                                        # one dead page must not sink the day


def edition(day, log=print):
    """Return [{id, topic, title, body, url}] for an ISO date, fetching it once."""
    path = CACHE / f"{day}.json"
    if path.exists():
        return json.loads(path.read_text())
    try:
        sitemap = _get(SITEMAP.format(day))
    except urllib.error.URLError as err:                   # 403 from some networks, or no network at all
        raise SystemExit(f"Could not get the news for {day} from News18 ({err}).\n{OFFLINE}") from None
    urls = re.findall(r"<loc>\s*(?:<!\[CDATA\[)?\s*(https?://[^<\]\s]+)", sitemap)
    pools = {}
    for u in dict.fromkeys(urls):
        parts = u.split("/")
        topic = TOPIC.get(parts[3])
        if topic and not SKIP.search(u):
            pools.setdefault(topic, []).append((u, set(WORD.findall(parts[-1]))))
    # Big stories get several articles: rank by how often a slug's words recur across the day.
    df = Counter(w for pool in pools.values() for _, ws in pool for w in ws)
    out = []
    for topic, pool in sorted(pools.items()):
        pool.sort(key=lambda p: -sum(min(df[w], 6) - 1 for w in p[1]) / (len(p[1]) or 1))
        picked, uses = [], Counter()
        for url, words in pool:                            # drop near-duplicates of a story we have
            saga = max((uses[w] for w in words if len(w) > 4), default=0)
            if saga < 3 and all(len(words & k) <= 0.4 * len(words) for _, k in picked):
                picked.append((url, words))
                uses.update(words)                         # at most 3 stories on any one saga
        picked = [u for u, _ in picked[:PER_TOPIC + 5]]    # a few spares for unusable pages
        with ThreadPoolExecutor(4) as pool4:               # four at a time: quick but polite
            found = list(pool4.map(_try_article, picked))
        good = [(u, a) for u, a in zip(picked, found)
                if a and a["published"][:10] == day and len(a["body"]) > 500]
        for url, a in good[:PER_TOPIC]:
            out.append({"id": len(out), "topic": topic, "title": a["title"], "body": a["body"], "url": url})
    if len(out) < 20:
        raise RuntimeError(f"only {len(out)} usable articles for {day}; News18 may be refusing this network.\n{OFFLINE}")
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    log(f"{day}: {len(out)} articles {dict(Counter(a['topic'] for a in out))}")
    return out
