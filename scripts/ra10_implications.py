"""RA-10 follow-up: what the sack / non-sack split of havoc allowed implies analytically.

Splits each offense's havoc allowed (per play) into sacks per play and the remaining non-sack havoc, then asks:
1. persistence: how strongly each part carries over to the same team's next season;
2. same-season association: how each part relates to offensive EPA per play (PPA), alone and together;
3. forward value: whether each part says anything about next season's offensive PPA beyond this season's PPA.

Team-level associations only; a research measurement, not a change to any prediction method.
Usage: python scripts/ra10_implications.py <repo root>
"""
import json, math, random, statistics, sys
from pathlib import Path

A = Path(sys.argv[1]) / "data/knowledge/acquired"
SEED, BOOT = 2026, 2000
rows = {}
for yr in range(2014, 2026):
    st = json.loads((A / f"season_stats-{yr}.json").read_bytes())["data"]
    adv = json.loads((A / f"advanced_stats-{yr}.json").read_bytes())["data"]
    for team, s in st.items():
        o = (adv.get(team) or {}).get("offense") or {}
        plays, havoc, ppa = o.get("plays"), (o.get("havoc") or {}).get("total"), o.get("ppa")
        if not plays or havoc is None or ppa is None or "sacksOpponent" not in s:
            continue
        sk = s["sacksOpponent"] / plays
        rows[(team, yr)] = {"sack": sk, "nonsack": havoc - sk, "havoc": havoc, "ppa": ppa}


def z(v):
    m, sd = statistics.fmean(v), statistics.pstdev(v)
    return [(x - m) / sd for x in v]


def r(x, y):
    zx, zy = z(x), z(y)
    return sum(a * b for a, b in zip(zx, zy)) / len(x)


def ols(cols, y):
    """Standardized coefficients for two or three predictors via normal equations (small, exact)."""
    X = [z(c) for c in cols]
    Y = z(y)
    k = len(X)
    M = [[sum(a * b for a, b in zip(X[i], X[j])) for j in range(k)] + [sum(a * b for a, b in zip(X[i], Y))] for i in range(k)]
    for i in range(k):  # Gauss-Jordan
        p = M[i][i]
        M[i] = [v / p for v in M[i]]
        for j in range(k):
            if j != i:
                f = M[j][i]
                M[j] = [a - f * b for a, b in zip(M[j], M[i])]
    return [M[i][k] for i in range(k)]


def boot(fn, data):
    rng = random.Random(SEED)
    n = len(data)
    vals = sorted(fn([data[rng.randrange(n)] for _ in range(n)]) for _ in range(BOOT))
    return [round(vals[int(0.025 * BOOT)], 3), round(vals[int(0.975 * BOOT) - 1], 3)]


def est(fn, data):
    return {"value": round(fn(data), 3), "ci95": boot(fn, data)}


same = list(rows.values())
pairs = [(rows[k], rows[(k[0], k[1] + 1)]) for k in rows if (k[0], k[1] + 1) in rows]
col = lambda d, key: [x[key] for x in d]

out = {
    "team_seasons": len(same), "consecutive_pairs": len(pairs), "seasons": [2014, 2025],
    "persistence_r": {key: est(lambda d, key=key: r([a[key] for a, _ in d], [b[key] for _, b in d]), pairs)
                      for key in ("sack", "nonsack", "havoc", "ppa")},
    "same_season_r_with_ppa": {key: est(lambda d, key=key: r(col(d, key), col(d, "ppa")), same)
                               for key in ("sack", "nonsack", "havoc")},
    "same_season_joint_beta": {name: est(lambda d, i=i: ols([col(d, "sack"), col(d, "nonsack")], col(d, "ppa"))[i], same)
                               for i, name in enumerate(("sack", "nonsack"))},
    "next_ppa_r": {key: est(lambda d, key=key: r([a[key] for a, _ in d], [b["ppa"] for _, b in d]), pairs)
                   for key in ("sack", "nonsack", "havoc", "ppa")},
    "next_ppa_beta_given_current_ppa": {
        name: est(lambda d, i=i: ols([[a["ppa"] for a, _ in d], [a["sack"] for a, _ in d], [a["nonsack"] for a, _ in d]],
                                     [b["ppa"] for _, b in d])[i], pairs)
        for i, name in enumerate(("ppa", "sack", "nonsack"))},
}
print(json.dumps(out, indent=1))
