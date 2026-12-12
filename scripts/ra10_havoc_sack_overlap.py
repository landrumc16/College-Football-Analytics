"""RA-10: how much of an offense's havoc allowed is made of sacks. Usage: python scripts/ra10_havoc_sack_overlap.py <repo root>"""
import json, math, random, statistics, sys
from pathlib import Path
A = Path(sys.argv[1]) / "data/knowledge/acquired"
rows = []
for yr in range(2014, 2026):
    st = json.loads((A / f"season_stats-{yr}.json").read_bytes())["data"]
    adv = json.loads((A / f"advanced_stats-{yr}.json").read_bytes())["data"]
    for team, s in st.items():
        a = adv.get(team)
        if not a or "sacksOpponent" not in s or not s.get("passAttempts"):
            continue
        plays, havoc = a["offense"].get("plays"), (a["offense"].get("havoc") or {}).get("total")
        if not plays or havoc is None:
            continue
        sack_share = s["sacksOpponent"] / plays           # sacks per offensive play (same denominator as havoc)
        rows.append({"season": yr, "team": team, "sack_rate": s["sacksOpponent"] / s["passAttempts"],
                     "havoc": havoc, "sack_share": sack_share, "nonsack_havoc": havoc - sack_share,
                     "fraction": sack_share / havoc if havoc else None})
def r(x, y):
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)); sx = math.sqrt(sum((a - mx) ** 2 for a in x)); sy = math.sqrt(sum((b - my) ** 2 for b in y))
    return sxy / (sx * sy)
def ci(x, y, n=2000, seed=2026):
    rng = random.Random(seed); idx = list(range(len(x))); vals = []
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]; vals.append(r([x[i] for i in s], [y[i] for i in s]))
    vals.sort(); return [round(vals[int(0.025 * n)], 3), round(vals[int(0.975 * n) - 1], 3)]
fr = [w["fraction"] for w in rows if w["fraction"] is not None]
sr = [w["sack_rate"] for w in rows]; hv = [w["havoc"] for w in rows]; nh = [w["nonsack_havoc"] for w in rows]
out = {"team_seasons": len(rows), "seasons": [2014, 2025],
       "sack_fraction_of_havoc": {"mean": round(statistics.fmean(fr), 3), "median": round(statistics.median(fr), 3),
                                  "p10": round(sorted(fr)[len(fr) // 10], 3), "p90": round(sorted(fr)[9 * len(fr) // 10], 3)},
       "r_sack_rate_vs_havoc": {"r": round(r(sr, hv), 3), "ci95": ci(sr, hv)},
       "r_sack_rate_vs_nonsack_havoc": {"r": round(r(sr, nh), 3), "ci95": ci(sr, nh)},
       "negative_nonsack_havoc_rows": sum(1 for v in nh if v < 0)}
print(json.dumps(out, indent=1))
