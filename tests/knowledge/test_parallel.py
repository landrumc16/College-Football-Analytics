"""Stage 2 parallel operation (fast checks): dormant unless the stage is parallel; the independent reader catches tampering.

The full cycle (restore, intake, publish, verify, recover, back up) runs in the Stage 2 acceptance workflow."""
from __future__ import annotations

import json
from pathlib import Path

from cfa_knowledge import parallel
from cfa_knowledge.catalog import digest


def test_nothing_runs_unless_the_stage_is_parallel(monkeypatch, tmp_path):
    for value in (None, "dormant", "observation", "active", "publish-everything"):
        if value is None:
            monkeypatch.delenv("RECORDS_ROOM_STAGE", raising=False)
        else:
            monkeypatch.setenv("RECORDS_ROOM_STAGE", value)
        receipt = parallel.run(work=tmp_path / "w")
        assert receipt["ran"] is False and receipt["stage"] != "parallel"
    assert not (tmp_path / "w").exists()
    assert parallel.main(["--work", str(tmp_path / "w")]) == 0 and not (tmp_path / "w").exists()


def test_independent_reader_detects_a_changed_or_missing_file(tmp_path):
    files = {"facts.json": b'{"a":1}', "programs/x.json": b"[]"}
    for rel, raw in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes(raw)
    manifest = {"generation": 3, "files": {rel: {"sha256": digest(raw)} for rel, raw in files.items()}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    assert parallel.verify_generation(tmp_path) == {"ok": True, "files": 2, "mismatched": [], "generation": 3}
    (tmp_path / "facts.json").write_bytes(b'{"a":2}')
    (tmp_path / "programs/x.json").unlink()
    assert parallel.verify_generation(tmp_path)["mismatched"] == ["facts.json", "programs/x.json"]


def test_stage2_workflow_is_gated_read_only_and_separate_from_production():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    text = (root / ".github/workflows/records-room-stage2.yml").read_text()
    assert "vars.RECORDS_ROOM_STAGE == 'parallel'" in text
    import re
    # Owner direction (issue #230, Dec 22): the library releases its verified essential facts to the application. Every
    # library job stays read-only except release-facts, which may write only the two released facts files, through the
    # overlap-checked publisher, after site_release's integrity/regression/staleness checks, and can be switched off.
    jobs = dict(b.split(":", 1) for b in re.split(r"\n(?=  [a-z][a-z0-9-]*:\n)", text.split("\njobs:\n", 1)[1]))
    jobs = {k.strip(): v for k, v in jobs.items()}
    assert {"cycle", "release-facts", "audit", "acceptance"} <= set(jobs)
    assert "pages:" not in text and "git push" not in text
    for name, body in jobs.items():
        if name != "release-facts":
            assert "contents: write" not in body and "publish_refresh_snapshot" not in body and "dashboard.yml" not in body, name
    release = jobs["release-facts"]
    assert "needs: cycle" in release and "needs.cycle.outputs.facts == 'true'" in release and "vars.RECORDS_ROOM_PUBLIC != 'off'" in release
    assert re.findall(r"git add (.*)", release) == ["web/public/knowledge/manifest.json web/public/knowledge/facts.json"]
    assert "python -m cfa_knowledge.site_release" in release and "bash scripts/publish_refresh_snapshot.sh" in release
    assert "--published-is-ancestor" in release and "git merge-base --is-ancestor" in release
    assert "contents: read" in jobs["cycle"] and "git diff --exit-code" in jobs["cycle"]  # the cycle itself writes nothing
    # Option B (owner-approved 2026-12-12): production may mention Stage 2 only in the gated, non-failing dispatch step
    # that runs after its deploy; nothing else in a production workflow may read the stage or run Stage 2 code.
    import re
    dispatch_steps = 0
    for name in ("refresh-data.yml", "refresh-polls.yml", "dashboard.yml"):
        p = root / ".github/workflows" / name
        if not p.exists():
            continue
        steps = re.split(r"\n(?=      - (?:name|uses):)", p.read_text())  # one block per job step
        for i, step in enumerate(steps):
            if not any(k in step for k in ("parallel", "RECORDS_ROOM_STAGE", "dispatch_stage2")):
                continue
            assert name != "dashboard.yml"
            assert step.rstrip().endswith("run: bash scripts/dispatch_stage2.sh"), step
            assert re.search(r"if: .*refs/heads/main.*vars\.RECORDS_ROOM_STAGE == 'parallel'", step), step
            assert "continue-on-error: true" in step and "timeout-minutes: 2\n" in step
            assert "GH_TOKEN: ${{ github.token }}" in step and "secrets." not in step
            env = [ln.strip() for ln in step.split("env:", 1)[1].splitlines()[1:] if ":" in ln and not ln.strip().startswith("run:")]
            assert env == ["GH_TOKEN: ${{ github.token }}", "RECORDS_ROOM_STAGE: ${{ vars.RECORDS_ROOM_STAGE }}"], env
            assert any("deploy" in s.split("\n", 1)[0].lower() for s in steps[:i]), "dispatch must follow the deploy"
            dispatch_steps += 1
    assert dispatch_steps == 3


def test_acceptance_verdict_needs_every_forced_cycle_to_behave(tmp_path):
    ok = {"ran": True, "seconds": 500, "filing_failures": 0, "publication": {"verified": True}, "recovered": None,
          "knowledge": {"learning_cycles": {"a.json": {"ok": True}}, "contributions": {}},
          "library": {"summary": {"by_severity": {}}, "seal_checked": True}}
    receipts = {
        "0-dormant": {"ran": False},
        "1-rebuild": {**ok, "seconds": 1500, "catalog_start": {"method": "rebuilt"}, "backup": {"fingerprint": "f1"}},
        "2-restore": {**ok, "catalog_start": {"method": "restored", "fingerprint": "f1"}, "backup": {"fingerprint": "f1"}},
        "3-rejected": {**ok, "rejected_artifacts": ["cfbd_refresh"], "mechanisms": {"cfbd_refresh": {"status": "rejected"}}},
        "4-recovered": {**ok, "publication": {"verified": False}, "backup": None,
                        "recovered": {"restored_previous": True, "republished": {"ok": True}}},
        "5-fallback": {**ok, "catalog_start": {"method": "restored", "fingerprint": "f1", "fallback": True,
                                               "rejected_backups": [{"backup": "b0", "reason": "corrupt"}]}},
        "6-duplicate": {"ran": True, "duplicate": True, "backup": None, "history": {"status": "reconciled"}},
    }
    ok["history"] = {"status": "reconciled"}
    for k in ("1-rebuild", "2-restore"):
        receipts[k]["history"] = {"status": "reconciled"}
    for name, r in receipts.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(r))
    verdict = parallel.check_receipts(tmp_path)
    assert verdict["passed"], verdict["checks"]
    receipts["4-recovered"]["recovered"]["restored_previous"] = False
    receipts["2-restore"]["catalog_start"]["fingerprint"] = "other"
    for name, r in receipts.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(r))
    failed = {k for k, v in parallel.check_receipts(tmp_path)["checks"].items() if not v}
    assert failed == {"failed_verification_restores_previous", "restore_resumes_from_backup"}
    receipts["4-recovered"]["recovered"]["restored_previous"] = True
    receipts["2-restore"]["catalog_start"]["fingerprint"] = "f1"
    receipts["5-fallback"]["catalog_start"]["fallback"] = False
    receipts["2-restore"]["library"] = None
    for name, r in receipts.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(r))
    failed = {k for k, v in parallel.check_receipts(tmp_path)["checks"].items() if not v}
    assert failed == {"corrupted_latest_backup_falls_back", "library_audit_ran"}
    receipts["5-fallback"]["catalog_start"]["fallback"] = True
    receipts["2-restore"]["library"] = {"summary": {}, "seal_checked": True}
    receipts["6-duplicate"]["publication"] = {"verified": True}
    receipts["1-rebuild"]["history"] = None
    for name, r in receipts.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(r))
    failed = {k for k, v in parallel.check_receipts(tmp_path)["checks"].items() if not v}
    assert failed == {"duplicate_trigger_does_nothing", "history_recorded"}


