"""Plain-Python statistics shared by every registered study (no external dependencies, deterministic seeds)."""
from __future__ import annotations

import math
import random

SEED = 20261203
RESAMPLES = 2000


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def sd(xs):
    xs = list(xs)
    if len(xs) < 2:
        return None
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def corr(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pairs) < 3:
        return None
    mx, my = mean(p[0] for p in pairs), mean(p[1] for p in pairs)
    sxy = sum((x - mx) * (y - my) for x, y in pairs)
    sxx = sum((x - mx) ** 2 for x, _ in pairs)
    syy = sum((y - my) ** 2 for _, y in pairs)
    return sxy / math.sqrt(sxx * syy) if sxx and syy else None


def ols(X, y, ridge=0.0):
    """Least squares with an intercept: returns coefficients [b0, b1, ...]. Gaussian elimination, plain Python."""
    rows = [[1.0] + list(x) for x in X]
    k = len(rows[0])
    A = [[sum(r[i] * r[j] for r in rows) + (ridge if i == j and i > 0 else 0.0) for j in range(k)] for i in range(k)]
    b = [sum(r[i] * t for r, t in zip(rows, y)) for i in range(k)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(A[r][c]))
        if abs(A[p][c]) < 1e-12:
            raise ValueError('singular design matrix')
        A[c], A[p], b[c], b[p] = A[p], A[c], b[p], b[c]
        for r in range(k):
            if r != c:
                f = A[r][c] / A[c][c]
                A[r] = [a - f * ac for a, ac in zip(A[r], A[c])]
                b[r] -= f * b[c]
    return [b[i] / A[i][i] for i in range(k)]


def predict(coef, x):
    return coef[0] + sum(c * v for c, v in zip(coef[1:], x))


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def brier(ps, ys):
    return mean((p - y) ** 2 for p, y in zip(ps, ys))


def bootstrap(values, stat=mean, *, clusters=None, resamples=RESAMPLES, seed=SEED):
    """Percentile 95% interval. With `clusters` (one label per value, e.g. season), whole clusters are resampled so
    within-season dependence is respected."""
    values = list(values)
    if not values:
        return None
    rng = random.Random(seed)
    if clusters is None:
        draws = [stat([values[rng.randrange(len(values))] for _ in values]) for _ in range(resamples)]
    else:
        groups = {}
        for v, c in zip(values, clusters):
            groups.setdefault(c, []).append(v)
        keys = sorted(groups)
        draws = []
        for _ in range(resamples):
            sample = []
            for _ in keys:
                sample += groups[keys[rng.randrange(len(keys))]]
            draws.append(stat(sample))
    draws = sorted(d for d in draws if d is not None)
    if not draws:
        return None
    return [draws[int(0.025 * len(draws))], draws[min(len(draws) - 1, int(0.975 * len(draws)))]]


def paired_difference(a, b, *, clusters=None):
    """Mean of a - b with a (clustered) bootstrap interval; negative favors `a` for error metrics."""
    d = [x - y for x, y in zip(a, b)]
    ci = bootstrap(d, clusters=clusters)
    m = mean(d)
    return {'mean': m, 'ci95': ci, 'n': len(d), 'excludes_zero': bool(ci and (ci[0] > 0 or ci[1] < 0))}


def p_from_ci(estimate, ci):
    """Approximate two-sided p-value from a symmetric-normal reading of a 95% interval (for multiplicity control)."""
    if estimate is None or not ci or ci[1] == ci[0]:
        return None
    se = (ci[1] - ci[0]) / (2 * 1.96)
    z = abs(estimate) / se if se else float('inf')
    return math.erfc(z / math.sqrt(2))


def benjamini_hochberg(pvalues, q=0.05):
    """Indices rejected at false-discovery rate q, plus adjusted p-values (same order as input)."""
    items = sorted((p, i) for i, p in enumerate(pvalues) if p is not None)
    m = len(items)
    adjusted = [None] * len(pvalues)
    running = 1.0
    for rank in range(m, 0, -1):
        p, i = items[rank - 1]
        running = min(running, p * m / rank)
        adjusted[i] = running
    return [i for i, a in enumerate(adjusted) if a is not None and a <= q], adjusted
