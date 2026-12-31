"""Creator agent: day's news -> clue pool -> best-balanced 9x9 puzzle -> learn from the plays.

The model writes clues at three levels; it does not decide difficulty for a persona. That is learned:
state["rows"] holds every (persona, clue features, solved?) outcome so far, learner.py turns it into
solve chances, and the planner picks words, clue levels and layout to land every persona on 5-6.
"""
import json, math, random, re
from collections import Counter
from . import grid, learner, llm
from .text import STOP, content, stem, tokens

ARTICLES_PER_TOPIC = 7
KINDS = ("easy", "tricky", "hard")
GRIM = re.compile(r"\b(dies|dead|death|kill|murder|toll|blast|crash|accident|tragedy|bodies|body|funeral|"
                  r"assault|terror|stabbed|shot|suicide|drown)", re.I)     # not crossword material
SCHEMA = {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {
    "type": "object", "required": ["article", "answer", "easy_clue", "tricky_clue", "hard_clue"],
    "properties": {"article": {"type": "integer"}, **{k: {"type": "string"} for k in ("answer", "easy_clue", "tricky_clue", "hard_clue")}}}}}}
WRITE = """You write a fun daily news crossword. From EACH article below, pick 3 different answers and write three clues for each.

Answer: ONE word from that article's allowed list, 3 to 9 letters. Best: a surname, place, team, film,
company or a concrete, vivid noun; at least two of the three should be names when the list allows. Avoid dull general words such as CONCERNS, ISSUES, CHANGES, REPORT, SCORES.
easy_clue: uses the main fact in the headline, so someone who saw only the headline can get it.
tricky_clue: uses a detail from the article body that only a reader of the full article knows.
hard_clue: 4 to 7 words, sly, built on a small detail deep in the text. NEVER say what kind of thing the answer is
(no "city", "party", "player", "appliance", "profession") and no famous names. A careful reader smiles; anyone who
did not read the article is stuck. Good: "Too small for the winner's trophy" for FRIDGE; "Stayed away on Sunday" for a
party that skipped a meeting; "He made 33 off 23" for a batter. Bad: "Kitchen appliance joked about by winner";
"Carter spot for unusual present" (nobody can parse it).
Each clue: 4 to 12 words, specific to this story, true, points to exactly one answer, never contains the answer.
Write clues as a newspaper crossword would: a short natural phrase that could replace the answer, matching it in
number and word class. Good: "Bengal town where a coal mine flooded" for ASANSOL; "Trophy India's women refused to
collect" for CUP. Bad: "India announced changes for this one". Never refer to the answer as "one", "ones" or "this".
{articles}"""
ARTICLE = """### Article {id}
Headline: {title}
Allowed answers: {allowed}
Text: {body}
"""
VERIFY = """Below are news articles, each followed by numbered crossword clues. For every clue give the single best
answer: one word that appears in that article, with the stated number of letters. If a clue is false, answer "NONE". Also act as a strict puzzle editor and give each
clue a score from 1 to 5: 5 = vivid, precise and satisfying once solved; 3 = printable; 1 = vague, clumsy, trivial, or
the answer is a dull general word.

{clues}"""
VSCHEMA = {"type": "object", "required": ["answers"], "properties": {"answers": {"type": "array", "items": {
    "type": "object", "required": ["number", "answer", "score"],
    "properties": {"number": {"type": "integer"}, "score": {"type": "integer"}, "answer": {"type": "string"}}}}}}


class Item:
    """One candidate answer with its clue options."""
    def __init__(self, answer, article, topic):
        self.answer, self.article, self.topic = answer, article, topic
        self.clues = []                                # [{"text", "kind", "x"}]


def new_state():
    return {"rounds_seen": 0, "rows": []}


# ---------- 1. candidates ----------