def test_a_corrupted_latest_backup_falls_back_to_the_previous_one(tmp_path):
    from cfa_knowledge import recovery
    from cfa_knowledge.library_fixtures import Fixture
    fx = Fixture(tmp_path / "fx")
    fx.build()
    older, latest = tmp_path / "b-older", tmp_path / "b-latest"
    recovery.backup(fx.cat, older)
    recovery.backup(fx.cat, latest)
    sqlite = latest / "catalog.sqlite"
    raw = bytearray(sqlite.read_bytes())
    raw[len(raw) // 2] ^= 0x01
    sqlite.write_bytes(bytes(raw))
    catalog, start = parallel._start_catalog([latest, tmp_path / "missing", older], tmp_path / "w")
    assert start["method"] == "restored" and start["fallback"] is True and start["backup"] == str(older)
    assert [r["backup"] for r in start["rejected_backups"]] == [str(latest), str(tmp_path / "missing")]
    assert start["fingerprint"] == fx.cat.fingerprint() == catalog.fingerprint()


def test_a_critical_library_finding_withholds_the_backup_and_fails_the_cycle(tmp_path, monkeypatch):
    backup = tmp_path / "backup-next"
    backup.mkdir()
    (backup / "backup-manifest.json").write_text("{}")
    assert parallel._library_stop({"critical": []}, backup) is False and backup.exists()
    library = {"critical": ["history seal mismatch"]}
    assert parallel._library_stop(library, backup) is True
    assert not backup.exists() and "previous verified backups retained" in library["stop"]["action"]
    receipt = {"ran": True, "filing_failures": 0, "publication": {"verified": True}, "library": library}
    monkeypatch.setattr(parallel, "run", lambda *a, **k: receipt)
    assert parallel.main(["--work", str(tmp_path / "w")]) == 1
    receipt["library"] = {"critical": []}
    assert parallel.main(["--work", str(tmp_path / "w")]) == 0


def test_emergency_stop_instructions_cover_every_waiting_run_state():
    text = (Path(__file__).resolve().parents[2] / ".github/workflows/records-room-stage2.yml").read_text()
    for state in ("in_progress", "queued", "pending", "waiting"):
        assert f"status={state}" in text
