"""Historical event preservation (cfa_knowledge.chronicle): every committed artifact state is filed in commit order, even when
Stage 2 cycles are missed, superseded, duplicated or interrupted. The repository here is a temporary Git repository whose
artifacts start as the real current data; each commit changes them the way a production refresh would."""
from __future__ import annotations

import copy
import json
import subprocess

import pytest

from cfa_knowledge import Catalog, chronicle
from cfa_knowledge.identity import cfa_id
from cfa_knowledge.importers import ROOT, populate

from .test_intake import DONE, T, artifact, one_game

GAMES, LEDGER = "data/cfbd-2026-games.json", "data/pregame-2026-history.json"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, message, files):
    for rel, doc in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(doc if isinstance(doc, str) else json.dumps(doc))
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    base = tmp_path_factory.mktemp("chronicle")
    cat = Catalog(base / "catalog.sqlite", base / "objects", durable=False)
    populate(cat, history=False)
    repo = base / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    games, ledger = artifact(GAMES), artifact(LEDGER)
    c0 = commit(repo, "state already in the catalog", {GAMES: games, LEDGER: ledger})
    first = copy.deepcopy(ledger)
    template = ledger[sorted(ledger)[0]]  # a filed forecast's game, re-forecast at a new recording time
    new_key = f"{template['game_id']}-test"
    first[new_key] = dict(template, forecast_recorded_at=T(5), home_margin=1.5)
    revised = copy.deepcopy(first)
    revised[new_key] = dict(first[new_key], home_margin=9.5)  # a later rewrite of an issued forecast
    c1 = commit(repo, "refresh: correction 1", {GAMES: one_game(games, DONE, T(4), home_score=49), LEDGER: first})
    c2 = commit(repo, "refresh: correction 2", {GAMES: one_game(games, DONE, T(6), home_score=52)})
    c3 = commit(repo, "docs only", {"README.md": "no artifact\n"})
    c4 = commit(repo, "refresh: correction 3", {GAMES: one_game(games, DONE, T(8), home_score=55), LEDGER: revised})
    return {"cat": cat, "repo": repo, "c": [c0, c1, c2, c3, c4], "forecast": cfa_id("forecast", f"official/{template['game_id']}/{T(5)}")}


def game_id():
    return cfa_id("game", f"cfbd-game/{DONE}")


def test_first_cycle_records_a_baseline_and_backfills_nothing(world):
    cat, repo, c = world["cat"], world["repo"], world["c"]
    before = cat.resolve(game_id())["version"]
    out = chronicle.reconcile(cat, repo, c[0])
    assert out["baseline"] is True and out["commits"] == [] and cat.resolve(game_id())["version"] == before
    assert cat.resolve(chronicle.receipt_id(c[0]))["payload"]["kind"] == "baseline"


def test_missed_cycles_interruption_recovery_duplicates_and_chronology(world):
    cat, repo, c = world["cat"], world["repo"], world["c"]
    start = cat.resolve(game_id())["version"]
    assert chronicle.pending(cat, repo, c[4])[1] == [c[1], c[2], c[4]]  # three cycles missed; the docs commit is skipped

    with pytest.raises(chronicle.ChronicleInterrupted):  # crash after filing the first missed commit
        chronicle.reconcile(cat, repo, c[4], interrupt_after=1)
    assert cat.resolve(game_id())["payload"]["home_score"] == 49
    assert chronicle.pending(cat, repo, c[4]) == (c[1], [c[2], c[4]])  # recovery resumes after the last filed commit

    out = chronicle.reconcile(cat, repo, c[4])
    assert [x["commit"] for x in out["commits"]] == [c[2], c[4]] and out["base"] == c[1]
    versions = chronicle.chronology(cat, game_id())[start:]
    assert [v["observed_at"] for v in versions] == [T(4), T(6), T(8)]  # each state once, at its own observation time
    assert cat.resolve(game_id())["payload"]["home_score"] == 55
    for sha in (c[1], c[2], c[4]):  # each artifact commit is marked reconciled with its Git time, never an invented one
        receipt = cat.resolve(chronicle.receipt_id(sha))
        assert receipt["available"] and receipt["payload"]["committed_at"] == git(repo, "show", "-s", "--format=%cI", sha)

    fingerprint = cat.fingerprint()
    assert chronicle.reconcile(cat, repo, c[4])["duplicate"] is True  # a repeated dispatch
    assert chronicle.reconcile(cat, repo, c[2])["duplicate"] is True  # a superseded dispatch for an older commit
    assert cat.fingerprint() == fingerprint
    docs_only = chronicle.reconcile(cat, repo, c[3])  # a stale dispatch for a commit that changed no artifact
    assert docs_only["commits"] == [] and cat.resolve(game_id())["payload"]["home_score"] == 55


def test_original_forecast_is_preserved_when_the_ledger_is_rewritten(world):
    cat = world["cat"]
    forecast = cat.resolve(world["forecast"])
    assert forecast["available"] and forecast["version"] == 1
    assert forecast["payload"]["home_margin"] == 1.5 and forecast["payload"]["issued_at"] == T(5)
    cases = [c for c in cat.current(["conflict_case"]) if c["payload"].get("forecast_id") == world["forecast"]]
    assert len(cases) == 1 and cases[0]["payload"]["status"] == "open"
    assert [c["home_margin"] for c in cases[0]["payload"]["claims"]] == [1.5, 9.5]


def test_stale_state_from_an_older_commit_cannot_reorder_history(world):
    cat, repo = world["cat"], world["repo"]
    games = artifact(GAMES)
    late = commit(repo, "late replay of an older observation", {GAMES: one_game(games, DONE, T(6), home_score=40)})
    out = chronicle.reconcile(cat, repo, late)
    assert out["commits"][0]["artifacts"]["cfbd_refresh"]["outcomes"] == {"stale_refused": 1}
    assert cat.resolve(game_id())["payload"]["home_score"] == 55


def test_gap_beyond_the_walk_limit_is_reported_not_backfilled(world, tmp_path):
    cat, repo, c = world["cat"], world["repo"], world["c"]
    other = Catalog(tmp_path / "c.sqlite", tmp_path / "o", durable=False)
    assert chronicle.pending(other, repo, c[4], limit=3) == (None, [])
    assert "earlier states remain in Git" in chronicle.reconcile(other, repo, c[4], limit=3)["note"]
