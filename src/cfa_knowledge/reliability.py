"""Operational reliability harness (nonproduction, $0): acquisition → detection → filing → publication → readback.

An isolated root holds copies of every acquisition mechanism's artifact. Each scenario event is written the way the
mechanism writes it (the whole artifact, with the observation time the mechanism records). A watcher cycle detects
changed artifacts by digest, files them through the unchanged intake, publishes one essential generation, and an
independent reader (a separate process that sees only the published bytes and verifies them against the manifest)
confirms what a visitor would see. Every event is timed from its own artifact write to its own verified readback;
a successor observation never stamps an earlier event (the 2026-12-06 failure record, F4).

Scope of the latency figure: it measures this repository's chain after an artifact exists, on this machine. It does
not measure provider availability, scheduler start delay or the production Pages deployment; those stay unknown
until the production latency ledger records real events.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .catalog import Catalog
from .identity import Identities, cfa_id, load_registry
from .importers import ROOT, populate
from .intake import ARTIFACTS, Intake, Interrupted
from .publish import publish

OBJECTIVE_SECONDS, OBJECTIVE_SHARE = 300, 0.95
SEASONS = (2026, 2027)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------------------------------------ independent reader
def readback(pub_dir, expectations):
    """Runs in its own process. Verifies the published generation against its manifest, then each expectation."""
    pub = Path(pub_dir)
    manifest = json.loads((pub / "manifest.json").read_bytes())
    for name, meta in manifest["files"].items():
        raw = (pub / name).read_bytes()
        if _sha(raw) != meta["sha256"] or len(raw) != meta["bytes"]:
            return {"ok": False, "generation": manifest["generation"], "problem": f"{name} does not match the manifest"}
    facts = json.loads((pub / "facts.json").read_bytes())
    games = {g["provider_game_id"]: g for g in facts["games"]}
    results = []
    for e in expectations:
        if e["type"] == "game":
            g = games.get(e["game_id"])
            seen = {k: g.get(k) for k in e["fields"]} if g else None
        elif e["type"] == "poll":
            r = facts["rankings"]["latest"].get(e["poll"])
            seen = {"week": r["week"], "first": r["entries"][0]["team"]} if r else None
        else:
            raise ValueError(e["type"])
        expected = e["fields"] if e["type"] == "game" else {"week": e["week"], "first": e["first"]}
        results.append({"expected": expected, "seen": seen, "ok": seen == expected})
    return {"ok": all(r["ok"] for r in results), "generation": manifest["generation"], "results": results}


def independent_readback(pub_dir, expectations):
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
    out = subprocess.run([sys.executable, "-m", "cfa_knowledge.reliability", "readback", str(pub_dir), json.dumps(expectations)],
                         capture_output=True, text=True, env=env, timeout=60)
    if out.returncode != 0:
        return {"ok": False, "problem": out.stderr[-400:]}
    return json.loads(out.stdout)


# ------------------------------------------------------------------------------------------------ watcher
class Watcher:
    """Detects changed mechanism artifacts by digest; a failed cycle leaves the artifact undetected for the next one."""

    def __init__(self, catalog, root, pub):
        self.catalog, self.root, self.pub = catalog, Path(root), Path(pub)
        self.seen, self.ids = {}, Identities(load_registry())
        self.fail_next = None

    def artifacts(self):
        for season in SEASONS:
            for mechanism, (template, method) in ARTIFACTS.items():
                if "{season}" not in template and season != SEASONS[0]:
                    continue  # a season-less artifact (rapid results) is one file, read once per cycle
                path = self.root / template.format(season=season)
                if path.exists():
                    yield season, mechanism, method, path

    def cycle(self):
        detected, filed, outcomes = utc_now(), [], {}
        changed = [(s, m, meth, p) for s, m, meth, p in self.artifacts() if self.seen.get(p) != _sha(p.read_bytes())]
        intake = Intake(self.catalog, self.ids, fail_after=self.fail_next)
        self.fail_next = None
        try:
            for season, mechanism, method, path in changed:
                raw = path.read_bytes()
                doc = json.loads(raw)
                out = (intake.games(doc, mechanism=mechanism, artifact=str(path.relative_to(self.root))) if method == "games"
                       else getattr(intake, method)(doc, mechanism=mechanism))
                outcomes[f"{season}/{mechanism}"] = out["outcomes"]
                self.seen[path] = _sha(raw)  # detection advances only after the artifact filed completely
                filed.append(path)
        except Interrupted as exc:
            return {"detected_at": detected, "interrupted": str(exc), "outcomes": outcomes}
        seasons = sorted({s for s, *_ in self.artifacts()})
        publications = {s: publish(self.catalog, self.pub / str(s), season=s) for s in seasons}
        return {"detected_at": detected, "filed_at": utc_now(), "outcomes": outcomes,
                "published": {s: p["generation"] for s, p in publications.items()}, "published_at": utc_now()}


# ------------------------------------------------------------------------------------------------ scenarios
class Scenario:
    def __init__(self, root):
        self.root = Path(root)

    def doc(self, rel):
        return json.loads((self.root / rel).read_bytes())

    def write(self, rel, doc):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(doc, indent=2) + "\n")
        os.replace(tmp, path)  # mechanisms commit whole files; a reader never sees half of one

    def games(self, rel, game_ids, observed, change):
        doc = self.doc(rel)
        doc["retrieved_at"] = observed
        doc["games"] = [dict(g, **(change.get(g["game_id"], {}))) if g["game_id"] in game_ids else g for g in doc["games"]]
        self.write(rel, doc)


def expect_game(gid, **fields):
    return {"type": "game", "game_id": gid, "fields": fields}


def build_events(root, ids):
    """Representative events. Each returns (name, category, accepted, expectations, write)."""
    sc = Scenario(root)
    post_rel, games_rel = "data/cfbd-2026-postseason.json", "data/cfbd-2026-games.json"
    post = sc.doc(post_rel)
    upcoming = [g["game_id"] for g in post["games"] if not g.get("completed") and ids.school(g["home"]) and ids.school(g["away"])]
    done = [g for g in sc.doc(games_rel)["games"] if g.get("completed") and ids.school(g["home"]) and ids.school(g["away"])
            and g.get("home_score") is not None]
    assert len(upcoming) >= 14 and len(done) >= 6, "not enough games for the scenario"
    events, filed_at = [], {}

    def result(gid, hs, as_):
        def write():
            filed_at[gid] = utc_now()
            sc.games(post_rel, {gid}, filed_at[gid], {gid: {"completed": True, "home_score": hs, "away_score": as_}})
        return write

    for i, gid in enumerate(upcoming[:6]):
        events.append((f"final result {gid}", "result", True, [expect_game(gid, completed=True, home_score=24 + i, away_score=17)],
                       result(gid, 24 + i, 17)))

    def rapid(gid, hs, as_):
        def write():
            doc = sc.doc("web/public/fast-results.json")
            g = next(x for x in sc.doc(post_rel)["games"] if x["game_id"] == gid)
            now = utc_now()
            doc["generated_at"], doc["revision"] = now, (doc.get("revision") or 0) + 1
            doc["events"] = doc["events"] + [{"game_id": gid, "home": g["home"], "away": g["away"], "home_score": hs, "away_score": as_,
                                              "observed_at": now, "status": "confirmed", "source": "reliability harness"}]
            sc.write("web/public/fast-results.json", doc)
        return write

    for i, gid in enumerate(upcoming[6:9]):
        events.append((f"rapid result {gid}", "rapid_result", True, [expect_game(gid, completed=True, home_score=31, away_score=20 + i)],
                       rapid(gid, 31, 20 + i)))

    def kickoff(gid, when):
        def write():
            sc.games(post_rel, {gid}, utc_now(), {gid: {"start_date": when}})
        return write

    for i, gid in enumerate(upcoming[9:12]):
        when = f"2026-12-{20 + i}T19:30:00.000Z"
        events.append((f"kickoff change {gid}", "kickoff_change", True, [expect_game(gid, start_date=when)], kickoff(gid, when)))

    def correct(g, hs):
        def write():
            sc.games(games_rel, {g["game_id"]}, utc_now(), {g["game_id"]: {"home_score": hs}})
        return write

    for g in done[:3]:
        events.append((f"score correction {g['game_id']}", "correction", True,
                       [expect_game(g["game_id"], home_score=g["home_score"] + 3, away_score=g["away_score"])], correct(g, g["home_score"] + 3)))

    # A late, older snapshot after a correction: refused; the public value stays the corrected one.
    g = done[0]

    def stale():
        sc.games(games_rel, {g["game_id"]}, "2026-12-01T00:00:00+00:00", {g["game_id"]: {"home_score": 99}})
    events.append((f"stale snapshot {g['game_id']}", "stale", False, [expect_game(g["game_id"], home_score=g["home_score"] + 3)], stale))

    # Restore the games artifact to a current observation so later cycles are not re-reading the stale copy.
    def restore_current():
        sc.games(games_rel, {g["game_id"]}, utc_now(), {g["game_id"]: {"home_score": g["home_score"] + 3}})
    events.append((f"current snapshot again {g['game_id']}", "retry", True, [expect_game(g["game_id"], home_score=g["home_score"] + 3)],
                   restore_current))

    # Two mechanisms claim different scores at the same instant: a conflict case, canonical state preserved.
    clash = upcoming[0]

    def conflict():
        doc = sc.doc("web/public/fast-results.json")
        observed = filed_at[clash]  # the same instant the CFBD refresh observed this game's final
        doc["generated_at"], doc["revision"] = utc_now(), (doc.get("revision") or 0) + 1
        g = next(x for x in sc.doc(post_rel)["games"] if x["game_id"] == clash)
        doc["events"] = doc["events"] + [{"game_id": clash, "home": g["home"], "away": g["away"], "home_score": 0, "away_score": 3,
                                          "observed_at": observed, "status": "confirmed", "source": "reliability harness"}]
        sc.write("web/public/fast-results.json", doc)
    events.append((f"conflicting claim {clash}", "conflict", False, [expect_game(clash, completed=True, home_score=24, away_score=17)], conflict))

    snap_rel = "data/poll-2026-snapshot.json"

    def poll_release():
        snap = sc.doc(snap_rel)
        now = utc_now()
        week = max(snap["poll_weeks"]["ap_top25"], snap["poll_weeks"]["coaches_top25"]) + 1
        snap["retrieved_at"] = snap["ap_retrieved_at"] = now
        snap["week"], snap["poll_weeks"] = week, {"ap_top25": week, "coaches_top25": week}
        snap["ap_published_at"] = now[:10]
        for key in ("ap_top25", "coaches_top25"):
            rows = snap[key]
            teams = [r["team"] for r in rows]
            teams = teams[1:2] + teams[:1] + teams[2:]
            snap[key] = [dict(r, team=t) for r, t in zip(rows, teams)]
        sc.write(snap_rel, snap)
        return week, snap["ap_top25"][0]["team"], snap["coaches_top25"][0]["team"]

    snap0 = sc.doc(snap_rel)
    wk = max(snap0["poll_weeks"]["ap_top25"], snap0["poll_weeks"]["coaches_top25"]) + 1
    events.append(("AP and Coaches release", "poll_release", True,
                   [{"type": "poll", "poll": "AP Top 25", "week": wk, "first": snap0["ap_top25"][1]["team"]},
                    {"type": "poll", "poll": "Coaches Poll", "week": wk, "first": snap0["coaches_top25"][1]["team"]}], poll_release))

    def poll_revision():
        snap = sc.doc(snap_rel)
        snap["retrieved_at"] = snap["ap_retrieved_at"] = utc_now()
        rows = snap["ap_top25"]
        snap["ap_top25"] = [dict(rows[0], team=rows[1]["team"]), dict(rows[1], team=rows[0]["team"])] + rows[2:]
        sc.write(snap_rel, snap)
    events.append(("AP same-week revision", "poll_revision", True,
                   [{"type": "poll", "poll": "AP Top 25", "week": wk, "first": snap0["ap_top25"][0]["team"]}], poll_revision))

    # The same artifact rewritten byte-for-byte (a retried workflow): nothing to detect, nothing changes.
    def duplicate():
        sc.write(post_rel, sc.doc(post_rel))
    events.append(("retried artifact", "retry", True, [expect_game(upcoming[1], completed=True, home_score=25, away_score=17)], duplicate))

    # An interrupted filing: the cycle fails part-way, the catalog is unchanged, the next cycle completes it.
    a, b = upcoming[12], upcoming[13]

    def interrupted():
        sc.games(post_rel, {a, b}, utc_now(), {a: {"completed": True, "home_score": 14, "away_score": 10},
                                                 b: {"completed": True, "home_score": 21, "away_score": 7}})
    events.append(("interrupted filing", "interruption", True, [expect_game(a, completed=True, home_score=14, away_score=10),
                                                                 expect_game(b, completed=True, home_score=21, away_score=7)], interrupted))

    # Missed runs: two refreshes land before the next cycle; the later artifact carries both changes.
    c, d = upcoming[9], upcoming[10]

    def missed():
        sc.games(post_rel, {c}, utc_now(), {c: {"completed": True, "home_score": 10, "away_score": 13}})
        time.sleep(0.05)
        sc.games(post_rel, {c, d}, utc_now(), {c: {"completed": True, "home_score": 10, "away_score": 13},
                                                  d: {"completed": True, "home_score": 28, "away_score": 27}})
    events.append(("missed run catch-up", "missed_run", True, [expect_game(c, completed=True, home_score=10, away_score=13),
                                                                expect_game(d, completed=True, home_score=28, away_score=27)], missed))

    def next_season():
        sc.write("data/cfbd-2027-games.json", {"season": 2027, "retrieved_at": utc_now(), "games": [
            {"game_id": 990000001, "season": 2027, "week": 1, "home": "Texas Tech", "away": "Utah", "completed": False,
             "home_score": None, "away_score": None, "neutral_site": False, "start_date": "2027-09-04T23:00:00.000Z"}]})
    events.append(("season transition", "season_transition", True,
                   [{**expect_game(990000001, completed=False, home="Texas Tech"), "season": 2027}], next_season))
    return events


# ------------------------------------------------------------------------------------------------ harness
def run_harness(workdir, rounds=1):
    workdir = Path(workdir).resolve()
    shutil.rmtree(workdir, ignore_errors=True)
    root, pub = workdir / "root", workdir / "public"
    for template, _ in ARTIFACTS.values():
        rel = template.format(season=2026)
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, root / rel)
    catalog = Catalog(workdir / "catalog.sqlite", workdir / "objects")
    started = time.monotonic()
    populate(catalog, history=False)
    watcher = Watcher(catalog, root, pub)
    baseline = watcher.cycle()
    setup_seconds = round(time.monotonic() - started, 1)
    ledger = []
    events = build_events(root, watcher.ids)
    for n, (name, category, accepted, expectations, write) in enumerate(events, 1):
        t0 = time.monotonic()
        acquired_at = utc_now()
        write()
        if category == "interruption":
            watcher.fail_next = 1
        fingerprint = catalog.fingerprint()
        cycles = [watcher.cycle()]
        if "interrupted" in cycles[0]:
            assert catalog.fingerprint() == fingerprint, "an interrupted cycle changed the catalog"
            cycles.append(watcher.cycle())
        checks = []
        for season in sorted({e.get("season", 2026) for e in expectations}):
            checks.append(independent_readback(pub / str(season), [e for e in expectations if e.get("season", 2026) == season]))
        latency = round(time.monotonic() - t0, 3)
        extra = {}
        if category == "conflict":
            gid = cfa_id("game", f"cfbd-game/{expectations[0]['game_id']}")
            extra["conflict_cases_open"] = sum(1 for c in catalog.current(["conflict_case"]) if c["payload"].get("game_id") == gid)
        ok = all(c["ok"] for c in checks) and (category != "conflict" or extra["conflict_cases_open"] >= 1)
        ledger.append({"event": n, "name": name, "category": category, "accepted_change": accepted, "acquired_at": acquired_at,
                       "detected_at": cycles[-1]["detected_at"], "filed_at": cycles[-1].get("filed_at"),
                       "published_at": cycles[-1].get("published_at"), "readback_ok": all(c["ok"] for c in checks),
                       "readback_generation": [c.get("generation") for c in checks], "cycles": len(cycles),
                       "interrupted_first_cycle": "interrupted" in cycles[0], "outcomes": cycles[-1]["outcomes"],
                       "latency_seconds": latency, "within_objective": ok and latency <= OBJECTIVE_SECONDS, "ok": ok, **extra,
                       "readback": [r for c in checks for r in c.get("results", [])] or [c.get("problem") for c in checks]})
    # Final state: every expectation must still hold after all later events (a later artifact may not undo one).
    # A later event may deliberately supersede an earlier one (a same-week revision); the latest claim per subject holds.
    latest = {}
    for *_, ex, _ in events:
        for e in ex:
            if e["type"] == "game":
                for field, value in e["fields"].items():
                    latest[(e.get("season", 2026), "game", e["game_id"], field)] = value
            else:
                latest[(2026, "poll", e["poll"])] = e
    final_expectations = [dict(v, season=k[0]) if k[1] == "poll" else {"type": "game", "game_id": k[2], "fields": {k[3]: v}, "season": k[0]}
                          for k, v in latest.items()]
    final = {}
    for season in sorted({e["season"] for e in final_expectations}):
        final[season] = independent_readback(pub / str(season), [e for e in final_expectations if e["season"] == season])
    final_ok = all(c["ok"] for c in final.values())
    verify = catalog.verify()
    lat = sorted(e["latency_seconds"] for e in ledger)
    within = sum(e["within_objective"] for e in ledger)
    return {
        "schema": "cfa-knowledge-reliability/1", "generated_at": utc_now(),
        "scope": ("Nonproduction, isolated root on one machine. Latency runs from each event's artifact write to its "
                  "independent public readback. Provider availability, scheduler start delay and the production Pages "
                  "deployment are not measured here and remain unknown."),
        "objective": {"share": OBJECTIVE_SHARE, "seconds": OBJECTIVE_SECONDS},
        "setup_seconds": setup_seconds, "baseline_cycle": {k: v for k, v in baseline.items() if k != "outcomes"},
        "events": len(ledger), "correct": sum(e["ok"] for e in ledger), "within_objective": within,
        "share_within_objective": round(within / len(ledger), 4),
        "final_state_ok": final_ok,
        "final_state_failures": [r for c in final.values() for r in c.get("results", []) if not r["ok"]] or [c.get("problem") for c in final.values() if c.get("problem")],
        "objective_met_in_harness": within / len(ledger) >= OBJECTIVE_SHARE and all(e["ok"] for e in ledger) and final_ok,
        "latency_seconds": {"min": lat[0], "median": lat[len(lat) // 2], "p95": lat[min(len(lat) - 1, int(0.95 * len(lat)))], "max": lat[-1]},
        "catalog_verify": verify["ok"], "catalog_problems": verify["problems"][:10],
        "categories": sorted({e["category"] for e in ledger}), "ledger": ledger,
    }


def main(argv):
    if argv[0] == "readback":
        print(json.dumps(readback(argv[1], json.loads(argv[2]))))
        return 0
    if argv[0] == "run":
        report = run_harness(argv[1])
        out = Path(argv[2]) if len(argv) > 2 else None
        text = json.dumps(report, indent=1)
        if out:
            out.write_text(text + "\n")
        print(json.dumps({k: report[k] for k in ("events", "correct", "within_objective", "share_within_objective",
                                                 "final_state_ok", "final_state_failures", "objective_met_in_harness", "latency_seconds", "catalog_verify")}, indent=1))
        return 0 if report["objective_met_in_harness"] and report["catalog_verify"] else 1
    raise SystemExit("usage: python -m cfa_knowledge.reliability run <workdir> [report.json] | readback <pub> <expectations>")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


def production_ledger_summary(path="operations/latency-ledger.json", report="docs/knowledge/operational-reliability.json"):
    """Keep two measurements apart: this harness's local processing time (artifact written -> independent public
    readback) and what the production latency ledger records for real events (source availability -> detection ->
    publication). A figure is reported only where both of its timestamps were recorded; the rest stay unknown."""
    def t(x):
        return datetime.fromisoformat(x.replace("Z", "+00:00")) if x else None

    ledger = json.loads(Path(path).read_text())
    items = list(ledger["items"].values()) if isinstance(ledger["items"], dict) else ledger["items"]
    detect = [(t(i["detected_at"]) - t(i["available_after"])).total_seconds() for i in items if i.get("available_after") and i.get("detected_at")]
    publish = [(t(i["published_at"]) - t(i["detected_at"])).total_seconds() for i in items if i.get("published_at") and i.get("detected_at")]
    end = [(t(i["published_at"]) - t(i["available_after"])).total_seconds() for i in items if i.get("published_at") and i.get("available_after")]
    harness = json.loads(Path(report).read_text()) if Path(report).exists() else {}
    span = lambda xs: {"events": len(xs), "max_seconds": round(max(xs), 1) if xs else None, "median_seconds": round(sorted(xs)[len(xs) // 2], 1) if xs else None}
    return {
        "local_processing_harness": {"what": "artifact written -> detection -> filing -> publication -> independent readback, on one machine",
                                     "events": harness.get("events"), "latency_seconds": harness.get("latency_seconds"),
                                     "excludes": "provider availability, scheduler start delay, runner provisioning, Pages deployment, CDN"},
        "production_actual_events": {"ledger": path, "started_at": ledger.get("started_at"), "events": len(items), "runs": len(ledger.get("runs", [])),
                                     "source_available_to_detected": span(detect), "detected_to_published": span(publish),
                                     "source_available_to_public": span(end),
                                     "events_missing_a_timestamp": sum(1 for i in items if not (i.get("available_after") and i.get("published_at")))},
        "objective_95_percent_within_5_minutes": "unknown in production" if len(end) < 20 else ("met" if sum(1 for x in end if x <= 300) / len(end) >= 0.95 else "not met"),
        "note": "Production ledger events come from the existing pipeline (production publishes from existing files). The Records Room is not in production.",
    }
