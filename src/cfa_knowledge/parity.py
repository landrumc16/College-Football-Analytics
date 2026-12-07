"""Analytical parity: rebuild the frozen engine's input from the catalog and prove it is byte-identical.

The incumbent engine (model.py, pipeline.py, predictions.py; hash-guarded) reads data/cfbd-2026-games.json. If the
catalog reproduces that file exactly, every output the unchanged engine computes from the catalog is identical too.
`engine_parity()` also runs the unchanged report build on both inputs in scratch copies and compares the outputs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .catalog import Catalog, digest

ROOT = Path(__file__).resolve().parents[2]
GAME_FIELDS = ("game_id", "season", "week", "home", "away", "completed", "home_score", "away_score", "neutral_site", "start_date")


def cfbd_games_document(catalog: Catalog) -> bytes:
    """data/cfbd-2026-games.json from catalog records: the current game versions named by the latest CFBD run receipt,
    plus the rows that receipt holds for review, in the receipt's row order and the file's own formatting."""
    receipts = [r for r in catalog.current(["run_receipt"]) if r["payload"]["source_id"] == "cfbd"]
    if not receipts:
        raise LookupError("no CFBD run receipt filed")
    receipt = max(receipts, key=lambda r: r["payload"]["snapshot_metadata"].get("retrieved_at") or "")["payload"]
    wanted = set(receipt["provider_game_ids"])
    rows = []
    for g in catalog.current(["game"]):
        p = g["payload"]
        if p.get("provider_game_id") in wanted:
            rows.append({"game_id": p["provider_game_id"], "season": p["season"], "week": p["week"], "home": p["home"], "away": p["away"],
                         "completed": p["completed"], "home_score": p["home_score"], "away_score": p["away_score"],
                         "neutral_site": p["neutral_site"], "start_date": p["start_date"]})
    found = {r["game_id"] for r in rows}
    if found != wanted:
        raise LookupError(f"{len(wanted - found)} filed games are missing from the catalog")
    rows += [{k: g.get(k) for k in GAME_FIELDS} for g in receipt["held_for_review"]]
    rows.sort(key=lambda r: (r["week"], r["game_id"]))
    order, meta = receipt["field_order"], receipt["snapshot_metadata"]
    rows = [{k: r[k] for k in order["row"]} for r in rows]
    nested = {k: {f: meta[k][f] for f in fields} for k, fields in order["nested"].items()}
    doc = {k: rows if k == "games" else nested.get(k, meta.get(k)) for k in order["document"]}
    return (json.dumps(doc, indent=2) + "\n").encode()


def input_parity(catalog: Catalog, original=ROOT / "data/cfbd-2026-games.json"):
    rebuilt, raw = cfbd_games_document(catalog), Path(original).read_bytes()
    result = {"file": "data/cfbd-2026-games.json", "original_sha256": digest(raw), "rebuilt_sha256": digest(rebuilt),
              "byte_identical": rebuilt == raw, "bytes": len(raw)}
    if rebuilt != raw:
        a, b = json.loads(raw), json.loads(rebuilt)
        result["differences"] = [x for x, y in zip(a["games"], b["games"]) if x != y][:5]
    return result, rebuilt


def engine_parity(catalog: Catalog, season=2026):
    """Run `python -m cfb_analytics.report` (unchanged) in two scratch copies: one with the committed input, one with
    the catalog-rebuilt input. Compare every file the build writes."""
    parity, rebuilt = input_parity(catalog)
    outputs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for label, payload in (("committed", None), ("catalog", rebuilt)):
            work = Path(tmp) / label
            shutil.copytree(ROOT / "data", work / "data")
            if payload is not None:
                (work / "data/cfbd-2026-games.json").write_bytes(payload)
            before = {p: digest(p.read_bytes()) for p in (work / "data").rglob("*") if p.is_file()}
            env = {"PYTHONPATH": f"{ROOT / 'src'}:{ROOT}", "PATH": "/usr/bin:/bin", "HOME": tmp}
            proc = subprocess.run([sys.executable, "-m", "cfb_analytics.report", "--season", str(season)], cwd=work, env=env,
                                  capture_output=True, text=True, timeout=1800)
            if proc.returncode:
                raise RuntimeError(f"report build failed ({label}): {proc.stderr[-2000:]}")
            outputs[label] = {str(p.relative_to(work)): (digest(p.read_bytes()), _without_clock(p))
                              for p in (work / "data").rglob("*") if p.is_file() and before.get(p) != digest(p.read_bytes())}
    changed = sorted(set(outputs["committed"]) | set(outputs["catalog"]))
    rows = []
    for f in changed:
        a, b = outputs["committed"].get(f, (None, None)), outputs["catalog"].get(f, (None, None))
        rows.append({"file": f, "committed_input_sha256": a[0], "catalog_input_sha256": b[0],
                     "sha256_without_generated_at": [a[1], b[1]], "identical_except_generated_at": a[1] == b[1] and a[1] is not None})
    return {"input": parity, "engine_command": f"python -m cfb_analytics.report --season {season}",
            "clock_field": "top-level generated_at is the build's wall-clock time; two runs on the same input differ only there",
            "outputs_compared": rows, "all_outputs_identical": bool(rows) and all(r["identical_except_generated_at"] for r in rows)}


def _without_clock(path):
    """Hash of an output with only its top-level generated_at removed (JSON); other files hash as they are."""
    raw = path.read_bytes()
    try:
        doc = json.loads(raw)
    except ValueError:
        return digest(raw)
    if isinstance(doc, dict):
        doc.pop("generated_at", None)
    return digest(json.dumps(doc, sort_keys=True).encode())