def allowed_answers(a):
    """Words the model may choose, taken from the text itself, so every answer is in the news."""
    text = a["title"] + " " + a["body"]
    words = re.findall(r"(?<![\w'’-])[A-Za-z]{3,9}(?![\w'’-])", text)
    lower = Counter(w for w in words if w.islower())
    count = Counter(w.lower() for w in words)
    title = set(tokens(a["title"]))
    score = {}
    for w, n in count.items():
        if w in STOP or (w not in title and n < 2):
            continue
        name = not lower[w]
        if name:                                           # skip half a name: SRI (Lanka), YUNG (DSA)
            after = re.findall(rf"\b(?i:{w})\b(?:\s+([A-Z]\w+))?", a["body"])
            follower = Counter(filter(None, after)).most_common(1)
            if follower and follower[0][1] > 0.5 * len(after):
                continue
        if not name and (len(w) < 4 or w.endswith(("ly", "ing", "ed"))):
            continue
        score[w] = n + 3 * (w in title) + 2 * name
    return sorted(score, key=lambda w: (-score[w], w))[:16], {w for w in score if not lower[w]}


def clue_ok(clue, answer, a):
    """Cheap checks a small model often fails: leaks, padding and invented facts."""
    ws = tokens(clue)
    if not 4 <= len(ws) <= 16 or "___" in clue or GRIM.search(clue):
        return False
    if answer.lower() in re.sub(r"[^a-z]", "", clue.lower()) or stem(answer.lower()) in map(stem, ws):
        return False
    src = set(tokens(a["title"] + " " + a["body"]))
    names = tokens(" ".join(re.findall(r"(?<!^)\b[A-Z][\w'’]+", clue)))
    if re.search(r"\b(this|ones?)\b(?! (day|run|year|week|month|of))", clue, re.I):
        return False                                   # "...for this one": filler instead of a definition
    return all(w in src for w in names + [w for w in ws if w.isdigit()])


def features(clue, answer, a, is_name, kind):
    title, cw = set(content(a["title"])), content(clue)
    share = lambda s: sum(w in s for w in cw) / max(len(cw), 1)
    # own_topic (index 1) depends on the persona and crossed_letters (last) on the grid: filled in later.
    return [1.0, 0.0, float(answer.lower() in tokens(a["title"])), share(title), float(is_name),
            float(kind == "easy"), float(kind == "hard"), 0.0]


def candidates(edition):
    arts = []
    for topic in ("sports", "entertainment", "current_affairs"):
        arts += [a for a in edition if a["topic"] == topic and not GRIM.search(a["title"])][:ARTICLES_PER_TOPIC]
    allowed = {a["id"]: allowed_answers(a) for a in arts}
    byid, items = {a["id"]: a for a in arts}, {}
    for i in range(0, len(arts), llm.BATCH):
        batch = arts[i:i + llm.BATCH]
        text = "\n".join(ARTICLE.format(id=a["id"], title=a["title"], body=a["body"][:1600],
                                        allowed=", ".join(allowed[a["id"]][0])) for a in batch)
        r = llm.ask(WRITE.format(articles=text), SCHEMA, llm.CREATOR,
                    temperature=0.4, max_tokens=400 if len(batch) == 1 else 20000, need="items")
        for it in r.get("items") or []:
            a = byid.get(it.get("article")) if len(batch) > 1 else batch[0]
            word = str(it.get("answer", "")).strip().lower()
            if not a or word not in allowed[a["id"]][0] or word.upper() in items:
                continue
            item = Item(word.upper(), a["id"], a["topic"])
            for kind in KINDS:
                clue = str(it.get(kind + "_clue", "")).strip().rstrip(".")
                if clue_ok(clue, word, a):
                    item.clues.append({"text": clue, "kind": kind,
                                       "x": features(clue, word, a, word in allowed[a["id"]][1], kind)})
            if item.clues:
                items[item.answer] = item
    return list(items.values())


# ---------- 2. choose words, clues and layout together ----------

SAMPLES = 12


