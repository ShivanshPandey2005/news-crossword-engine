"""Small text helpers shared by both agents."""
import math, re
from collections import Counter

STOP = set("""a an and are as at be been but by can could did do does for from had has have he her him his how
i if in into is it its may more most new no not now of off on one or our out over said says she so some than that
the their them then there these they this those to too two up was we were what when where which who whom whose why
will with would you your after before about against amid all also just only very during under between while per via
get gets got make makes made take takes took come comes came year years day days time first last week month today
rs mr mrs ms news18 according told showsha cnn exclusive ians pti ani""".split())


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("’s", "").replace("'s", ""))


def stem(w):
    for suf in ("ings", "ing", "ers", "ies", "ed", "er", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def content(s):
    return [stem(w) for w in tokens(s) if w not in STOP and len(w) > 1]


class Recall:
    """BM25 over passages: which things I have read does this clue remind me of?"""
    def __init__(self, passages):
        self.passages = passages
        self.tf = [Counter(content(p)) for p in passages]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / max(len(self.len), 1) or 1
        df = Counter(w for t in self.tf for w in t)
        self.idf = {w: math.log(1 + (len(passages) - n + .5) / (n + .5)) for w, n in df.items()}

    def top(self, query, k):
        q = set(content(query))
        scored = []
        for i, t in enumerate(self.tf):
            s = sum(self.idf[w] * t[w] * 2.2 / (t[w] + 1.2 * (.25 + .75 * self.len[i] / self.avg))
                    for w in q if w in t)
            if s > 0:
                scored.append((s, i))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [(s, self.passages[i]) for s, i in scored[:k]]
