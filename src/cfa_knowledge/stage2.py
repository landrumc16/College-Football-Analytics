"""Stage 2 (parallel operation) readiness package (tenth pass). Not activated.

Stage 2 runs the Records Room beside the application: the production refresh keeps publishing the site exactly as today, and
a separate workflow (records-room-stage2.yml, cfa_knowledge.parallel) files the same artifacts through the universal intake
and publishes a generation to a private directory. Nothing reaches the public site. This module checks that every Stage 2
capability is backed by existing, tested code, and states the activation procedure, resources, rollback and acceptance.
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
    "parallel_cycle": ("cfa_knowledge.parallel", "run", ["tests/knowledge/test_parallel.py"],
                       "One gated nonproduction cycle per production refresh: restore, validate, file, publish, verify, recover."),
    "contributor_intake": ("cfa_knowledge.research_intake", "validate", ["tests/knowledge/test_research_intake.py"],
                           "Re-validates committed research contributions and learning cycles each cycle."),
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
    "runner_minutes_per_cycle": "one separate job after each successful production refresh: about 8-9 minutes measured locally "
                                "(restore about 4, intake and publication about 1, backup about 4); public repository, so no charge",
    "storage": "one catalog backup (about 400 MB) in the Actions cache, plus the receipt and private generation (about 47 MB) "
               "as a 7-day workflow artifact; no new service",
    "memory": "about 0.9 GB peak (measured locally), within a standard runner",
    "secrets": "none (the cycle reads committed data; it calls no provider)",
    "people": "owner approval to set the variable; no daily operator",
}
WORKFLOW = ".github/workflows/records-room-stage2.yml"
ACTIVATION = [
    "Owner approves Stage 2 at a tested SHA (separate from any merge approval) after the workflow is on main.",
    f"Set the repository variable {STAGE_ENV} to `parallel` (Settings > Secrets and variables > Actions > Variables). "
    f"{WORKFLOW} then runs one cycle after each successful 'Refresh college football data' or 'Refresh official college "
    "football polls' run on main. No production workflow is edited.",
    "Each cycle restores the previous catalog backup (cache), files the committed artifacts, publishes and independently "
    "verifies a private generation, restores the previous one on a failed verification, and keeps the receipt for 7 days.",
    "The first cycles are watched: the receipt must show zero filing failures, a verified generation and no tracked-file change.",
]
ROLLBACK = [
    f"Delete the {STAGE_ENV} variable or set it to `dormant`: the next refresh triggers nothing. The site is unaffected "
    "because Stage 2 never writes the repository or the site.",
    "Cached backups and workflow artifacts expire on their own (7 days); nothing to clean in the repository.",
]
ACCEPTANCE = [
    "Forced acceptance (workflow acceptance job, no activation): dormant by default; a rebuild files and verifies; a restored "
    "cycle resumes from the exact backup fingerprint; an invalid games artifact is rejected before filing; a corrupted "
    "generation fails independent verification and the previous one is restored and republished; no tracked file changes.",
    "Live window (after activation): zero filing failures across every cycle of the bowl season and the CFP; every cycle "
    "finishes before the next production refresh; production refresh duration and deploys unchanged (separate workflow).",
    "Each item has a timestamp chain; mixed-clock segments are excluded, never timed. Postseason chains are labelled actual "
    "but not representative; the 95%-within-5-minutes objective is judged only on representative regular-season coverage.",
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
