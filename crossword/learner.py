"""What the creator knows about solvers, learned only from (clue features, solved?) pairs.

A small Bayesian logistic regression: 8 weights shared by all personas plus one offset each. All
weights start at zero, so an untrained creator thinks every word is a coin toss for everyone.
sample() draws plausible weights given the evidence, so planning can hedge against what is unknown.
"""
import math, random

PERSONAS = ["sports_fan", "entertainment_fan", "current_affairs_fan"]
OWN = dict(zip(PERSONAS, ("sports", "entertainment", "current_affairs")))
FEATURES = ["base", "own_topic", "answer_in_headline", "clue_echoes_headline", "is_name",
            "easy_clue", "hard_clue", "crossed_letters"]
N = len(FEATURES)
VAR_SHARED, VAR_PERSONA = 1.0, 0.3


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def _cholesky(A):
    n = len(A)
    L = [[0.0] * n for _ in A]
    for i in range(n):
        for j in range(i + 1):
            s = A[i][j] - sum(L[i][k] * L[j][k] for k in range(j))
            L[i][j] = math.sqrt(s) if i == j else s / L[j][j]
    return L


def _back(L, y):                                   # solves L^T x = y
    x = [0.0] * len(y)
    for i in reversed(range(len(y))):
        x[i] = (y[i] - sum(L[k][i] * x[k] for k in range(i + 1, len(y)))) / L[i][i]
    return x


def _solve(L, b):                                  # solves L L^T x = b
    y = []
    for i, v in enumerate(b):
        y.append((v - sum(L[i][k] * y[k] for k in range(i))) / L[i][i])
    return _back(L, y)


def fit(rows):
    """rows: [[persona, features, solved]]. Returns (best weights, Cholesky factor of the precision)."""
    dim = N + 3
    prec, w = [1 / VAR_SHARED] * N + [1 / VAR_PERSONA] * 3, [0.0] * dim
    data = [(list(x) + [float(p == q) for q in PERSONAS], y) for p, x, y in rows]
    for _ in range(25):
        g = [-prec[i] * w[i] for i in range(dim)]
        H = [[prec[i] * (i == j) for j in range(dim)] for i in range(dim)]
        for x, y in data:
            p = sigmoid(sum(a * b for a, b in zip(w, x)))
            for i in range(dim):
                g[i] += (y - p) * x[i]
                for j in range(dim):
                    H[i][j] += p * (1 - p) * x[i] * x[j]
        chol = _cholesky(H)
        step = _solve(chol, g)
        w = [a + b for a, b in zip(w, step)]
        if max(map(abs, step)) < 1e-7:
            break
    return w, chol


def sample(model, n, seed=0):
    """n plausible weight vectors from the Laplace posterior."""
    w, chol = model
    rng = random.Random(seed)
    return [[a + b for a, b in zip(w, _back(chol, [rng.gauss(0, 1) for _ in w]))] for _ in range(n)]


def logit(w, persona, x):
    return sum(a * b for a, b in zip(w, x)) + w[N + PERSONAS.index(persona)]


def predict(model, persona, x):
    return sigmoid(logit(model[0], persona, x))


def in_band(ps, lo=5, hi=6):
    """P(lo <= number solved <= hi) when words are solved independently with chances ps."""
    dist = [1.0] + [0.0] * len(ps)
    for n, p in enumerate(ps, 1):
        for i in range(n, 0, -1):
            dist[i] = dist[i] * (1 - p) + dist[i - 1] * p
        dist[0] *= 1 - p
    return sum(dist[lo:hi + 1])
