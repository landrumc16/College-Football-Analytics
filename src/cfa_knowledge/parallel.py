"""Stage 2 parallel operation: one bounded, nonproduction Records Room cycle beside the production refresh.

Run by `.github/workflows/records-room-stage2.yml` after a production refresh has finished, only when the repository
variable RECORDS_ROOM_STAGE is `parallel` (anything else reads as dormant and nothing runs). It never writes a tracked
file, the public site or the production data: everything goes to a private work directory that the workflow keeps as a
7-day artifact plus a catalog cache for the next run.

One cycle:
  1. restore the previous catalog backup (verified by hash and fingerprint), or rebuild from the repository if none;
  2. validate every acquisition artifact against its contract (a games artifact that fails is rejected, nothing filed);
  3. file every valid artifact through the universal intake (corrections, stale refusals and conflicts by catalog rules);
  4. publish one private generation and verify it independently (every manifest file re-read and hashed);
  5. on a failed verification, discard the cycle: restore the previous backup and republish it (prior generation);
  6. validate committed knowledge contributions and learning cycles; note whether research is due (a new season filed);
  7. measure: per-item timestamp chains (production clock vs local clock never mixed), step timings, resources;
  8. back up the catalog for the next run and write one receipt.
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .catalog import Catalog, digest
from .transition import STAGE_ENV, current_stage, report as chain_report, validate_games

SCHEMA = "cfa-stage2-receipt/1"


def _iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat().replace("+00:00", "Z")


def _size(path):
    p = Path(path)
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


def verify_generation(publish_dir):
    """Independent reader: re-read the published manifest and every file it lists, each checked against its hash."""
    pub = Path(publish_dir)
    manifest = json.loads((pub / "manifest.json").read_bytes())
    bad = [rel for rel, meta in manifest["files"].items()
           if not (pub / rel).exists() or digest((pub / rel).read_bytes()) != meta["sha256"]]
    return {"ok": not bad, "files": len(manifest["files"]), "mismatched": bad[:20], "generation": manifest.get("generation")}


def _open(root):
    root = Path(root)
    return Catalog(root / "catalog.sqlite", root / "objects")


def _backups(backup_in):
    if not backup_in:
        return []
    return [Path(b) for b in ([backup_in] if isinstance(backup_in, (str, Path)) else backup_in) if b]


def _start_catalog(backup_in, work):
    """Restore the newest backup that verifies; fall back to older retained backups, and rebuild from the repository only
    when none verifies (bounded retention keeps the two newest verified backups)."""
    from . import recovery
    cat_dir = Path(work) / "catalog"
    rejected = []
    for b in _backups(backup_in):
        shutil.rmtree(cat_dir, ignore_errors=True)
        if not (b / "backup-manifest.json").exists():
            rejected.append({"backup": str(b), "reason": "no backup manifest"})
            continue
        try:
            restored = recovery.restore(b, cat_dir)
            return _open(cat_dir), {"method": "restored", "fingerprint": restored["fingerprint"], "backup": str(b),
                                    "fallback": bool(rejected), "rejected_backups": rejected}
        except (ValueError, OSError, KeyError) as exc:
            rejected.append({"backup": str(b), "reason": f"{type(exc).__name__}: {exc}"[:200]})
    shutil.rmtree(cat_dir, ignore_errors=True)
    from .importers import populate
    catalog = _open(cat_dir)
    populate(catalog, history=True)
    return catalog, {"method": "rebuilt", "reason": "no previous backup" if not rejected else "every retained backup rejected",
                     "rejected_backups": rejected, "fingerprint": catalog.fingerprint()}


def _ledger_items(path):
    try:
        return json.loads(Path(path).read_bytes()).get("items", {}) if path and Path(path).exists() else {}
    except (ValueError, OSError):
        return {}


def _chains(catalog, receipt_id, doc, production, t):
    """Per-item chains for one games artifact, built exactly like transition.cycle (origins kept with every time)."""
    changes = catalog.resolve(receipt_id)["payload"].get("changes", [])
    rows = {str(g.get("game_id")): g for g in doc.get("games", [])}
    items = []
    for change in changes:
        gid = str(change.get("provider_game_id"))
        row = rows.get(gid, {})
        prod = production.get(f"game:{int(gid)}", {}) if gid.isdigit() else {}
        chain = {
            "event": (row.get("start_date"), "artifact" if row.get("start_date") else None),
            "source_available": (prod.get("available_after"), "production" if prod.get("available_after") else None),
            "detected": (prod.get("detected_at") or _iso(t["detected"]), "production" if prod.get("detected_at") else "local"),
            "validated": (_iso(t["validated"]), "local"), "filed": (_iso(t["filed"]), "local"),
            "published": (None, None), "readback": (None, None)}
        items.append({"key": f"game:{gid}", "outcome": change.get("kind", "filed"),
                      "chain": {k: {"at": v[0], "origin": v[1]} for k, v in chain.items()}})
    return items


def run(root=".", work="build/stage2", backup_in=None, ledger="operations/latency-ledger.json", season=2026,
        trigger=None, force=False, tamper_artifact=None, tamper_publication=False, clock=time.time, audit="structural",
        requested_source=None, history=True, interrupt_history_after=None, dedupe=None):
    """One Stage 2 cycle. `force` runs regardless of RECORDS_ROOM_STAGE (acceptance only); tamper_* inject faults (tests).

    `requested_source` is the commit the dispatching refresh published; the cycle always files the checked-out commit
    (which contains it, or is newer when a pending dispatch was superseded) and every unreconciled commit before it."""
    from . import recovery
    from .intake import ARTIFACTS, Intake
    stage = current_stage()
    if stage != "parallel" and not force:
        return {"schema": SCHEMA, "stage": stage, "ran": False, "reason": f"{STAGE_ENV} is not 'parallel'"}
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    started, steps = clock(), {}
    catalog, start = _start_catalog(backup_in, work)
    steps["start_catalog"] = round(clock() - started, 3)
    production = _ledger_items(Path(root) / ledger if ledger else None)
    chronicle_out = _history(catalog, root, season, requested_source, history, interrupt_history_after)
    steps["history"] = round(clock() - started - steps["start_catalog"], 3)
    if chronicle_out.get("duplicate") and (not force if dedupe is None else dedupe):  # this exact commit is already reconciled: nothing to file, publish or retain
        return {"schema": SCHEMA, "stage": stage, "ran": True, "forced": bool(force), "trigger_run": trigger,
                "duplicate": True, "history": chronicle_out, "catalog_start": start, "started_at": _iso(started),
                "seconds": round(clock() - started, 3), "steps": steps, "backup": None,
                "note": "duplicate trigger: the source commit was already filed by an earlier cycle; the retained "
                        "backups stay the restore points"}

    from .identity import cfa_id
    season_id = cfa_id("season", f"football/{season}")
    season_known = catalog.resolve(season_id)["available"]
    intake, mechanisms, items, filing_failures = Intake(catalog), {}, [], 0
    t0 = clock()
    for mechanism, (template, method) in ARTIFACTS.items():
        path = Path(root) / template.format(season=season)
        if not path.exists():
            mechanisms[mechanism] = {"status": "artifact_missing"}
            continue
        detected = clock()
        try:
            doc = json.loads(path.read_bytes())
        except ValueError as exc:
            mechanisms[mechanism] = {"status": "rejected", "problems": [f"unreadable: {exc}"]}
            continue
        if tamper_artifact == mechanism:  # fault injection: drop a required field from the first row
            doc = json.loads(json.dumps(doc))
            (doc.get("games") or [{}])[0].pop("home", None)
        if method == "games":
            problems = validate_games(doc)
            if problems:
                mechanisms[mechanism] = {"status": "rejected", "problems": problems[:20]}
                continue
        validated = clock()
        try:
            result = (intake.games(doc, mechanism=mechanism, artifact=str(path)) if method == "games"
                      else getattr(intake, method)(doc, mechanism=mechanism))
        except Exception as exc:  # a filing failure is measured, never hidden; the catalog files atomically per artifact
            filing_failures += 1
            mechanisms[mechanism] = {"status": "filing_failed", "error": f"{type(exc).__name__}: {exc}"[:300]}
            continue
        filed = clock()
        mechanisms[mechanism] = {"status": "filed", "outcomes": result.get("outcomes", {})}
        if method == "games" and result.get("receipt"):
            items += _chains(catalog, result["receipt"], doc, production,
                             {"detected": detected, "validated": validated, "filed": filed})
    steps["intake"] = round(clock() - t0, 3)
    from .conditionals import resolve as resolve_conditionals
    conditionals = resolve_conditionals(catalog, season)  # a verified result settles the listings that depended on it
    new_season = not season_known and catalog.resolve(season_id)["available"]

    from .publish import publish
    publish_dir = work / "generation"
    t1 = clock()
    publication = publish(catalog, publish_dir, season=season, programs=True)
    published = clock()
    if tamper_publication:  # fault injection: corrupt one published byte after publication
        target = publish_dir / "facts.json"
        raw = bytearray(target.read_bytes())
        raw[len(raw) // 2] ^= 0x01
        target.write_bytes(bytes(raw))
    check = verify_generation(publish_dir)
    readback = clock()
    steps["publish"], steps["verify"] = round(published - t1, 3), round(readback - published, 3)
    recovered = None
    if check["ok"]:
        for item in items:
            item["chain"]["published"] = {"at": _iso(published), "origin": "local"}
            item["chain"]["readback"] = {"at": _iso(readback), "origin": "local"}
    else:  # discard this cycle: the previous backup is the restore point, and its generation is republished
        recovered = {"reason": "independent verification failed", "mismatched": check["mismatched"]}
        restore_point = start.get("backup") if start["method"] == "restored" else None
        if restore_point:
            shutil.rmtree(work / "catalog", ignore_errors=True)
            shutil.rmtree(publish_dir, ignore_errors=True)
            recovery.restore(restore_point, work / "catalog")
            catalog = _open(work / "catalog")
            publish(catalog, publish_dir, season=season, programs=True)
            recovered.update({"restored_previous": True, "republished": verify_generation(publish_dir)})
        else:
            recovered["restored_previous"] = False

    knowledge = _knowledge_checks(Path(root))
    backup_out = work / "backup-next"
    t2 = clock()
    shutil.rmtree(backup_out, ignore_errors=True)
    backup = None if recovered else {k: v for k, v in recovery.backup(catalog, backup_out).items() if k != "objects"}
    steps["backup"] = round(clock() - t2, 3)
    library = None
    if audit:  # Library Administration: after publication, so audits never delay essential publication
        t3 = clock()
        library = _library_audit(work / "catalog", start, backup_out if backup else None, audit)
        steps["library_audit"] = round(clock() - t3, 3)
        if _library_stop(library, backup_out):
            backup = None
    usage = resource.getrusage(resource.RUSAGE_SELF)
    receipt = {
        "schema": SCHEMA, "stage": stage, "ran": True, "forced": bool(force), "trigger_run": trigger,
        "started_at": _iso(started), "seconds": round(clock() - started, 3), "steps": steps,
        "phases": {"to_verified_publication": round(readback - started, 3),
                   "of_which_catalog_start": steps["start_catalog"],
                   "maintenance_after_publication": round(steps["backup"] + steps.get("library_audit", 0), 3),
                   "rule": "publication latency ends at independent read-back; backup and library audit run after it"},
        "catalog_start": start, "history": chronicle_out, "mechanisms": mechanisms, "conditionals": conditionals, "filing_failures": filing_failures,
        "rejected_artifacts": sorted(m for m, v in mechanisms.items() if v["status"] == "rejected"),
        "publication": {"generation": publication.get("generation"), "files": check["files"],
                        "verified": check["ok"], "mismatched": check["mismatched"]},
        "recovered": recovered, "backup": backup, "knowledge": knowledge, "library": library,
        "research": {"due": new_season, "note": "studies re-run off the game-day path when a new season is filed"},
        "measurement": {"items": len(items), "report": chain_report(items) if items else None,
                        "clock_rule": "segments are timed only when both ends share a clock; mixed segments are excluded"},
        "resources": {"max_rss_mb": round(usage.ru_maxrss / 1024, 1), "cpu_seconds": round(usage.ru_utime + usage.ru_stime, 1),
                      "catalog_bytes": _size(work / "catalog"), "generation_bytes": _size(publish_dir),
                      "backup_bytes": _size(backup_out)},
        "site_untouched": "Stage 2 writes only under its work directory; the production site and data are never written",
    }
    receipt["items"] = items[:500]
    return receipt


def _history(catalog, root, season, requested, enabled, interrupt_after):
    """Reconcile intermediate committed states (cfa_knowledge.chronicle). Outside a Git checkout the cycle files the
    working tree only and says so."""
    from . import chronicle
    if not enabled:
        return {"status": "disabled"}
    try:
        head = chronicle._git(root, "rev-parse", "HEAD").strip()
    except (OSError, chronicle.subprocess.CalledProcessError):
        return {"status": "unavailable", "reason": "not a Git checkout; only the working tree is filed"}
    out = chronicle.reconcile(catalog, root, head, season, interrupt_after=interrupt_after)
    if requested:
        try:
            chronicle._git(root, "merge-base", "--is-ancestor", requested, head)
            out["requested_source"] = {"commit": requested, "included": True}
        except chronicle.subprocess.CalledProcessError:
            out["requested_source"] = {"commit": requested, "included": False,
                                       "note": "the requested commit is not in the checked-out history (shallow or rewritten)"}
    out["status"] = "reconciled"
    out["filed_commits"] = len(out.get("commits", []))
    return out


def _library_audit(cat_dir, start, backup_out, depth):
    """Independent library audit of this cycle's catalog. The history seal travels with the backup: the audit checks the
    previous seal, and the next backup carries a new one."""
    from . import library_audit
    seal = None
    if start.get("method") == "restored" and (Path(start["backup"]) / "history-seal.json").exists():
        seal = json.loads((Path(start["backup"]) / "history-seal.json").read_text())
    result = library_audit.audit(cat_dir, history_seal=seal, semantic=(depth == "full"))
    if backup_out:
        (Path(backup_out) / "history-seal.json").write_text(json.dumps(library_audit.seal(cat_dir)))
    (Path(cat_dir).parent / "library-audit.json").write_text(json.dumps(result, indent=1, sort_keys=True))
    return {"depth": depth, "seal_checked": seal is not None, "summary": result["summary"],
            "seconds": result["coverage"]["seconds"],
            "critical": [f["summary"] for f in result["findings"] if f["severity"] == "critical"][:10]}


def _library_stop(library, backup_out):
    """A critical library finding stops the cycle's retention: this cycle's backup is withheld (deleted), so the two
    previously verified backups stay the restore points, and the cycle exits non-zero so nothing is retained or cached.
    Essential publication has already completed and is unaffected. Returns True when the stop applied."""
    if not library or not library.get("critical"):
        return False
    shutil.rmtree(backup_out, ignore_errors=True)
    library["stop"] = {"action": "backup withheld; cycle failed; previous verified backups retained",
                       "next": "Chief Librarian reviews library-audit.json; set RECORDS_ROOM_STAGE to dormant if the "
                               "finding is not understood; quarantine affected records through the committed register"}
    return True


def _knowledge_checks(root):
    """Authorized knowledge acquisition stays owner-triggered; here committed cycles and contributions are re-validated."""
    from . import learning_cycle, research_intake
    out = {"learning_cycles": {}, "contributions": {}}
    for kind, folder, check in (("learning_cycles", "data/knowledge/public/learning-cycles", learning_cycle.validate),
                                ("contributions", "data/knowledge/contributions", research_intake.validate)):
        for path in sorted((root / folder).glob("*.json")):
            try:
                problems = check(json.loads(path.read_bytes()))
            except ValueError as exc:
                problems = [f"unreadable: {exc}"]
            out[kind][path.name] = {"ok": not problems, "problems": problems[:10]}
    return out


ACCEPTANCE_TIME_LIMIT = 900  # seconds per cycle that starts from a backup (a rebuild is reported, not limited); the 95%-within-5-minutes objective is per item, measured separately


def check_receipts(folder):
    """Acceptance verdicts for the four forced cycles and the dormant default (workflow acceptance job)."""
    r = {p.stem: json.loads(p.read_bytes()) for p in sorted(Path(folder).glob("*.json")) if p.stem != "acceptance"}
    one, two, bad, rec, fb = (r.get(k, {}) for k in ("1-rebuild", "2-restore", "3-rejected", "4-recovered", "5-fallback"))
    checks = {
        "dormant_by_default": r.get("0-dormant", {}).get("ran") is False,
        "rebuild_files_and_verifies": one.get("catalog_start", {}).get("method") == "rebuilt"
        and one.get("filing_failures") == 0 and one.get("publication", {}).get("verified") is True and bool(one.get("backup")),
        "restore_resumes_from_backup": two.get("catalog_start", {}).get("method") == "restored"
        and two.get("catalog_start", {}).get("fingerprint") == (one.get("backup") or {}).get("fingerprint")
        and two.get("filing_failures") == 0 and two.get("publication", {}).get("verified") is True,
        "invalid_artifact_rejected_before_filing": bad.get("rejected_artifacts") == ["cfbd_refresh"]
        and bad.get("mechanisms", {}).get("cfbd_refresh", {}).get("status") == "rejected"
        and bad.get("publication", {}).get("verified") is True,
        "failed_verification_restores_previous": rec.get("publication", {}).get("verified") is False
        and (rec.get("recovered") or {}).get("restored_previous") is True
        and ((rec.get("recovered") or {}).get("republished") or {}).get("ok") is True and rec.get("backup") is None,
        "knowledge_valid": all(v["ok"] for x in (one, two) for kind in (x.get("knowledge") or {}).values() for v in kind.values()),
        "corrupted_latest_backup_falls_back": fb.get("catalog_start", {}).get("method") == "restored"
        and fb.get("catalog_start", {}).get("fallback") is True
        and fb.get("catalog_start", {}).get("fingerprint") == (one.get("backup") or {}).get("fingerprint")
        and fb.get("publication", {}).get("verified") is True,
        "library_audit_ran": all((x.get("library") or {}).get("summary") is not None for x in (one, two, fb))
        and (two.get("library") or {}).get("seal_checked") is True,
        "restored_cycles_within_time_limit": all(x.get("seconds", 1e9) <= ACCEPTANCE_TIME_LIMIT for x in (two, bad, rec, fb)),
        "history_recorded": (one.get("history") or {}).get("status") in ("reconciled", "unavailable")
        and (two.get("history") or {}).get("status") in ("reconciled", "unavailable"),
        "duplicate_trigger_does_nothing": "6-duplicate" in r and (r["6-duplicate"].get("duplicate") is True
                                                                     and r["6-duplicate"].get("backup") is None
                                                                     and "publication" not in r["6-duplicate"]),
    }
    timings = {k: {"seconds": v.get("seconds"), "steps": v.get("steps"), "resources": v.get("resources")}
               for k, v in r.items() if v.get("ran")}
    return {"passed": all(checks.values()), "checks": checks, "measurement": "synthetic (forced acceptance cycles)",
            "timings": timings}


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["--check-receipts"]:
        verdict = check_receipts(argv[1])
        print(json.dumps(verdict, indent=1))
        return 0 if verdict["passed"] else 1
    ap = argparse.ArgumentParser(prog="cfa_knowledge.parallel")
    ap.add_argument("--work", default="build/stage2")
    ap.add_argument("--backup-in", action="append", help="newest first; repeat for retained older backups")
    ap.add_argument("--audit", choices=["none", "structural", "full"], default="structural")
    ap.add_argument("--ledger", default="operations/latency-ledger.json")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--trigger")
    ap.add_argument("--source-sha", help="the commit the dispatching refresh published (recorded and checked)")
    ap.add_argument("--no-history", action="store_true", help="file the working tree only (no commit reconciliation)")
    ap.add_argument("--dedupe", action="store_true", help="acceptance: apply duplicate-trigger protection to a forced cycle")
    ap.add_argument("--to")
    ap.add_argument("--force", action="store_true", help="acceptance only: run even when the stage is not parallel")
    ap.add_argument("--tamper-artifact")
    ap.add_argument("--tamper-publication", action="store_true")
    a = ap.parse_args(argv)
    receipt = run(".", a.work, a.backup_in, a.ledger, a.season, a.trigger, a.force, a.tamper_artifact, a.tamper_publication,
                  audit=None if a.audit == "none" else a.audit, requested_source=a.source_sha, history=not a.no_history,
                  dedupe=True if a.dedupe else None)
    text = json.dumps(receipt, indent=1, sort_keys=True) + "\n"
    if a.to:
        Path(a.to).parent.mkdir(parents=True, exist_ok=True)
        Path(a.to).write_text(text)
    summary = {k: receipt.get(k) for k in ("stage", "ran", "duplicate", "seconds", "filing_failures", "rejected_artifacts",
                                           "recovered")}
    summary["history"] = {k: (receipt.get("history") or {}).get(k) for k in ("status", "base", "filed_commits", "baseline")}
    summary["verified"] = (receipt.get("publication") or {}).get("verified")
    summary["library_stop"] = bool((receipt.get("library") or {}).get("stop"))
    print(json.dumps(summary, indent=1))
    if not receipt.get("ran") or receipt.get("duplicate"):
        return 0
    if ((receipt.get("library") or {}).get("stop")):
        return 1
    return 0 if receipt["filing_failures"] == 0 and receipt["publication"]["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
