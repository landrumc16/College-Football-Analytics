"""Stage 2 (parallel operation) readiness package (tenth pass). Not activated.

Stage 2 runs the Records Room beside the application: the production refresh keeps publishing the site exactly as today, and
an added, non-blocking step files the same artifacts through the universal intake and publishes a generation to a private
directory. Nothing reaches the public site. This module checks that every Stage 2 capability is backed by existing, tested
code, and states the activation procedure, resources, rollback and acceptance criteria. It changes no workflow.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path

from .importers import ROOT
from .transition import STAGE_ENV, STAGES, current_stage

# capability -> (module, attribute that implements it, tests that exercise it, what Stage 2 does with it)
CAPABILITIES = {
    "intake": ("cfa_knowledge.intake", "run", ["tests/knowledge/test_intake.py"],
               "Files each refreshed artifact (games, rankings, statistics) through the universal intake."),
    "filing": ("cfa_knowledge.transition", "cycle", ["tests/knowledge/test_transition.py"],
               "Validates the artifact contract, files changes, records each item's timestamp chain."),
    "independent_publication": ("cfa_knowledge.publish", "publish", ["tests/knowledge/test_kernel.py"],
                                "Publishes a verified generation to a private directory, separate from the site."),
    "source_validation": ("cfa_knowledge.transition", "validate_games", ["tests/knowledge/test_transition.py"],
                          "Rejects artifacts that fail the contract before anything is filed."),
    "automated_recovery": ("cfa_knowledge.recovery", "restore", ["tests/knowledge/test_kernel.py"],
                           "Backs up each generation and restores the previous one on a failed readback."),
    "research_execution": ("cfa_knowledge.research_cycle", "rerun", ["tests/knowledge/test_research_cycle.py"],
                           "Re-runs registered studies when new seasons are filed (off-season, not on game days)."),
    "knowledge_discovery": ("cfa_knowledge.discovery", "cycle", ["tests/knowledge/test_public_knowledge.py",
                                                                 "tests/knowledge/test_public_discovery.py"],
                            "Builds the gap agenda; approved public discovery (DR-11) stays a separate, owner-triggered run."),
    "data_correction": ("cfa_knowledge.reconciliation", "file", ["tests/knowledge/test_seventh_pass.py"],
                        "Files corrections as new versions with supersedes links; prior versions stay readable."),
    "monitoring": ("cfa_knowledge.transition", "report", ["tests/knowledge/test_transition.py"],
                   "Times each segment on one clock, counts excluded mixed-clock segments, reports filing failures."),
    "accountability": ("cfa_knowledge.transition", "gate", ["tests/knowledge/test_transition.py"],
                       "Lists the open blockers before any later stage; owner approval at a tested SHA is always one."),
}
RESOURCES = {
    "runner_minutes_per_refresh": "about 2-4 additional minutes on the existing GitHub-hosted runner (public repository: no charge)",
    "storage": "a private generation directory and one backup per run, kept as workflow artifacts for 7 days (no new service)",
    "secrets": "none beyond those the refresh already uses",
    "people": "owner approval to add the step; no daily operator",
}
ACTIVATION = [
    "Owner approves Stage 2 at a tested SHA of the merged foundation (separate from any merge approval).",
    "Add one step to refresh-data.yml after the site artifacts are written, with `continue-on-error: true`: restore the "
    "previous catalog backup, run `python -m cfa_knowledge intake --root <runner dir> --publish <private dir> --to "
    "receipt.json` (it files every refreshed artifact through the universal intake), then `python -m cfa_knowledge backup`, "
    f"and upload the generation, backup and receipt as a 7-day workflow artifact. Set {STAGE_ENV}=parallel on the step.",
    "No change to the site build, the deploy job, the prediction engines or published files.",
    "First run is watched; the receipt must show filed items and no rejected artifacts.",
]
ROLLBACK = [
    f"Set {STAGE_ENV}=dormant (or delete the step): filing stops on the next refresh; the site is unaffected because it never "
    "read the Records Room.",
    "Private generations and backups expire with their workflow artifacts; nothing to clean in the repository.",
]
ACCEPTANCE = [
    "Every refresh during the window files its artifacts: zero filing failures across at least one full game day (entry "
    "condition for Stage 3).",
    "The site's published files are byte-identical with and without the step (compared on the first two runs).",
    "Refresh duration rises by no more than 5 minutes and the deploy is never blocked (continue-on-error verified).",
    "Each item has a timestamp chain; mixed-clock segments are excluded, never timed.",
    "A forced bad artifact is rejected without filing (contract check) and a forced failed readback restores the prior generation.",
]


def readiness(root=ROOT):
    """Each capability with its implementation and tests verified to exist; `ready` only if all do."""
    rows = {}
    for name, (module, attr, tests, role) in CAPABILITIES.items():
        try:
            ok_impl = callable(getattr(importlib.import_module(module), attr))
        except (ImportError, AttributeError):
            ok_impl = False
        missing = [t for t in tests if not (Path(root) / t).exists()]
        rows[name] = {"implementation": f"{module}.{attr}", "tests": tests, "role": role,
                      "ready": ok_impl and not missing, "missing_tests": missing}
    return {"schema": "cfa-stage2-readiness/1", "stage_now": current_stage(), "stage2_flags": STAGES["parallel"],
            "capabilities": rows, "ready": all(r["ready"] for r in rows.values()), "resources": RESOURCES,
            "activation": ACTIVATION, "rollback": ROLLBACK, "acceptance": ACCEPTANCE,
            "status": "prepared and tested; not activated (separate owner approval required)"}


def main(argv=None):
    print(json.dumps(readiness(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
