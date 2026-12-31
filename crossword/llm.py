"""One function: ask(prompt, schema) -> dict. Local Ollama by default, or any
OpenAI-compatible API if LLM_BASE_URL is set. Replies are cached by exact request."""
import hashlib, json, os, re, time, urllib.error, urllib.request
from pathlib import Path

if Path(".env").exists():               # KEY=value lines; the file is git-ignored
    for line in Path(".env").read_text().splitlines():
        k, eq, v = line.partition("=")
        if eq and not k.strip().startswith("#") and v.strip():
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

CREATOR = os.getenv("CREATOR_MODEL", "llama3.2:3b")
PLAYER = os.getenv("PLAYER_MODEL", "granite4:3b")
CHECKER = os.getenv("CHECKER_MODEL", CREATOR)        # open-book clue checks
BASE, KEY = os.getenv("LLM_BASE_URL"), os.getenv("LLM_API_KEY", "")
OLLAMA = os.getenv("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
BATCH = 100 if BASE else 1              # articles per clue-writing request; small local models need one
CACHE = Path("data/llm")
SAVED = Path("replies.json")            # replies from the submitted run, so it can be repeated without a key
_saved = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}


def ask(prompt, schema, model, temperature=0.0, seed=0, max_tokens=700, need=None):
    """need: a key that must be present and non-empty; a reply without it is garbled, so ask again."""
    for _ in range(4):
        out = _ask(prompt, schema, model, temperature, seed, max_tokens)
        if need is None or out.get(need):
            return out
    raise RuntimeError(f"{model} returned no usable '{need}' after 4 tries")


def _ask(prompt, schema, model, temperature, seed, max_tokens):
    if BASE:                           # hosted APIs differ in schema support, so also say it in words
        prompt += "\n\nReply with only a JSON object matching this schema: " + json.dumps(schema)
    msgs = [{"role": "user", "content": prompt}]
    if BASE:
        url = BASE.rstrip("/") + "/chat/completions"
        body = {"model": model, "messages": msgs, "temperature": temperature,
                "max_tokens": max(4000, max_tokens), "reasoning_effort": "low",     # thinking counts as output on hosted models
                "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "schema": schema}}}
    else:
        url = OLLAMA + "/api/chat"
        body = {"model": model, "messages": msgs, "stream": False, "format": schema, "think": False,
                "keep_alive": "10m", "options": {"temperature": temperature, "seed": seed,
                                                 "num_ctx": 4096, "num_predict": max_tokens}}
    data = json.dumps(body, sort_keys=True).encode()
    path = CACHE / (hashlib.sha256(url.encode() + data).hexdigest()[:32] + ".json")
    if path.exists():
        return json.loads(path.read_text())
    if path.stem in _saved:
        return json.loads(json.dumps(_saved[path.stem]))
    if BASE and not KEY:
        raise SystemExit("LLM_API_KEY is empty: paste your key into .env")
    head = {"Content-Type": "application/json", "User-Agent": "crossword-engine/0.1"}
    if BASE and KEY:
        head["Authorization"] = "Bearer " + KEY
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, head), timeout=75 if max_tokens < 1000 else 200) as r:
                reply = json.loads(r.read())
            break
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "ignore")
            wait = re.search(r'"retryDelay":\s*"(\d+)', detail)
            wait = int(wait[1]) + 1 if wait else 2 ** attempt * 3
            if err.code == 400 and "temperature" in body:   # some models refuse these options
                body = {k: v for k, v in body.items() if k not in ("temperature", "response_format", "reasoning_effort")}
                data = json.dumps(body, sort_keys=True).encode()
            elif err.code in (429, 500, 502, 503, 529) and attempt < 7 and wait <= 90 and "PerDay" not in detail:
                time.sleep(wait)
            else:
                quota = re.search(r'"quotaId":\s*"([^"]+)', detail)
                raise RuntimeError(f"{model}: HTTP {err.code} {quota[1] if quota else detail[:200]}") from None
        except (TimeoutError, urllib.error.URLError):
            if attempt == 7:
                raise
            time.sleep(3)
    text = (reply["choices"][0]["message"]["content"] or "") if BASE else reply["message"]["content"]
    try:
        out = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except ValueError:
        out = {}                       # truncated or malformed: not cached; ask() retries if it matters
    CACHE.mkdir(parents=True, exist_ok=True)
    if out:
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(out))
        tmp.replace(path)              # never leaves a half-written reply behind
    return out