class Planner:
    """Scores a grid by the chance that each persona solves 5-6, averaged over plausible learned weights.
    Averaging matters: if "hard clues are a coin toss" may be wrong, a puzzle of only hard clues is a gamble."""

    def __init__(self, model):
        self.model, self.weights, self.memo = model, learner.sample(model, SAMPLES), {}

    def base(self, item, clue):
        key = id(clue)
        if key not in self.memo:
            self.memo[key] = [[learner.logit(w, who, self.x(item, clue, who, 0.0)) for w in self.weights]
                              for who in learner.PERSONAS]
        return self.memo[key]

    @staticmethod
    def x(item, clue, who, crossed):
        return clue["x"][:1] + [float(item.topic == learner.OWN[who])] + clue["x"][2:-1] + [crossed]

    def choose(self, placed):
        """Best clue level per word by coordinate ascent. Returns (value, picks, crossed fractions)."""
        crossed = []
        spans = [{(r + dr * i, c + dc * i) for i in range(len(it.answer))} for it, r, c, dr, dc in placed]
        for k, mine in enumerate(spans):
            crossed.append(len(mine & set().union(*spans[:k], *spans[k + 1:])) / len(mine))
        p = [[[[learner.sigmoid(z + w[learner.N - 1] * crossed[k]) for z, w in zip(row, self.weights)]
               for row in self.base(it[0], c)] for c in it[0].clues] for k, it in enumerate(placed)]

        def value(pick):
            v = sum(math.log(1e-4 + sum(learner.in_band([p[k][j][q][s] for k, j in enumerate(pick)])
                                        for s in range(SAMPLES)) / SAMPLES) for q in range(3))
            return v + 0.06 * sum(it[0].clues[j]["score"] for it, j in zip(placed, pick))

        # Start from an arbitrary mix, so a creator with no knowledge still tries every kind of clue.
        pick = [sum(map(ord, it[0].answer)) % len(it[0].clues) for it in placed]
        best, improved = value(pick), True
        while improved:
            improved = False
            for k in range(len(placed)):
                for j in range(len(p[k])):
                    if j != pick[k]:
                        alt = pick[:k] + [j] + pick[k + 1:]
                        v = value(alt)
                        if v > best + 1e-9:
                            best, pick, improved = v, alt, True
        return best, pick, crossed

    def score(self, placed, cells):
        topics = Counter(w[0].topic for w in placed)
        if min(topics[t] for t in learner.OWN.values()) < 2:
            return -99.0
        crossings = sum(len(w[0].answer) for w in placed) - len(cells)
        names = sum(w[0].clues[0]["x"][4] for w in placed)
        return self.choose(placed)[0] + 0.08 * crossings + 0.06 * min(names, 5)


def verify(items, byid):
    """Open-book check, before planning: with the article in hand, does each clue lead back to its answer?
    Clues that do not, or that an editor would not print, are dropped."""
    arts = {}
    for it in items:
        arts.setdefault(it.article, []).extend((it, c) for c in it.clues)
    groups, size = list(arts.items()), 7 if llm.BATCH > 1 else 1
    for i in range(0, len(groups), size):
        n, key, text = 0, {}, ""
        for art, clues in groups[i:i + size]:
            a = byid[art]
            text += f"### Article: {a['title']}\n{a['body'][:1600]}\n"
            for it, c in sorted(clues, key=lambda ic: ic[1]["text"]):      # order gives nothing away
                n += 1
                key[n] = (it, c)
                text += f"Clue {n}: {c['text']} ({len(it.answer)} letters)\n"
        r = llm.ask(VERIFY.format(clues=text), VSCHEMA, llm.CHECKER, max_tokens=400 if size == 1 else 16000,
                    need="answers")
        got = {x.get("number"): (re.sub(r"[^A-Z]", "", str(x.get("answer", "")).upper()), x.get("score") or 1)
               for x in r["answers"]}
        for n, (it, c) in key.items():
            answer, c["score"] = got.get(n, ("", 1))
            if answer != it.answer or c["score"] < 3:
                it.clues.remove(c)
    return [it for it in items if it.clues]


