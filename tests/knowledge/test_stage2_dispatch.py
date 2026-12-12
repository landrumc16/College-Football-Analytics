"""Option B: production starts a Stage 2 cycle by workflow_dispatch with the built-in GITHUB_TOKEN. scripts/dispatch_stage2.sh
is exercised with a fake `gh` that records its arguments: dormant enforcement, source identification, retries, failure
detection, and never failing the production run."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHA = "0123456789abcdef0123456789abcdef01234567"


def dispatch(tmp_path, *args, fail_times=0, **env):
    fake = tmp_path / "bin"
    fake.mkdir(exist_ok=True)
    calls, count = tmp_path / "calls.txt", tmp_path / "count"
    (fake / "gh").write_text(f"""#!/usr/bin/env bash
n=$(cat {count} 2>/dev/null || echo 0); n=$((n+1)); echo $n > {count}
echo "$*" >> {calls}
[ "$n" -gt {fail_times} ]
""")
    (fake / "gh").chmod(0o755)
    out = tmp_path / "out.txt"
    base = {"PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_OUTPUT": str(out), "GITHUB_STEP_SUMMARY": str(tmp_path / "sum"),
            "GITHUB_REPOSITORY": "owner/repo", "GITHUB_RUN_ID": "777", "STAGE2_DISPATCH_BACKOFF": "0",
            "HOME": str(tmp_path)}
    r = subprocess.run(["bash", str(ROOT / "scripts/dispatch_stage2.sh"), *args], cwd=ROOT, env={**base, **env},
                       capture_output=True, text=True)
    return (r.returncode, out.read_text() if out.exists() else "",
            calls.read_text().splitlines() if calls.exists() else [], r.stdout)


def test_dormant_stage_dispatches_nothing(tmp_path):
    code, out, calls, _ = dispatch(tmp_path, SHA, RECORDS_ROOM_STAGE="dormant")
    assert code == 0 and out == "stage2_dispatch=dormant\n" and calls == []
    code, out, calls, _ = dispatch(tmp_path, SHA)  # unset is dormant too
    assert code == 0 and "dormant" in out and calls == []


def test_parallel_stage_dispatches_the_published_commit_once(tmp_path):
    code, out, calls, _ = dispatch(tmp_path, SHA, RECORDS_ROOM_STAGE="parallel")
    assert code == 0 and out == "stage2_dispatch=ok\n" and len(calls) == 1
    assert calls[0] == (f"workflow run records-room-stage2.yml --ref main --repo owner/repo -f mode=cycle "
                        f"-f source_sha={SHA} -f trigger_run=777")


def test_default_source_is_the_checked_out_commit(tmp_path):
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    _, _, calls, _ = dispatch(tmp_path, RECORDS_ROOM_STAGE="parallel")
    assert f"source_sha={head}" in calls[0]


def test_transient_failure_is_retried_and_persistent_failure_is_reported_without_failing(tmp_path):
    code, out, calls, _ = dispatch(tmp_path, SHA, fail_times=2, RECORDS_ROOM_STAGE="parallel")
    assert code == 0 and out == "stage2_dispatch=ok\n" and len(calls) == 3
    other = tmp_path / "again"
    other.mkdir()
    code, out, calls, stdout = dispatch(other, SHA, fail_times=9, RECORDS_ROOM_STAGE="parallel")
    assert code == 0 and out == "stage2_dispatch=failed\n" and len(calls) == 3
    assert "::warning::" in stdout and "next cycle reconciles" in (other / "sum").read_text()


def test_an_invalid_source_is_never_dispatched(tmp_path):
    code, out, calls, _ = dispatch(tmp_path, "main", RECORDS_ROOM_STAGE="parallel")
    assert code == 0 and out == "stage2_dispatch=invalid_source\n" and calls == []


def test_probe_mode_is_allowed_while_dormant_and_carries_a_hold(tmp_path):
    code, out, calls, _ = dispatch(tmp_path, SHA, STAGE2_MODE="probe", STAGE2_HOLD="60", STAGE2_REF="feature")
    assert code == 0 and "ok" in out and calls[0].endswith("-f mode=probe -f source_sha=" + SHA + " -f trigger_run=777 -f hold=60")
    assert "--ref feature" in calls[0]
