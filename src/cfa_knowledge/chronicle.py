"""Historical event preservation: file every committed artifact state, in commit order, even when cycles are missed.

Production commits each refresh to Git. A Stage 2 cycle can be missed (no trigger), superseded (GitHub keeps only the
newest pending run of a concurrency group) or interrupted, so the state committed at an intermediate commit would otherwise
exist only in Git. Before filing the current state, a cycle walks the first-parent history of the source commit back to
the last commit it has already reconciled, and files each intermediate commit's artifacts oldest first through the
universal intake. Nothing new is invented:

  * every version keeps the artifact's own observation time (retrieved_at, recorded_at); the catalog's stale rule refuses an
    older observation, so chronology cannot be reordered;
  * each reconciled commit gets one receipt (run_receipt, id history/<sha>) holding the Git committer time, labelled as the
    time the state was committed, never as an observation time;
  * a commit with a receipt is never filed again (duplicate dispatches, retries); a commit without one is refiled whole
    (interruption), and the intake's own idempotence makes the repeat harmless;
  * forecasts are filed once under their recording time and never revised.

When no reconciled commit is found (a catalog rebuilt from the repository, which already holds the current state, or a gap
longer than the walk limit), the source commit is recorded as the baseline and earlier states stay in Git; the receipt says so.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .identity import cfa_id
from .intake import ARTIFACTS, Intake

WALK_LIMIT = 300  # first-parent commits examined per cycle (about three weeks of refreshes)


class ChronicleInterrupted(RuntimeError):
    """Raised by the fault-injection hook to simulate a crash between commits."""


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


def _paths(season):
    return {template.format(season=season): (mechanism, method) for mechanism, (template, method) in ARTIFACTS.items()}


def receipt_id(sha):
    return cfa_id("run_receipt", f"history/{sha}")


def pending(catalog, root, source, season=2026, limit=WALK_LIMIT):
    """(base, commits): the newest reconciled ancestor of `source` and the commits after it that changed an artifact,
    oldest first. base is None when no reconciled commit lies within `limit` first-parent commits."""
    chain = _git(root, "rev-list", "--first-parent", f"--max-count={limit}", source).split()
    paths = list(_paths(season))
    base, newer = None, []
    for sha in chain:
        if catalog.resolve(receipt_id(sha))["available"]:
            base = sha
            break
        newer.append(sha)
    if base is None:
        return None, []
    touched = set(_git(root, "rev-list", "--first-parent", f"{base}..{source}", "--", *paths).split())
    return base, [sha for sha in reversed(newer) if sha in touched]


def _commit_info(root, sha):
    parent, committed, subject = _git(root, "show", "-s", "--format=%P%x1f%cI%x1f%s", sha).rstrip("\n").split("\x1f")
    return {"commit": sha, "parent": (parent.split() or [None])[0], "committed_at": committed, "subject": subject[:200]}


def _file_receipt(intake, info, artifacts, kind):
    rid = receipt_id(info["commit"])
    if intake.catalog.resolve(rid)["available"]:
        return rid
    intake._file({"record_id": rid, "kind": "run_receipt", "title": f"History reconciliation: {info['commit'][:12]}",
                  "payload": {"mechanism": "history_reconciliation", "kind": kind, **info, "artifacts": artifacts,
                              "time_rule": "committed_at is the Git committer time of this state; every filed version "
                                           "keeps its artifact's own observation time"},
                  "source_ids": ["cfa-research"], "facets": {"subject": ["acquisition", "run-receipt", "history-reconciliation"]},
                  "verification": "verified", "provenance": "observed"})
    return rid


def reconcile(catalog, root=".", source="HEAD", season=2026, limit=WALK_LIMIT, interrupt_after=None):
    """File every unreconciled committed state between the last reconciled commit and `source`, oldest first."""
    source = _git(root, "rev-parse", source).strip()
    intake = Intake(catalog)
    if catalog.resolve(receipt_id(source))["available"]:
        return {"source": source, "duplicate": True, "base": source, "commits": [], "note": "source already reconciled"}
    base, commits = pending(catalog, root, source, season, limit)
    out = {"source": source, "duplicate": False, "base": base, "commits": []}
    if base is None:  # nothing reconciled within reach: record the baseline, never backfill or invent earlier states
        _file_receipt(intake, _commit_info(root, source), {}, "baseline")
        out["baseline"] = True
        out["note"] = (f"no reconciled commit within {limit} first-parent commits; {source[:12]} recorded as the baseline "
                       "and earlier states remain in Git")
        return out
    paths = _paths(season)
    for n, sha in enumerate(commits):
        if interrupt_after is not None and n >= interrupt_after:
            raise ChronicleInterrupted(f"simulated interruption before commit {n + 1} of {len(commits)}")
        info = _commit_info(root, sha)
        changed = set(_git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-m", "--first-parent", sha).split())
        artifacts = {}
        for path, (mechanism, method) in paths.items():
            if path not in changed:
                continue
            try:
                doc = json.loads(_git(root, "show", f"{sha}:{path}"))
            except (subprocess.CalledProcessError, ValueError) as exc:  # deleted or unreadable at this commit
                artifacts[mechanism] = {"status": "not_filed", "reason": f"{type(exc).__name__}"[:80]}
                continue
            result = (intake.games(doc, mechanism=mechanism, artifact=f"{path}@{sha[:12]}") if method == "games"
                      else getattr(intake, method)(doc, mechanism=mechanism))
            artifacts[mechanism] = {"status": "filed", "outcomes": result.get("outcomes", {})}
        _file_receipt(intake, info, artifacts, "intermediate" if sha != source else "source")
        out["commits"].append({**info, "artifacts": artifacts})
    if not commits or commits[-1] != source:  # the source changed no artifact: still mark it reconciled
        _file_receipt(intake, _commit_info(root, source), {}, "source_without_artifact_change")
    return out


def chronology(catalog, record_id):
    """Every version of one record with its observation time and the commit receipts, for demonstrations and audits."""
    with catalog.connect() as c:
        rows = c.execute("SELECT version, observed_at, event_at, sha256 FROM versions WHERE record_id=? ORDER BY version",
                         (record_id,)).fetchall()
    return [dict(r) for r in rows]


if __name__ == "__main__":  # pragma: no cover - manual inspection
    import sys
    from .parallel import _open
    print(json.dumps(reconcile(_open(Path(sys.argv[1])), sys.argv[2] if len(sys.argv) > 2 else "."), indent=1))