def create(edition, day, puzzle_id, state, seed=0, tries=2500, pool=None):
    """Returns (puzzle without plays, private notes used for learning). pool: checked clues saved by an earlier run."""
    rng = random.Random(f"{day}-{seed}")
    planner = Planner(learner.fit(state["rows"]))
    byid = {a["id"]: a for a in edition}
    if pool:
        items, written = [], pool["clues_written"]
        for answer, article, topic, clues in pool["items"]:
            items.append(Item(answer, article, topic))
            items[-1].clues = clues
    else:
        items = candidates(edition)
        written = sum(len(i.clues) for i in items)
        items = verify(items, byid)
    best, tried = grid.search(items, planner.score, tries, rng)
    if best is None or best[0] < -90:
        raise RuntimeError(f"no valid grid from {len(items)} candidates")
    _, placed, cells = best
    _, pick, crossed = planner.choose(placed)
    rows, ids = grid.number(placed, cells)
    index = {id(w[0]): k for k, w in enumerate(placed)}
    words, notes = [], {}
    for wid, (item, r, c, dr, dc) in ids.items():
        k = index[id(item)]
        a, clue = byid[item.article], item.clues[pick[k]]
        words.append({"id": wid, "direction": "down" if dr else "across", "row": r + 1, "col": c + 1,
                      "answer": item.answer, "clue": clue["text"], "topic": item.topic,
                      "source": {"title": a["title"], "url": a["url"], "published_date": day}})
        x = {who: Planner.x(item, clue, who, crossed[k]) for who in learner.PERSONAS}
        notes[wid] = {"kind": clue["kind"], "x": x,
                      "p": {who: round(learner.predict(planner.model, who, x[who]), 2) for who in x}}
    puzzle = {"puzzle_id": puzzle_id, "news_date": day, "grid": rows, "words": words, "plays": []}
    return puzzle, {"words": notes, "clues_written": written, "grids_tried": tried,
                    "pool": {"clues_written": written, "items": [[i.answer, i.article, i.topic, i.clues] for i in items],
                             "articles": [{k: byid[n][k] for k in ("id", "title", "url")} for n in sorted({i.article for i in items})]},
                    "clues_verified": sum(len(i.clues) for i in items),
                    "expected": {who: round(sum(n["p"][who] for n in notes.values()), 1) for who in learner.PERSONAS}}


# ---------- 3. learn from the plays ----------

# Typical words, used only to describe in plain English what a change in weights means.
TYPICAL = {f"{kind} clue on {'their own' if own else 'another'} topic": [1.0, own, 0.5, 0.3, 0.5, float(kind == "easy"),
           float(kind == "hard"), 0.3] for kind in KINDS for own in (1.0, 0.0)}
TYPICAL["answer printed in the headline"] = [1.0, 0.33, 1.0, 0.3, 0.5, 0.33, 0.33, 0.3]
TYPICAL["answer only in the article body"] = [1.0, 0.33, 0.0, 0.3, 0.5, 0.33, 0.33, 0.3]
TYPICAL["answer is a name"] = [1.0, 0.33, 0.5, 0.3, 1.0, 0.33, 0.33, 0.3]
TYPICAL["answer is an ordinary word"] = [1.0, 0.33, 0.5, 0.3, 0.0, 0.33, 0.33, 0.3]


def beliefs(model):
    return {k: sum(learner.predict(model, who, x) for who in learner.PERSONAS) / 3 for k, x in TYPICAL.items()}


def learn(state, puzzle, notes):
    """Update the state using only the plays. Returns (new state, plain-English list of changes)."""
    new = json.loads(json.dumps(state))
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    changes = []
    for play in puzzle["plays"]:
        who, got = play["persona"], {}
        for at in play["attempts"]:
            got[at["word"]] = got.get(at["word"], False) or at["guess"] == answers[at["word"]]
        for wid, ok in got.items():                    # words never reached after giving up tell us nothing
            new["rows"].append([who, notes["words"][wid]["x"][who], int(ok)])
        n = play["words_solved"]
        verdict = "on target" if n in (5, 6) else "too hard" if n < 5 else "too easy"
        changes.append(f"{who}: predicted {notes['expected'][who]}, solved {n} ({verdict})"
                       + (", gave up early" if play["gave_up"] else ""))
    new["rounds_seen"] += 1
    old, now = beliefs(learner.fit(state["rows"])), beliefs(learner.fit(new["rows"]))
    for k in sorted(now, key=lambda k: -abs(now[k] - old[k]))[:4]:
        changes.append(f"Changed its estimate for \"{k}\": {old[k]:.0%} -> {now[k]:.0%} chance of being solved")
    return new, changes
