"""Fit 8 connected words into 9x9 with no accidental words. Random restarts, best score wins."""

SIZE, WORDS = 9, 8


def _fits(cells, word, r, c, dr, dc):
    """Number of crossings if the placement is legal, else -1."""
    n = len(word)
    if r < 0 or c < 0 or r + dr * (n - 1) >= SIZE or c + dc * (n - 1) >= SIZE:
        return -1
    if (r - dr, c - dc) in cells or (r + dr * n, c + dc * n) in cells:
        return -1
    cross, last = 0, -2
    for i, ch in enumerate(word):
        y, x = r + dr * i, c + dc * i
        have = cells.get((y, x))
        if have is None:
            if (y + dc, x + dr) in cells or (y - dc, x - dr) in cells:
                return -1                              # would touch a neighbour side by side
        elif have != ch:
            return -1
        elif last == i - 1:
            return -1                                  # lying on top of a word in the same direction
        else:
            cross, last = cross + 1, i
    return cross if cross < n else -1


def build(items, rng):
    """One random attempt. items: objects with .answer and .article. Returns [(item, r, c, dr, dc)]."""
    pool = items[:]
    rng.shuffle(pool)
    first = pool.pop()
    dr, dc = rng.choice([(0, 1), (1, 0)])
    room = SIZE - len(first.answer)
    r = rng.randint(0, room) if dr else rng.randint(0, 8)
    c = rng.randint(0, room) if dc else rng.randint(0, 8)
    placed, cells = [(first, r, c, dr, dc)], {}
    cells.update({(r + dr * i, c + dc * i): ch for i, ch in enumerate(first.answer)})
    used = {first.article}
    for item in pool:
        if item.article in used:                       # one word per story keeps the puzzle varied
            continue
        best = None
        for (y, x), ch in cells.items():
            for i, a in enumerate(item.answer):
                if a != ch:
                    continue
                for dr, dc in ((0, 1), (1, 0)):
                    n = _fits(cells, item.answer, y - dr * i, x - dc * i, dr, dc)
                    if n > 0:
                        key = (n, rng.random())
                        if best is None or key > best[0]:
                            best = (key, y - dr * i, x - dc * i, dr, dc)
        if best:
            _, r, c, dr, dc = best
            placed.append((item, r, c, dr, dc))
            used.add(item.article)
            cells.update({(r + dr * i, c + dc * i): ch for i, ch in enumerate(item.answer)})
            if len(placed) == WORDS:
                return placed, cells
    return None


def search(items, score, tries, rng):
    """Best of a fixed number of random grids, so a rerun gives the same puzzle. score(placed, cells) -> float."""
    best, tried = None, 0
    for _ in range(tries):
        got = build(items, rng)
        if got:
            tried += 1
            s = score(*got)
            if best is None or s > best[0]:
                best = (s, *got)
    return best, tried


def number(placed, cells):
    """Standard numbering. Returns (rows, {id: (item, r, c, dr, dc)})."""
    rows = ["".join(cells.get((r, c), "#") for c in range(SIZE)) for r in range(SIZE)]
    starts = {}
    for w in placed:
        starts.setdefault((w[1], w[2]), []).append(w)
    out = {}
    for n, pos in enumerate(sorted(starts), 1):
        for w in sorted(starts[pos], key=lambda w: w[3]):
            out[f"{n}{'D' if w[3] else 'A'}"] = w
    return rows, out
