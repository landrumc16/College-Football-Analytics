"""ChatGPT Work's 28 catalog contract tests, run unmodified against the foundation kernel.

The proof tests import `catalog` and `filing` as top-level modules. Two one-line shims point those names at
cfa_knowledge, then the original test files are loaded byte-for-byte from the preserved handoff.
"""
import importlib.util
import sys
import types
from pathlib import Path

import cfa_knowledge.catalog as catalog_module
import cfa_knowledge.filing as filing_module

PROOF = Path(__file__).resolve().parents[2] / "handoff/chatgpt-work/master-knowledge-architecture/knowledge-architecture/proof"


def _load(name):
    saved = {k: sys.modules.get(k) for k in ("catalog", "filing")}
    sys.modules["catalog"], sys.modules["filing"] = catalog_module, filing_module
    try:
        spec = importlib.util.spec_from_file_location("handoff_" + name, PROOF / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


CatalogContracts = _load("test_catalog").CatalogContracts
IndependentContracts = _load("test_independent").IndependentContracts
