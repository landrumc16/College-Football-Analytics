"""Catalog-format test fixtures, built by the real filing and publication path.

A browser suite describes its controlled data in the repository's own artifact formats (a poll snapshot, a postseason
listing, official selections). `build()` files them with the unchanged importers into a scratch catalog, applies any
requested withdrawals (no official field yet, no postseason games yet) and publishes one verified generation. The suite
then serves that generation, so the catalog path is tested with the same data and assertions as the existing files.
Scratch only: the fixture never touches build/knowledge or web/public.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .catalog import Catalog
from .identity import Identities, cfa_id

WITHDRAWALS = {"selection", "postseason_games", "cfp_rankings"}


def build(spec: dict, out_dir, season=2026):
    unknown = set(spec.get("withdraw", [])) - WITHDRAWALS
    if unknown:
        raise ValueError(f"unknown withdrawal {sorted(unknown)}")
    with tempfile.TemporaryDirectory(prefix="cfa-fixture-") as tmp:
        overlay = Path(tmp) / "overlay"
        for rel, value in spec.get("overlay", {}).items():
            target = overlay / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(value, indent=1) + "\n")
        previous = os.environ.get("CFA_OVERLAY")
        os.environ["CFA_OVERLAY"] = str(overlay)
        try:
            from .importers import organization_registry, populate
            from .publish import publish
            catalog = Catalog(Path(tmp) / "catalog.sqlite", Path(tmp) / "objects", durable=False)
            # Fixture names (an FCS opponent, a renamed bowl) get identities in this scratch registry only.
            populate(catalog, history=False, identities=Identities(organization_registry(write=False)))
            for item in spec.get("withdraw", []):
                if item == "selection":
                    catalog.withdraw(cfa_id("selection", f"cfp/{season}/official-field"), "fixture: before Selection Sunday")
                if item == "postseason_games":
                    for g in catalog.current(["game"]):
                        if g["payload"].get("season_type") == "postseason":
                            catalog.withdraw(g["record_id"], "fixture: no postseason games listed yet")
                if item == "cfp_rankings":
                    for r in catalog.current(["ranking_release"]):
                        if r["payload"].get("poll") == "CFP Rankings":
                            catalog.withdraw(r["record_id"], "fixture: no CFP rankings in this scenario")
            return publish(catalog, out_dir, season=season)
        finally:
            if previous is None:
                os.environ.pop("CFA_OVERLAY", None)
            else:
                os.environ["CFA_OVERLAY"] = previous
