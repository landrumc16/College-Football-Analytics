"""Recovery and rollback drill from an independently retained backup (nonproduction).

    python -m cfa_knowledge drill --from <backup dir> --work <scratch> [--expect <published generation dir>] [--to report.json]

Run on a machine that did not build the catalog (CI runs it on a separate runner from a downloaded backup artifact):
  1. restore the backup into a fresh folder; the restore re-hashes every object and refuses a fingerprint mismatch;
  2. publish a generation from the restored catalog and compare it with the generation published before the backup
     (facts, catalog and research files byte-identical; index manifest identical);
  3. file one labelled synthetic change (an AP release with #1 and #2 swapped) and publish; the change is visible;
  4. roll back: restore the same backup into a second folder and publish into the same public folder; every public file
     returns to the pre-change bytes, and the generation number keeps increasing so readers never see an older number.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import recovery
from .catalog import Catalog, digest

PUBLIC = ("facts.json", "catalog.json", "research.json")


def _hashes(pub: Path):
    manifest = json.loads((pub / "manifest.json").read_bytes())
    out = {name: digest((pub / name).read_bytes()) for name in PUBLIC}
    out["index"] = manifest["files"][manifest["index"]]["sha256"]
    return out, manifest


def drill(backup_dir, work, expect=None):
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    report = {"backup": json.loads((Path(backup_dir) / "backup-manifest.json").read_text())["fingerprint"]}
    report["restore"] = recovery.restore(backup_dir, work / "restored")
    restored = Catalog(work / "restored" / "catalog.sqlite", work / "restored" / "objects")
    public = work / "public"
    from .publish import publish
    first = publish(restored, public)
    before, m1 = _hashes(public)
    report["published_from_backup"] = {"generation": first["generation"], "files": before}
    if expect:
        original, _ = _hashes(Path(expect))
        report["matches_original_generation"] = original == before
        report["original"] = original

    from .lifecycle_demo import single_update
    change = single_update(restored, "ap", public)
    after, m2 = _hashes(public)
    facts = json.loads((public / "facts.json").read_bytes())
    report["change"] = {**change, "facts_changed": after["facts.json"] != before["facts.json"],
                        "visible": facts["rankings"]["latest"]["AP Top 25"]["entries"][0]["team"] == change["new_first"]}

    recovery.restore(backup_dir, work / "rollback")
    rollback = Catalog(work / "rollback" / "catalog.sqlite", work / "rollback" / "objects")
    # Continue the public generation sequence: the rolled-back catalog records the generations it is replacing.
    while len(rollback.generations("essential")) < m2["generation"]:
        rollback.record_generation("essential", "superseded-by-rollback", 0, rollback.outbox_high_water())
    third = publish(rollback, public)
    restored_hashes, m3 = _hashes(public)
    report["rollback"] = {"generation": third["generation"], "files": restored_hashes,
                          "identical_to_pre_change": restored_hashes == before,
                          "generation_increased": m3["generation"] > m2["generation"] > m1["generation"],
                          "fingerprint_restored": m3["catalog_fingerprint"] == report["backup"]}
    report["ok"] = bool(report["restore"]["ok"] and report["change"]["facts_changed"] and report["change"]["visible"]
                        and report["rollback"]["identical_to_pre_change"] and report["rollback"]["generation_increased"]
                        and report["rollback"]["fingerprint_restored"] and report.get("matches_original_generation", True))
    return report
