"""The production analytical sequence, run unchanged in an isolated scratch tree.

Each step is the exact command production runs (refresh-data.yml, dashboard.yml). The tree is a copy of the files the
engines read; `engine_shim` pins the wall clock so outputs are byte-comparable, and records every file each step opens.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREE = ["src", "scripts", "data", "research", "operations", "docs/evidence/v9", "docs/evidence/v10", "web/public", "tests/fixtures"]

# (name, module, args, published outputs). The product each step stands for is in the name.
STEPS = [
    ("official_predictions_cfp_simulation", "cfb_analytics.report", ["--season", "2026"],
     ["data/season-2026-report.json", "data/pregame-2026-history.json"]),
    ("standard_momentum_conference_simulations", "cfb_analytics.dual_publish", ["--out", "web/public/dual-projections.json"],
     ["web/public/dual-projections.json"]),
    ("prediction_explanations", "cfb_analytics.explain_publish", [], ["web/public/prediction-explanations.json"]),
    ("advanced_statistics", "cfb_analytics.v8_publish", ["--season", "2026"], ["web/public/v8-team-stats.json"]),
    ("prediction_accountability_v9", "scripts.v9_accountability", ["--retain", "--output", "web/public/v9-accountability.json"],
     ["web/public/v9-accountability.json"]),
    ("prediction_accountability_v10", "cfb_analytics.model_accountability", ["--output", "web/public/v10-model-accountability.json"],
     ["web/public/v10-model-accountability.json"]),
    ("team_outlook", "cfb_analytics.team_outlook", ["--output", "web/public/v10-team-outlook.json"], ["web/public/v10-team-outlook.json"]),
    ("national_intelligence", "cfb_analytics.national_intelligence",
     ["--outlook", "web/public/v10-team-outlook.json", "--output", "web/public/v10-national.json"], ["web/public/v10-national.json"]),
    ("cfp_paths", "cfb_analytics.playoff_paths", ["--outlook", "web/public/v10-team-outlook.json", "--output", "web/public/v10-playoff-paths.json"],
     ["web/public/v10-playoff-paths.json"]),
]


def make_tree(dest: Path, source: Path = ROOT):
    for rel in TREE:
        src = source / rel
        if src.exists():
            shutil.copytree(src, dest / rel, ignore=shutil.ignore_patterns("__pycache__", "node_modules"), symlinks=False)
    return dest


def tree_hashes(tree: Path):
    return {str(p.relative_to(tree)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(tree.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def run_pipeline(tree: Path, pinned: str, steps=STEPS):
    """Run every step in `tree`. Returns per-step return code, the inputs it opened (inside the tree) and its stderr tail."""
    env = {"PYTHONPATH": f"{tree / 'src'}:{tree}:{ROOT / 'src'}", "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "HOME": str(tree), "TZ": "UTC", "PYTHONHASHSEED": "0"}
    results = []
    for name, module, args, outputs in steps:
        audit = tree / f".audit-{name}"
        proc = subprocess.run([sys.executable, "-m", "cfa_knowledge.engine_shim", pinned, str(audit), module, *args],
                              cwd=tree, env=env, capture_output=True, text=True, timeout=3600)
        opened = sorted({str(Path(p).resolve().relative_to(tree.resolve())) for p in
                         (audit.read_text().split() if audit.exists() else [])
                         if Path(p).resolve().is_relative_to(tree.resolve()) and "__pycache__" not in p and not p.endswith(".py")})
        outside = sorted({p for p in (audit.read_text().split() if audit.exists() else [])
                          if Path(p).resolve().is_relative_to(ROOT) and not Path(p).resolve().is_relative_to(tree.resolve())
                          and "__pycache__" not in p and not p.endswith(".py")})
        audit.unlink(missing_ok=True)
        results.append({"step": name, "command": f"python -m {module} {' '.join(args)}".strip(), "returncode": proc.returncode,
                        "inputs": [p for p in opened if not p.startswith(".audit")], "outputs": outputs, "reads_outside_tree": outside,
                        "stderr_tail": proc.stderr[-1500:] if proc.returncode else ""})
    return results


CODE = ["src", "scripts"]


def is_temporary(rel):
    name = Path(rel).name
    return name.startswith((".v31-", "tmp")) or ".tmp." in name


def external_inputs(discovery):
    """Inputs read before any step of the sequence writes them: what the catalog must supply."""
    written, external = set(), []
    for step in discovery:
        for rel in step["inputs"]:
            if rel not in written and rel not in external and not is_temporary(rel):
                external.append(rel)
        written |= set(step["outputs"])
    return external


def _changed(before, after):
    return sorted(p for p, h in after.items() if before.get(p) != h and not p.startswith(".audit"))


def engine_parity(catalog, pinned, workdir: Path, rebuild, file_inputs=None, steps=STEPS):
    """Run the unchanged production sequence twice under the same pinned clock:

    - committed: a copy of the repository files the engines read;
    - catalog: only the code (src, scripts) plus every external input written by `rebuild(catalog, path)`.

    The catalog tree holds no other data, so an input the catalog cannot supply fails the run. Every file either run
    writes is compared byte for byte.
    """
    committed = make_tree(workdir / "committed")
    discovery = run_pipeline(committed, pinned, steps)
    externals = external_inputs(discovery)
    if file_inputs is not None:
        file_inputs(externals)  # the migration step: every external input becomes catalog records
    committed_after = tree_hashes(committed)

    fresh = make_tree(workdir / "committed-inputs")  # pristine copy for input comparison
    catalog_tree = workdir / "catalog"
    for rel in CODE:
        shutil.copytree(ROOT / rel, catalog_tree / rel, ignore=shutil.ignore_patterns("__pycache__"))
    inputs = []
    for rel in externals:
        raw = rebuild(catalog, rel)
        target = catalog_tree / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        original = (fresh / rel).read_bytes()
        inputs.append({"path": rel, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "byte_identical": raw == original})
    for _, _, _, outputs in steps:  # output folders exist in every checkout; the engines do not create them
        for rel in outputs:
            (catalog_tree / rel).parent.mkdir(parents=True, exist_ok=True)
    before = tree_hashes(catalog_tree)
    runs = run_pipeline(catalog_tree, pinned, steps)
    after = tree_hashes(catalog_tree)
    committed_before = tree_hashes(fresh)

    written_committed = _changed(committed_before, committed_after)
    written_catalog = _changed(before, after)
    outputs = []
    for rel in sorted(set(written_committed) | set(written_catalog)):
        a, b = committed_after.get(rel), after.get(rel)
        outputs.append({"path": rel, "committed_sha256": a, "catalog_sha256": b, "byte_identical": a is not None and a == b})
    step_results = []
    for x, y in zip(discovery, runs):
        produced = [o for o in outputs if o["path"] in x["outputs"]]
        step_results.append({"step": x["step"], "command": x["command"], "returncode": [x["returncode"], y["returncode"]],
                      "inputs_read": len(x["inputs"]), "outputs": produced, "reads_outside_tree": y["reads_outside_tree"],
                      "parity": x["returncode"] == 0 and y["returncode"] == 0 and bool(produced) and not y["reads_outside_tree"] and all(o["byte_identical"] for o in produced),
                      "stderr_tail": y["stderr_tail"] or x["stderr_tail"]})
    shutil.rmtree(fresh, ignore_errors=True)
    return {"pinned_clock": pinned, "external_inputs": len(inputs), "inputs_byte_identical": sum(i["byte_identical"] for i in inputs),
            "inputs": inputs, "steps": step_results, "files_written": len(outputs),
            "files_byte_identical": sum(o["byte_identical"] for o in outputs), "outputs": outputs,
            "all_parity": all(s["parity"] for s in step_results) and all(o["byte_identical"] for o in outputs) and all(i["byte_identical"] for i in inputs)}
