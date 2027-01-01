"""Test tool: simulate the first CFBD refresh after the quota reset, in a disposable checkout (never in production).

It rewrites data/cfbd-2026-postseason.json and data/cfbd-2026-games.json in the checkout it is given, as the provider
would report the postseason once it catches up:
  * every open postseason game with an official-source final in web/public/fast-results.json is marked final with that
    score (teams matched by orientation);
  * the Miami (FL)-Utah quarterfinal is appended under provider ID 401874299 (simulated score: Miami (FL) 18, Utah 35;
    neutral site; kickoff 2026-12-31T00:30Z), as the independent review reconstructed it;
  * both snapshots are restamped to one hour ago.
Run the affected tests afterwards, then restore the checkout (git checkout -- data web operations). No network access.

  python scripts/simulate_postreset_refresh.py [CHECKOUT]
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path


def simulate(root: Path) -> dict:
    now = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)).isoformat()
    fast = json.loads((root / "web/public/fast-results.json").read_bytes())
    final = {e["game_id"]: e for e in fast["events"] if e.get("home_score") is not None}
    post = json.loads((root / "data/cfbd-2026-postseason.json").read_bytes())
    completed = 0
    for g in post["games"]:
        e = final.get(g["game_id"])
        if e and not g["completed"]:
            same = e["home"] == g["home"]
            g.update(completed=True, home_score=e["home_score"] if same else e["away_score"],
                     away_score=e["away_score"] if same else e["home_score"])
            completed += 1
    if not any(g["game_id"] == 401874299 for g in post["games"]):
        post["games"].append({"game_id": 401874299, "season": 2026, "week": 1, "home": "Miami (FL)", "away": "Utah",
                              "completed": True, "home_score": 18, "away_score": 35, "neutral_site": True,
                              "start_date": "2026-12-31T00:30:00.000Z", "label": "Fiesta Bowl - CFP Quarterfinal"})
    post["retrieved_at"] = now
    (root / "data/cfbd-2026-postseason.json").write_text(json.dumps(post))
    games = json.loads((root / "data/cfbd-2026-games.json").read_bytes())
    games["retrieved_at"] = now
    (root / "data/cfbd-2026-games.json").write_text(json.dumps(games))
    return {"completed": completed, "quarterfinal": 401874299, "restamped": now}


if __name__ == "__main__":
    print(json.dumps(simulate(Path(sys.argv[1] if len(sys.argv) > 1 else "."))))
