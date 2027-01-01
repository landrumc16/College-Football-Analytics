"""The December 31, 2026 postseason scenario, frozen for tests that describe that moment of the season.

Scenario tests assert a particular state of the 2026 postseason (a first-round game still to play, a conditional
quarterfinal, a provisional official-source final). The live files move on as CFBD confirms results, so those tests read
these frozen copies: the exact bytes of main at 8bf20640 (2027-01-01 04:10 UTC), recorded with their sha256 and Git
blob IDs in fixtures/scenario-2026-12-31/MANIFEST.json and checked by tests/test_scenario_provenance.py. Tests that validate the data
about to be published keep reading the live files: nothing here replaces them.
"""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "scenario-2026-12-31"
FROZEN = ("data/cfbd-2026-games.json", "data/cfbd-2026-postseason.json", "data/season-2026-report.json",
          "data/pregame-2026-history.json", "data/postseason-announced-2026.json", "web/public/postseason-2026.json",
          "web/public/fast-results.json", "operations/rapid-state.json")


def raw(rel: str) -> bytes:
    """The frozen bytes of one repository file."""
    return gzip.decompress((FIXTURES / (rel.replace("/", "_") + ".gz")).read_bytes())


def load(rel: str):
    return json.loads(raw(rel))


def overlay(target: Path) -> Path:
    """A repository root at `target`: every path links to the live repository except the frozen files."""
    target = Path(target)

    def mirror(src: Path, dst: Path):
        dst.mkdir(parents=True, exist_ok=True)
        for child in src.iterdir():
            rel = child.relative_to(ROOT).as_posix()
            if rel in FROZEN:
                (dst / child.name).write_bytes(raw(rel))
            elif child.is_dir() and any(f.startswith(rel + "/") for f in FROZEN):
                mirror(child, dst / child.name)
            else:
                os.symlink(child, dst / child.name)

    mirror(ROOT, target)
    return target


def frozen_dir(target: Path) -> Path:
    """Only the frozen files, at their repository paths: the Records Room importer's CFA_OVERLAY directory."""
    target = Path(target)
    for rel in FROZEN:
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        (target / rel).write_bytes(raw(rel))
    return target


def latest_observation() -> str:
    """The newest retrieval or observation time in the frozen files: scenario times start after it."""
    times = [load(r)["retrieved_at"] for r in ("data/cfbd-2026-games.json", "data/cfbd-2026-postseason.json",
                                                "data/postseason-announced-2026.json")]
    times += [e.get("observed_at") or "" for e in load("web/public/fast-results.json")["events"]]
    return max(t for t in times if t)
