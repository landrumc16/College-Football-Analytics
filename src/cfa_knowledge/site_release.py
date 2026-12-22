"""Essential public read model: release the verified facts of a Stage 2 generation to the application (issue #230).

  python -m cfa_knowledge.site_release --generation build/stage2/generation --site web/public/knowledge \
      --source-commit SHA [--published-commit SHA --published-is-ancestor yes|no] --to receipt.json

A Stage 2 cycle files what the acquisition workflows committed (scores, rankings, selections) and publishes a private,
independently read-back generation. This step copies only that generation's `facts.json` to the site with a manifest
listing only it, which the application already reads first (`web/src/knowledge.ts`, fail-closed). Analytics, research,
program files and the prediction models are not part of this release: a failed calculation or test elsewhere never
holds back verified facts, and nothing here computes or changes a forecast.

Before anything is written, the release must pass:
  * integrity: the generation's own manifest hash, schema and season; real scores on every final (two non-negative
    integers, no tie) and none on unplayed games; no duplicate game, provider id or same-day pairing; no synthetic
    record; next-game pointers that name unplayed games of that school; a complete 12-team field when one is filed;
  * no regression against the facts already on the site: no final withdrawn, no score changed without a newer filed
    version of that game (a correction), no ranking release replaced by an older week, and no large loss of games;
  * no stale release: a generation built from a commit that the published one already contains is never released
    (the caller passes the ancestry result from git), so older information never replaces newer verified records.

Exit status: 0 released or nothing new; 1 refused (the site keeps the facts it has); 2 usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "cfa-knowledge-site-release/1"
FACTS = "facts.json"


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _version(ref):
    try:
        return int(str(ref).rsplit("@", 1)[1])
    except (IndexError, ValueError):
        return 0


def integrity(facts, season=None):
    """Problems that make a facts document unfit to publish (an empty list means it passes)."""
    problems = []
    if facts.get("schema") != "cfa-knowledge-facts/1":
        return ["unknown facts schema"]
    if season is not None and facts.get("season") != season:
        problems.append(f"season {facts.get('season')} is not {season}")
    games = facts.get("games") or []
    if not games:
        problems.append("no games")
    ids, providers, pairings = Counter(), Counter(), Counter()
    by_id = {}
    schools = {s["id"] for s in facts.get("schools", [])}
    for g in games:
        ids[g["id"]] += 1
        by_id[g["id"]] = g
        if g.get("provider_game_id") is not None:
            providers[g["provider_game_id"]] += 1
        if g.get("start_date"):
            pairings[(frozenset((g["home_id"], g["away_id"])), g["start_date"][:10])] += 1
        name = f"{g.get('away')} at {g.get('home')}"
        if g.get("synthetic"):
            problems.append(f"synthetic game {name}")
        if g["home_id"] == g["away_id"]:
            problems.append(f"{name}: a team cannot play itself")
        scores = (g.get("home_score"), g.get("away_score"))
        if g.get("completed"):
            if not all(type(x) is int and x >= 0 for x in scores):
                problems.append(f"{name}: final without two scores")
            elif scores[0] == scores[1]:
                problems.append(f"{name}: final cannot be tied")
        elif scores != (None, None):
            problems.append(f"{name}: unplayed game carries a score")
    problems += [f"duplicate game record {k}" for k, n in ids.items() if n > 1]
    problems += [f"duplicate provider game {k}" for k, n in providers.items() if n > 1]
    problems += [f"two games for the same teams on {day}" for (pair, day), n in pairings.items() if n > 1]
    for school, entry in (facts.get("by_school") or {}).items():
        nxt = entry.get("next_game")
        if nxt:
            g = by_id.get(nxt)
            if not g or g.get("completed") or school not in (g["home_id"], g["away_id"]):
                problems.append(f"next game for {school} is not an unplayed game of that school")
    for poll, r in ((facts.get("rankings") or {}).get("latest") or {}).items():
        if r.get("synthetic"):
            problems.append(f"synthetic ranking release {poll}")
        ranks = [e["rank"] for e in r.get("entries", [])]
        if not ranks or len(set(e["team_id"] for e in r["entries"])) != len(ranks):
            problems.append(f"{poll}: empty or repeated team")
    sel = facts.get("selection")
    if sel:
        seeds = [s["seed"] for s in sel.get("seeds", [])]
        if sel.get("synthetic") or sorted(seeds) != list(range(1, 13)) or len({s["team_id"] for s in sel["seeds"]}) != 12:
            problems.append("CFP field is not 12 distinct seeded teams")
    if schools and any(g["home_id"] not in schools and g["away_id"] not in schools for g in games):
        problems.append("a game names no known school")
    return problems


def regressions(new, old):
    """Problems a release would introduce relative to the facts already published (empty: none)."""
    if not old:
        return []
    problems = []
    before = {g["id"]: g for g in old.get("games", [])}
    after = {g["id"]: g for g in new.get("games", [])}
    for gid, o in before.items():
        if not o.get("completed"):
            continue
        n = after.get(gid)
        name = f"{o.get('away')} at {o.get('home')}"
        if not n or not n.get("completed"):
            problems.append(f"{name}: published final would be withdrawn")
        elif (n["home_score"], n["away_score"]) != (o["home_score"], o["away_score"]) and _version(n.get("ref")) <= _version(o.get("ref")):
            problems.append(f"{name}: score changed without a newer filed version")
    if len(after) < 0.9 * len(before):
        problems.append(f"games fell from {len(before)} to {len(after)}")
    old_latest = (old.get("rankings") or {}).get("latest") or {}
    for poll, r in ((new.get("rankings") or {}).get("latest") or {}).items():
        o = old_latest.get(poll)
        if o and o.get("season") == r.get("season") and (r.get("week") or 0) < (o.get("week") or 0):
            problems.append(f"{poll}: week {r.get('week')} would replace published week {o.get('week')}")
    for poll in old_latest:
        if poll not in ((new.get("rankings") or {}).get("latest") or {}):
            problems.append(f"{poll}: published ranking would disappear")
    if old.get("selection") and not new.get("selection"):
        problems.append("published CFP field would disappear")
    return problems


def release(generation, site, source_commit, published_is_ancestor=None, season=2026, now=None):
    """Check and stage one release. Returns the receipt; writes the site files only when `released` is True."""
    generation, site = Path(generation), Path(site)
    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    receipt = {"schema": SCHEMA, "source_commit": source_commit, "checked_at": now, "released": False}
    try:
        gen_manifest = json.loads((generation / "manifest.json").read_bytes())
        raw = (generation / FACTS).read_bytes()
    except (OSError, ValueError) as exc:
        return {**receipt, "refused": [f"generation unreadable: {exc}"]}
    meta = gen_manifest.get("files", {}).get(FACTS) or {}
    if meta.get("sha256") != _sha(raw) or meta.get("bytes") != len(raw):
        return {**receipt, "refused": ["facts.json does not match its generation manifest"]}
    facts = json.loads(raw)
    current_manifest = current_facts = None
    if (site / "manifest.json").is_file() and (site / FACTS).is_file():
        current_manifest = json.loads((site / "manifest.json").read_bytes())
        current_facts = json.loads((site / FACTS).read_bytes())
    published_commit = (current_manifest or {}).get("source_commit")
    receipt["published_commit"] = published_commit
    if published_commit and published_commit == source_commit:
        return {**receipt, "outcome": "already published from this commit"}
    if published_commit and published_is_ancestor is False:
        # The published facts were built from a commit this one does not contain (newer, or a diverged history).
        return {**receipt, "outcome": "stale: the published facts are newer than this generation", "stale": True}
    if current_facts and current_facts.get("fingerprint") == facts.get("fingerprint"):
        return {**receipt, "outcome": "unchanged facts"}
    problems = integrity(facts, season) + regressions(facts, current_facts)
    if problems:
        return {**receipt, "refused": problems[:50]}
    manifest = {"schema": "cfa-knowledge-manifest/1", "channel": "essential", "generation": gen_manifest["generation"],
                "season": facts.get("season"), "published_at": gen_manifest["published_at"], "released_at": now,
                "outbox_through": gen_manifest["outbox_through"], "catalog_fingerprint": gen_manifest["catalog_fingerprint"],
                "source_commit": source_commit, "files": {FACTS: {"sha256": _sha(raw), "bytes": len(raw)}},
                "policy": "Essential verified facts only (results, schedules, rankings, selections). Published independently "
                          "of analytics, research and forecasts; forecasts shown here are the archived official ones."}
    site.mkdir(parents=True, exist_ok=True)
    for name, data in ((FACTS, raw), ("manifest.json", json.dumps(manifest, indent=1, sort_keys=True).encode() + b"\n")):
        tmp = site / f".{name}.tmp"
        tmp.write_bytes(data)
        os.replace(tmp, site / name)       # facts first, then the manifest that names them
    check = json.loads((site / "manifest.json").read_bytes())
    if _sha((site / FACTS).read_bytes()) != check["files"][FACTS]["sha256"]:
        raise RuntimeError("released facts do not match the released manifest")
    games = facts.get("games", [])
    return {**receipt, "released": True, "outcome": "released", "generation": manifest["generation"],
            "facts_sha256": _sha(raw), "games": len(games), "finals": sum(bool(g.get("completed")) for g in games),
            "provisional_finals": sum(g.get("result_status") == "provisional" for g in games)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--generation", required=True)
    ap.add_argument("--site", default="web/public/knowledge")
    ap.add_argument("--source-commit", required=True)
    ap.add_argument("--published-is-ancestor", choices=["yes", "no", "unknown"], default="unknown",
                    help="whether the commit the published facts came from is contained in --source-commit")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--to")
    args = ap.parse_args(argv)
    ancestor = {"yes": True, "no": False, "unknown": None}[args.published_is_ancestor]
    receipt = release(args.generation, args.site, args.source_commit, ancestor, args.season)
    text = json.dumps(receipt, indent=1)
    if args.to:
        Path(args.to).write_text(text + "\n")
    print(text)
    return 1 if receipt.get("refused") else 0


if __name__ == "__main__":
    sys.exit(main())
