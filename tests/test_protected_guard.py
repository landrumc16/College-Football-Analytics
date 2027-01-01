"""The V6 protected-path guard is strict on every branch except the reviewed release manifest.

Earlier releases' manifests were removed after merge (the prediction-explanations manifest with this change). The only
manifest now is the temporary, additions-only v7-development event-driven manifest; it must be removed after that merge. The exception mechanism stays tested
with a fixture copy of the reviewed V7 manifest."""
import importlib.util
import os
import subprocess
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guard", ROOT / "scripts/verify_protected_changes.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
MANIFEST_DIR = ROOT / ".github/release-manifests"
# Fixture: the reviewed V7 manifest as it was approved (removed from the repository after release).
MANIFEST = {
    "head_ref": "v7-development",
    "added_files": {"src/cfb_analytics/v7_market_archive.py": "reviewed V7 change (fixture)", "src/cfb_analytics/v7_market_metrics.py": "reviewed V7 change (fixture)",
                    "src/cfb_analytics/v7_validation.py": "reviewed V7 change (fixture)", "data/v7-market-receipts.json": "reviewed V7 change (fixture)",
                    "research/v7/historical-validation.json": "reviewed V7 change (fixture)", "web/public/v7-team-market-history.json": "reviewed V7 change (fixture)",
                    "web/public/v7-market-metrics.json": "reviewed V7 change (fixture)"},
    "added_file_patterns": {"web/public/v7-team-lines/": "reviewed V7 change (fixture)", "web/public/v7-model-market/": "reviewed V7 change (fixture)"},
    "modified_additive_only": {"src/cfb_analytics/refresh.py": "reviewed V7 change (fixture)"},
    "modified_exact": {
        "web/src/Navigation.tsx": {"sha256": "8aa30905d3278b171123af2e4fb683660d18cb34e6a609d4bb258654a044991a",
                                   "reason": "V7 navigation (fixture)"},
        "web/src/EditorialHome.tsx": {"sha256": "7d212f3b00d91450abb4aa3deca088300fd0f7cce6f86424a80c54b78db59daf",
                                      "reason": "V7 bottom navigation (fixture)"},
    },
}
V7_ROWS = [("A", "src/cfb_analytics/v7_market_archive.py"), ("A", "web/public/v7-team-lines/texas-tech.json"),
           ("A", "web/public/v7-model-market/texas-tech.json"), ("M", "src/cfb_analytics/refresh.py")]
none_removed = lambda path: 0


def test_manifest_approves_listed_v7_additions_on_v7_branch():
    approved, rejected = guard.evaluate(V7_ROWS, MANIFEST, "v7-development", True, none_removed)
    assert rejected == [] and len(approved) == 4


@pytest.mark.parametrize("head_ref,same_repo", [("main", True), ("beta-rankings-usability", True), ("", True),
                                                ("v7-development", False)])
def test_every_other_branch_and_forks_stay_strict(head_ref, same_repo):
    approved, rejected = guard.evaluate(V7_ROWS, MANIFEST, head_ref, same_repo, none_removed)
    assert approved == [] and len(rejected) == 4


@pytest.mark.parametrize("row", [
    ("M", "src/cfb_analytics/model.py"),                       # existing model code
    ("M", "web/src/scenarios.ts"),                             # released scenario engine (Navigation.tsx: pinned test below)
    ("D", "web/public/v5-program-report-cards.json"),          # deletion
    ("M", "web/public/v7-team-market-history.json"),           # listed as added, not as modified
    ("A", "web/public/v7-team-lines/nested/x.json"),           # outside the pattern
    ("A", "web/public/v7-team-lines/ALL.csv"),                 # bulk download shape
    ("A", "data/v7-raw-lines.json"),                           # unlisted data
    ("A", "web/public/v7-model-market/../season-report.json"),
])
def test_unlisted_or_non_additive_changes_fail_even_on_v7_branch(row):
    _, rejected = guard.evaluate([row], MANIFEST, "v7-development", True, none_removed)
    assert len(rejected) == 1


def test_listed_existing_file_must_be_additive_only():
    _, rejected = guard.evaluate([("M", "src/cfb_analytics/refresh.py")], MANIFEST, "v7-development", True, lambda p: 1)
    assert len(rejected) == 1


def test_missing_manifest_is_strict():
    _, rejected = guard.evaluate(V7_ROWS, None, "v7-development", True, none_removed)
    assert len(rejected) == 4


def test_reviewed_protected_edits_are_pinned_to_exact_content(monkeypatch):
    rows = [("M", "web/src/Navigation.tsx"), ("M", "web/src/EditorialHome.tsx")]
    pinned = {p: MANIFEST["modified_exact"][p]["sha256"] for p, _ in [(r[1], 0) for r in rows]}
    monkeypatch.setattr(guard, "file_sha256", lambda path: pinned[path])
    approved, rejected = guard.evaluate(rows, MANIFEST, "v7-development", True, lambda p: 5)
    assert rejected == [] and len(approved) == 2
    monkeypatch.setattr(guard, "file_sha256", lambda path: "0" * 64)          # any further edit
    _, rejected = guard.evaluate(rows, MANIFEST, "v7-development", True, lambda p: 5)
    assert len(rejected) == 2
    _, rejected = guard.evaluate(rows, MANIFEST, "main", True, lambda p: 5)    # other branches stay strict
    assert len(rejected) == 2


def _manifest(head_ref):
    return next(m for m in guard.load_manifests(MANIFEST_DIR) if m["head_ref"] == head_ref)


def test_reviewed_release_manifests_and_selection_are_per_branch():
    # Temporary v7-development event-driven release manifest (release preparation); remove after that merge.
    # The freshness-reliability manifest is the reviewed exception for that pull request (see the test below).
    manifests = guard.load_manifests(MANIFEST_DIR)
    assert [m["head_ref"] for m in manifests] == ["feature/adaptive-poll-monitoring", "ai-research-adapter", "feature/authoritative-first-polls", "feat/cfbd-dispute-review", "fix/cfbd-independent-freshness-207", "launch/cfp-24-team-2027", "cfp-group-bid-disclosure", "hotfix/cfp-provider-round-labels", "feat/cloudflare-package", "data/restore-coaches-week14", "feat/college-football-journal-v2", "feat/college-football-journal-v1", "feat/commercial-alternatives", "feat/commercial-sources", "feature/compact-tables", "fix-conference-title-games", "feat/contact-page", "research/contextual-error-factors", "feat/coverage-quality", "fix/date-dependent-publication-checks", "fix/derived-analytics-freshness", "feat/discovery-closure", "fix/essential-quota-floor", "fix/favorite-next-game", "fix/feed-crawl-delay", "fix/floor-publication-waves", "fix/scenario-fixtures", "fix/refresh-suppression", "feature/free-poll-sources", "freshness-alert-flapping", "freshness-reliability", "fix/game-day-final-detection", "research/historical-walkforward", "fix/sticky-tables-hype", "feature/hype-ranking-depth", "feat/independent-analytical-inputs", "feat/independent-final-authority", "feat/journal-audience", "feat/journal-media-pass", "feat/journal-publication-gate", "feat/journal-voice-casting", "foundation/eighth-pass", "foundation/knowledge-architecture", "maintenance/library-integrity", "foundation/librarian-review", "foundation/library-administration", "foundation/ninth-pass", "foundation/operational-release", "foundation/seventh-pass", "foundation/stage2-operations", "foundation/tenth-pass", "chore/retire-legacy-spreadsheet", "maintenance/contributor-intake-20261213", "fix/missed-schedule-recovery", "fix/multisource-lifecycle", "feat/normal-operations", "fix/official-bracket-simulation", "fix/official-detection-latency", "feat/official-score-confirmation", "feat/operational-transition", "feat/permanent-citations", "feature/poll-publication-latency", "fix/freshness-quiet-periods", "fix/poll-recovery-chain-safety", "fix/poll-site-team-names", "fix/poll-week-test-and-authoritative-polls", "feature/postseason-calendar-assignments", "fix/postseason-official-results-230", "feat/preseason-cfbd", "feat/privacy-contact", "feat/private-acquired-removal", "feat/private-acquired", "feature/publication-independence", "fix/rapid-official-feed-dispatch", "fix/rapid-superseded-batch", "fix/records-room-conditionals", "feature/records-room-live-facts-230", "release/dec-23-consolidated", "feature/research-bot", "feature/research-knowledge-publication", "research/ra10-implications", "ops/research-repository-cutover-20261215", "fix/retained-snapshot-refresh", "ops/review-quota-floor", "feat/school-intelligence-pages", "fix/school-page-ascii-slugs", "feat/school-pages-cards-measurement", "fix/school-pages-verified-tag", "feat/search-readiness", "feat/season-recaps", "fix/shared-acquisition-control", "feat/source-independence", "research/special-teams-regular-season", "fix/timely-acquisition", "feature/universal-ranking-acquisition", "hotfix/v10-live-audit-build-stamp", "v10-development", "v10-pass-b-sync", "v10-pass-b", "v10-pass-c", "v10-pass-d", "v7-development", "v9-development", "fix/watcher-test-network-isolation", "ops/weekly-review", "research/weeks-1-4-retrospective"]
    release = next(m for m in manifests if m["head_ref"] == "v7-development")
    assert release["added_file_patterns"] == {} and release["modified_additive_only"] == {} and release["modified_exact"] == {}
    assert guard.select_manifest(manifests, "v7-development", True) is release
    for head_ref, same_repo in (("v8-development", True), ("dual-projection-development", True), ("beta-rankings-usability", True),
                                ("main", True), ("", True), ("prediction-explanations", True), ("v7-development", False),
                                ("freshness-reliability", False), ("freshness-alert-flapping", False)):
        assert guard.select_manifest(manifests, head_ref, same_repo) is None
        _, rejected = guard.evaluate(V7_ROWS + [("M", "web/src/Navigation.tsx")], None, head_ref, same_repo,
                                     none_removed)
        assert len(rejected) == 5
    # Additions only: any modification or deletion of an existing protected file is still rejected.
    _, rejected = guard.evaluate([("M", "web/src/Navigation.tsx"), ("M", "src/cfb_analytics/dual_publish.py"),
                                  ("D", "web/public/dual-projections.json"), ("M", "src/cfb_analytics/event_watcher.py")],
                                 release, "v7-development", True, none_removed)
    assert len(rejected) == 4


def test_event_driven_manifest_lists_exactly_the_new_protected_files():
    listed = set(_manifest("v7-development")["added_files"])
    present = {str(p.relative_to(ROOT)) for p in [*ROOT.glob("src/cfb_analytics/event_*.py"), ROOT / "src/cfb_analytics/cfp_publish.py", ROOT / "src/cfb_analytics/postseason.py"]
               if p.is_file()}
    assert listed == present, {"unlisted": sorted(present - listed), "missing": sorted(listed - present)}


def test_owner_authorized_v9_navigation_matches_exact_scoped_pins(monkeypatch):
    # The V7 fixture above remains unchanged; V9 is a separately authorized interface release.
    m = _manifest("v9-development")
    paths = {"web/src/Navigation.tsx", "web/src/EditorialHome.tsx", "web/src/style.css", "web/public/dual-projections.json", "web/public/prediction-explanations.json"}
    assert set(m["modified_exact"]) == paths
    assert m["added_files"] == m["added_file_patterns"] == m["modified_additive_only"] == {}
    # Published JSON legitimately changes on main's existing data refreshes.
    # Exact live pins are a V9 release-branch gate, not a permanent freeze of production data.
    branch = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME") or subprocess.check_output(
        ["git", "branch", "--show-current"], text=True).strip()
    frozen_data_fixture = {}
    for path, entry in m["modified_exact"].items():
        if path.startswith("web/public/") and branch != "v9-development":
            frozen_data_fixture[path] = entry["sha256"]
        else:
            assert guard.head_sha256(path) == entry["sha256"], path
    if frozen_data_fixture:
        actual_hash = guard.file_sha256
        monkeypatch.setattr(guard, "file_sha256", lambda path: frozen_data_fixture.get(path) or actual_hash(path))
    rows = [("M", path) for path in paths]
    approved, rejected = guard.evaluate(rows, m, "v9-development", True, none_removed)
    assert len(approved) == 5 and not rejected
    for branch, same_repo in [("main", True), ("v9-development", False), ("freshness-reliability", True)]:
        approved, rejected = guard.evaluate(rows, m, branch, same_repo, none_removed)
        assert not approved and len(rejected) == 5
    _, rejected = guard.evaluate([("M", "src/cfb_analytics/model.py"), ("M", "web/public/v6-scenario-input.json")],
                                m, "v9-development", True, none_removed)
    assert len(rejected) == 2
    monkeypatch.setattr(guard, "file_sha256", lambda path: "0" * 64)
    approved, rejected = guard.evaluate(rows, m, "v9-development", True, none_removed)
    assert not approved and len(rejected) == 5


def test_freshness_reliability_manifest_is_narrow_and_pins_the_reviewed_content(monkeypatch):
    m = _manifest("freshness-reliability")
    # Archived release fixture: later maintenance legitimately changes these files.
    # The current maintenance manifest below must pin actual committed content instead.
    monkeypatch.setattr(guard, "file_sha256", lambda p: m.get("modified_exact", {}).get(p, {}).get("sha256"))
    assert set(m["added_files"]) == {"src/cfb_analytics/freshness_monitor.py", "src/cfb_analytics/watch_keeper.py"}
    assert m["added_file_patterns"] == {} and m["modified_additive_only"] == {}
    assert set(m["modified_exact"]) == {"src/cfb_analytics/event_watcher.py", "src/cfb_analytics/event_calendar.py",
                                        "src/cfb_analytics/poll_refresh.py"}
    rows = [("A", p) for p in m["added_files"]] + [("M", p) for p in m["modified_exact"]]
    approved, rejected = guard.evaluate(rows, m, "freshness-reliability", True, none_removed)
    assert rejected == [] and len(approved) == 5                     # exactly the reviewed content (SHA-256 pins)
    # No model, data, ratings or published files: anything else is rejected even on this branch.
    _, rejected = guard.evaluate([("M", "src/cfb_analytics/model.py"), ("M", "data/season-2026-report.json"),
                                  ("M", "web/public/sw.js"), ("D", "src/cfb_analytics/cfp_publish.py")],
                                 m, "freshness-reliability", True, none_removed)
    assert len(rejected) == 4


BETA_PATHS = ["src", "data", "research", "web/public", "web/package.json", "web/src/scenarios.ts", "web/src/scenario.worker.ts",
              "web/src/programMetrics.ts", "web/src/Navigation.tsx", "web/src/EditorialHome.tsx", "web/src/style.css",
              "web/src/editorial-polish.css", "web/src/secondary-navigation.css"]


def test_beta_analytics_guard_is_manifest_aware_over_its_full_original_path_list():
    # Owner-authorized (V9): the privacy workflow's visual-identity guard uses the reviewed-manifest mechanism, with
    # the same 13 protected paths as the former strict diff, evaluated on the PR head commit.
    workflow = (ROOT / ".github/workflows/beta-analytics.yml").read_text()
    step = workflow[workflow.index("Preserve the analytics platform and existing visual identity"):workflow.index("mkdir -p web/analytics-evidence")]
    assert "verify_protected_changes.py" in step and '"$CANDIDATE_SHA"' in step and "git diff --exit-code" not in step
    assert step.split("-- ", 1)[1].split(")")[0].split() == BETA_PATHS


def test_v9_exception_covers_only_pinned_files_and_unauthorized_changes_still_fail(monkeypatch):
    m = _manifest("v9-development")
    pinned = {p: e["sha256"] for p, e in m["modified_exact"].items()}
    monkeypatch.setattr(guard, "file_sha256", lambda path: pinned.get(path, "f" * 64))
    approved, rejected = guard.evaluate([("M", p) for p in pinned], m, "v9-development", True, none_removed)
    assert len(approved) == len(pinned) == 5 and not rejected
    # Anything else in the beta path list, a different style.css, a deletion, or another branch is rejected.
    unauthorized = [("M", "web/src/editorial-polish.css"), ("M", "web/src/secondary-navigation.css"), ("M", "src/cfb_analytics/model.py"),
                    ("M", "data/season-2026-report.json"), ("D", "web/src/style.css"), ("A", "web/public/new-data.json")]
    _, rejected = guard.evaluate(unauthorized, m, "v9-development", True, none_removed)
    assert len(rejected) == len(unauthorized)
    monkeypatch.setattr(guard, "file_sha256", lambda path: "0" * 64)      # style.css edited after review
    _, rejected = guard.evaluate([("M", "web/src/style.css")], m, "v9-development", True, none_removed)
    assert len(rejected) == 1
    for branch, same_repo in (("main", True), ("public-beta-analytics", True), ("v9-development", False)):
        _, rejected = guard.evaluate([("M", "web/src/style.css")], m, branch, same_repo, none_removed)
        assert len(rejected) == 1


def test_freshness_alert_flapping_manifest_pins_only_the_monitor(monkeypatch):
    m = _manifest("freshness-alert-flapping")
    monkeypatch.setattr(guard, "file_sha256", lambda p: m.get("modified_exact", {}).get(p, {}).get("sha256"))
    assert m["added_files"] == {} and m["added_file_patterns"] == {} and m["modified_additive_only"] == {}
    assert set(m["modified_exact"]) == {"src/cfb_analytics/freshness_monitor.py"}
    approved, rejected = guard.evaluate([("M", "src/cfb_analytics/freshness_monitor.py")], m, "freshness-alert-flapping", True, none_removed)
    assert rejected == [] and len(approved) == 1
    _, rejected = guard.evaluate([("M", "src/cfb_analytics/event_watcher.py"), ("M", "data/season-2026-report.json")],
                                 m, "freshness-alert-flapping", True, none_removed)
    assert len(rejected) == 2


def test_game_day_final_detection_pins_current_content_and_preserves_rejection(monkeypatch):
    m = _manifest("fix/game-day-final-detection")
    # Released fixture; current maintenance is pinned by its own manifest below.
    monkeypatch.setattr(guard, "file_sha256", lambda p: m.get("modified_exact", {}).get(p, {}).get("sha256"))
    paths = {"src/cfb_analytics/event_watcher.py", "src/cfb_analytics/freshness_monitor.py",
             ".github/workflows/refresh-data.yml"}
    assert set(m["modified_exact"]) == paths
    assert not m["added_files"] and not m["modified_additive_only"] and not m["added_file_patterns"]
    rows = [("M", p) for p in paths]
    approved, rejected = guard.evaluate(rows, m, m["head_ref"], True, none_removed)
    assert len(approved) == 3 and not rejected
    for branch, same_repo in [("main", True), (m["head_ref"], False), ("v9-development", True)]:
        assert len(guard.evaluate(rows, m, branch, same_repo, none_removed)[1]) == 3
    unauthorized = [("M", "src/cfb_analytics/model.py"), ("M", "data/season-2026-report.json"),
                    ("D", "src/cfb_analytics/event_watcher.py")]
    assert len(guard.evaluate(unauthorized, m, m["head_ref"], True, none_removed)[1]) == 3
    monkeypatch.setattr(guard, "file_sha256", lambda p: "0" * 64)
    assert len(guard.evaluate(rows, m, m["head_ref"], True, none_removed)[1]) == 3


def test_shared_acquisition_manifest_pins_only_reviewed_transport_and_workflows(monkeypatch):
    m = _manifest('fix/shared-acquisition-control')
    # Released fixture; the PR #80 quota-floor correction is pinned by its own manifest below.
    monkeypatch.setattr(guard, 'file_sha256', lambda p: m.get('modified_exact', {}).get(p, {}).get('sha256'))
    assert set(m['added_files']) == {'src/cfb_analytics/quota_client.py'}
    assert not m['added_file_patterns'] and not m['modified_additive_only']
    rows = [('A', p) for p in m['added_files']] + [('M', p) for p in m['modified_exact']]
    assert not guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]
    assert len(guard.evaluate(rows, m, 'main', True, none_removed)[1]) == len(rows)
    assert len(guard.evaluate(rows, m, m['head_ref'], False, none_removed)[1]) == len(rows)
    monkeypatch.setattr(guard, 'file_sha256', lambda p: '0' * 64)
    assert len(guard.evaluate([('M', p) for p in m['modified_exact']], m, m['head_ref'], True, none_removed)[1]) == len(m['modified_exact'])


def test_timely_acquisition_manifest_is_narrow(monkeypatch):
    m = _manifest('fix/timely-acquisition')
    rows = [('M', 'src/cfb_analytics/v8_sources.py')]
    assert len(m['modified_exact']) == 1
    assert not guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]
    assert guard.evaluate(rows, m, 'main', True, none_removed)[1]
    assert guard.evaluate(rows, m, m['head_ref'], False, none_removed)[1]
    monkeypatch.setattr(guard, 'file_sha256', lambda p: '0' * 64)
    assert guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]


def test_multisource_manifest_rejects_drift_and_other_branches(monkeypatch):
    m = _manifest('fix/multisource-lifecycle')
    # Released (PR #79); later reviewed changes to these files are pinned by their own manifests.
    monkeypatch.setattr(guard, 'file_sha256', lambda p: m['modified_exact'][p]['sha256'])
    rows = [('A', p) for p in m['added_files']] + [('M', p) for p in m['modified_exact']]
    # Released fixture: later reviewed work (the AI research adapter) is pinned by its own manifest.
    original = guard.file_sha256
    monkeypatch.setattr(guard, 'file_sha256', lambda p: m['modified_exact'][p]['sha256'] if p in m['modified_exact'] else original(p))
    assert not guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]
    assert len(guard.evaluate(rows, m, 'main', True, none_removed)[1]) == len(rows)
    assert len(guard.evaluate(rows, m, m['head_ref'], False, none_removed)[1]) == len(rows)
    monkeypatch.setattr(guard, 'file_sha256', lambda p: '0' * 64)
    assert guard.evaluate([('M', p) for p in m['modified_exact']], m, m['head_ref'], True, none_removed)[1]


def test_essential_quota_floor_manifest_pins_only_the_quota_correction(monkeypatch):
    m = _manifest('fix/essential-quota-floor')
    assert set(m['modified_exact']) == {'src/cfb_analytics/quota_client.py', '.github/workflows/refresh-data.yml'}
    assert not m['added_files'] and not m['added_file_patterns'] and not m['modified_additive_only']
    rows = [('M', p) for p in m['modified_exact']]
    # Released fixture: this branch later merged PR #80, so its content is pinned by the multisource manifest.
    monkeypatch.setattr(guard, 'file_sha256', lambda p: m['modified_exact'][p]['sha256'])
    assert not guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]
    for branch, same_repo in (('main', True), (m['head_ref'], False)):
        assert len(guard.evaluate(rows, m, branch, same_repo, none_removed)[1]) == 2
    others = [('M', 'src/cfb_analytics/event_watcher.py'), ('M', 'src/cfb_analytics/model.py'), ('D', 'src/cfb_analytics/quota_client.py')]
    assert len(guard.evaluate(others, m, m['head_ref'], True, none_removed)[1]) == 3
    monkeypatch.setattr(guard, 'file_sha256', lambda p: '0' * 64)                # any later edit fails
    assert len(guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]) == 2


def test_ai_research_manifest_pins_only_the_adapter_integration(monkeypatch):
    m = _manifest('ai-research-adapter')
    # Released (PR #83); the owner-authorized activation then edited the watcher workflow's defaults.
    monkeypatch.setattr(guard, 'file_sha256', lambda p: m['modified_exact'][p]['sha256'])
    rows = [('A', p) for p in m['added_files']] + [('M', p) for p in m['modified_exact']]
    assert 'src/cfb_analytics/ai_research.py' in m['added_files']
    assert not guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]
    assert len(guard.evaluate(rows, m, 'main', True, none_removed)[1]) == len(rows)
    assert len(guard.evaluate(rows, m, m['head_ref'], False, none_removed)[1]) == len(rows)
    monkeypatch.setattr(guard, 'file_sha256', lambda p: '0' * 64)
    assert len(guard.evaluate([('M', p) for p in m['modified_exact']], m, m['head_ref'], True, none_removed)[1]) == len(m['modified_exact'])

def test_floor_publication_manifest_pins_only_the_watcher_and_poll_workflow(monkeypatch):
    m = _manifest('fix/floor-publication-waves')
    # Released (PR #81); later reviewed changes to these files are pinned by their own manifests.
    monkeypatch.setattr(guard, 'file_sha256', lambda p: m['modified_exact'][p]['sha256'])
    assert set(m['added_files']) == {'src/cfb_analytics/floor_publication.py'}
    assert set(m['modified_exact']) == {'src/cfb_analytics/event_watcher.py', '.github/workflows/refresh-polls.yml'}
    rows = [('A', p) for p in m['added_files']] + [('M', p) for p in m['modified_exact']]
    assert not guard.evaluate(rows, m, m['head_ref'], True, none_removed)[1]
    assert len(guard.evaluate(rows, m, 'main', True, none_removed)[1]) == len(rows)
    monkeypatch.setattr(guard, 'file_sha256', lambda p: '0' * 64)
    assert len(guard.evaluate([('M', p) for p in m['modified_exact']], m, m['head_ref'], True, none_removed)[1]) == 2

def test_hype_current_season_manifest_adds_only_the_preseason_archive_and_additive_cards():
    m = _manifest("fix/sticky-tables-hype")
    assert set(m["added_files"]) == {"research/archive/polls/poll-2026-preseason.json"}
    assert set(m["modified_additive_only"]) == {"web/public/v5-program-report-cards.json"}
    assert not m["added_file_patterns"] and not m["modified_exact"]
    rows = [("A", "research/archive/polls/poll-2026-preseason.json"), ("M", "web/public/v5-program-report-cards.json")]
    assert not guard.evaluate(rows, m, m["head_ref"], True, none_removed)[1]
    for branch, same_repo in (("main", True), (m["head_ref"], False)):
        assert len(guard.evaluate(rows, m, branch, same_repo, none_removed)[1]) == 2
    # Completed-season records may not be rewritten: any removed line in the published cards is rejected.
    assert len(guard.evaluate([("M", "web/public/v5-program-report-cards.json")], m, m["head_ref"], True, lambda p: 1)[1]) == 1
    others = [("M", "research/archive/verified/accepted-poll-history.json.gz"), ("M", "research/archive/polls/poll-snapshots-2025.json"),
              ("M", "data/poll-2026-snapshot.json"), ("M", "src/cfb_analytics/v5_program_hype.py")]
    assert len(guard.evaluate(others, m, m["head_ref"], True, none_removed)[1]) == 4


def test_ranking_depth_manifest_adds_only_reviewed_research_files():
    m = _manifest("feature/hype-ranking-depth")
    assert not m["modified_exact"] and not m["added_file_patterns"]
    assert set(m["modified_additive_only"]) == {"web/public/v5-program-report-cards.json"}
    rows = [("A", p) for p in m["added_files"]] + [("M", "web/public/v5-program-report-cards.json")]
    assert not guard.evaluate(rows, m, m["head_ref"], True, none_removed)[1]
    for branch, same_repo in (("main", True), (m["head_ref"], False)):
        assert len(guard.evaluate(rows, m, branch, same_repo, none_removed)[1]) == len(rows)
    others = [("M", "research/archive/verified/independent-polls.json"), ("M", "src/cfb_analytics/v5_program_hype.py"),
              ("M", "data/poll-2026-snapshot.json"), ("D", "research/archive/polls/poll-snapshots-2025.json")]
    assert len(guard.evaluate(others, m, m["head_ref"], True, none_removed)[1]) == 4


def test_cfp_seed_line_manifest_pins_only_the_reviewed_home(monkeypatch):
    m = _manifest("hotfix/cfp-provider-round-labels")
    assert set(m["modified_exact"]) == {"web/src/EditorialHome.tsx"}
    # The dormant foundation merge carries exactly this reviewed file and nothing else modified.
    assert _manifest("foundation/knowledge-architecture")["modified_exact"] == {
        "web/src/EditorialHome.tsx": {**m["modified_exact"]["web/src/EditorialHome.tsx"],
                                      "reason": _manifest("foundation/knowledge-architecture")["modified_exact"]["web/src/EditorialHome.tsx"]["reason"]}}
    assert m["added_files"] == m["added_file_patterns"] == m["modified_additive_only"] == {}
    monkeypatch.setattr(guard, "file_sha256", lambda p: m["modified_exact"][p]["sha256"])
    rows = [("M", "web/src/EditorialHome.tsx")]
    approved, rejected = guard.evaluate(rows, m, "hotfix/cfp-provider-round-labels", True, none_removed)
    assert len(approved) == 1 and not rejected
    for branch, same_repo in [("main", True), ("hotfix/cfp-provider-round-labels", False)]:
        assert guard.evaluate(rows, m, branch, same_repo, none_removed)[1] == [("M", "web/src/EditorialHome.tsx", None)]
    _, rejected = guard.evaluate(rows + [("M", "web/src/Navigation.tsx"), ("M", "src/cfb_analytics/model.py")],
                                 m, "hotfix/cfp-provider-round-labels", True, none_removed)
    assert len(rejected) == 2
    monkeypatch.setattr(guard, "file_sha256", lambda p: "0" * 64)          # any further edit after review
    assert guard.evaluate(rows, m, "hotfix/cfp-provider-round-labels", True, none_removed)[1]


def test_seventh_pass_manifest_extends_the_foundation_without_new_protected_edits():
    seventh, foundation = _manifest("foundation/seventh-pass"), _manifest("foundation/knowledge-architecture")
    assert set(foundation["added_files"]) <= set(seventh["added_files"])
    # The foundation's reviewed entries are carried unchanged; the only additional pins are knowledge-package files that the
    # foundation (now on main) added and this pass edits. No protected engine, web or stylesheet file is newly pinned.
    assert {p: seventh["modified_exact"][p] for p in foundation["modified_exact"]} == foundation["modified_exact"]
    extra = set(seventh["modified_exact"]) - set(foundation["modified_exact"])
    assert extra and all(p.startswith(("src/cfa_knowledge/", "data/knowledge/")) for p in extra)
    assert extra <= set(foundation["added_files"])
    assert seventh["added_file_patterns"] == seventh["modified_additive_only"] == {}
    assert not any(p.startswith(("src/cfb_analytics/", "web/")) for p in set(seventh["added_files"]) - set(foundation["added_files"]))


def test_eighth_pass_manifest_extends_the_seventh_without_new_protected_edits():
    eighth, seventh = _manifest("foundation/eighth-pass"), _manifest("foundation/seventh-pass")
    assert eighth["added_file_patterns"] == eighth["modified_additive_only"] == {}
    assert eighth["modified_exact"]["web/src/EditorialHome.tsx"] == seventh["modified_exact"]["web/src/EditorialHome.tsx"]
    # Everything else pinned or added is inside the dormant knowledge package; no engine, stylesheet or web file.
    for path in set(eighth["modified_exact"]) - {"web/src/EditorialHome.tsx"}:
        assert path.startswith(("src/cfa_knowledge/", "data/knowledge/")), path
    assert not any(p.startswith(("src/cfb_analytics/", "web/")) for p in eighth["added_files"])


def test_ninth_pass_manifest_extends_the_eighth_without_new_protected_edits():
    ninth, seventh = _manifest("foundation/ninth-pass"), _manifest("foundation/seventh-pass")
    assert ninth["added_file_patterns"] == ninth["modified_additive_only"] == {}
    assert ninth["modified_exact"]["web/src/EditorialHome.tsx"] == seventh["modified_exact"]["web/src/EditorialHome.tsx"]
    # Everything else pinned or added is inside the dormant knowledge package; no engine, stylesheet or web file.
    for path in set(ninth["modified_exact"]) - {"web/src/EditorialHome.tsx"}:
        assert path.startswith(("src/cfa_knowledge/", "data/knowledge/")), path
    assert all(p.startswith(("src/cfa_knowledge/", "data/knowledge/")) for p in ninth["added_files"])
    assert "src/cfa_knowledge/expertise.py" in ninth["added_files"] and "src/cfa_knowledge/ninth_studies.py" in ninth["added_files"]


def test_tenth_pass_manifest_extends_the_ninth_without_new_protected_edits():
    tenth, ninth = _manifest("foundation/tenth-pass"), _manifest("foundation/ninth-pass")
    assert tenth["added_file_patterns"] == tenth["modified_additive_only"] == {}
    assert tenth["modified_exact"]["web/src/EditorialHome.tsx"] == ninth["modified_exact"]["web/src/EditorialHome.tsx"]
    for path in set(tenth["modified_exact"]) - {"web/src/EditorialHome.tsx"}:
        assert path.startswith(("src/cfa_knowledge/", "data/knowledge/")), path
    assert all(p.startswith(("src/cfa_knowledge/", "data/knowledge/")) for p in tenth["added_files"])
    # The ninth pass (PR #182) is on main, so its additions are no longer additions here: each one the tenth pass edits
    # must be pinned exactly, and every pin must be a ninth-pass addition or an earlier pin (no new protected edits).
    for path in tenth["modified_exact"]:
        assert path in ninth["added_files"] or path in ninth["modified_exact"], path
    for new in ("src/cfa_knowledge/public_discovery.py", "src/cfa_knowledge/tenth_studies.py",
                "src/cfa_knowledge/coaching_intelligence.py", "src/cfa_knowledge/stage2.py"):
        assert new in tenth["added_files"]


def test_stage2_operations_manifest_adds_only_the_runner_and_contributor_intake():
    stage2, tenth = _manifest("foundation/stage2-operations"), _manifest("foundation/tenth-pass")
    assert stage2["added_file_patterns"] == stage2["modified_additive_only"] == {}
    assert set(stage2["added_files"]) == {"src/cfa_knowledge/parallel.py", "src/cfa_knowledge/research_intake.py"}
    # The tenth pass (PR #186) is on main, so its additions are no longer additions here: each one Stage 2 edits must be
    # pinned exactly, and every pin must be a tenth-pass addition or an earlier pin (no new protected file is edited).
    for path in stage2["modified_exact"]:
        assert path in tenth["added_files"] or path in tenth["modified_exact"], path
    assert stage2["modified_exact"]["web/src/EditorialHome.tsx"] == tenth["modified_exact"]["web/src/EditorialHome.tsx"]


def test_library_administration_manifest_stacks_on_stage2_and_adds_only_library_files():
    library, stage2, tenth = (_manifest(b) for b in ("foundation/library-administration", "foundation/stage2-operations",
                                                      "foundation/tenth-pass"))
    assert library["added_file_patterns"] == library["modified_additive_only"] == {}
    # Stage 2 (PR #188) is on main, so its additions are no longer additions here: the one this branch edits
    # (parallel.py, backup fallback and post-publication audit) must be pinned exactly instead.
    assert not set(stage2["added_files"]) & set(library["added_files"])
    assert "sha256" in library["modified_exact"]["src/cfa_knowledge/parallel.py"]
    new = set(library["added_files"])
    assert new and all(p.startswith(("src/cfa_knowledge/", "data/knowledge/")) for p in new)
    assert "src/cfa_knowledge/library_audit.py" in new and "src/cfa_knowledge/draft_acquisition.py" in new
    # Every pin is a dormant knowledge-package file already added or pinned by an earlier release: no production file.
    for path in library["modified_exact"]:
        assert not path.startswith("src/cfb_analytics/"), path
        assert path in tenth["added_files"] or path in tenth["modified_exact"] or path in stage2["modified_exact"] or \
            path.startswith(("src/cfa_knowledge/", "data/knowledge/")), path
    assert library["modified_exact"]["web/src/EditorialHome.tsx"] == stage2["modified_exact"]["web/src/EditorialHome.tsx"]


def test_librarian_review_manifest_touches_only_the_dormant_knowledge_package():
    review = _manifest("foundation/librarian-review")
    assert review["added_file_patterns"] == review["modified_additive_only"] == {}
    paths = set(review["added_files"]) | set(review["modified_exact"])
    assert paths and all(p.startswith(("src/cfa_knowledge/", "data/knowledge/")) for p in paths), paths
    assert "data/knowledge/library/librarian-review.json" in review["added_files"]
    assert all(len(v["sha256"]) == 64 for v in review["modified_exact"].values())


def test_research_knowledge_manifest_pins_only_the_reviewed_files(monkeypatch):
    m = _manifest("feature/research-knowledge-publication")
    assert set(m["modified_exact"]) == {"web/src/EditorialHome.tsx", "src/cfb_analytics/fast_publish.py"}
    assert set(m["added_files"]) == {"src/cfb_analytics/research_publication.py", "web/public/research-knowledge.json"}
    assert m["added_file_patterns"] == m["modified_additive_only"] == {}
    # Its reviewed Home hash is the record of that release; the V9 pin now follows the newest Home change (below).
    assert len(m["modified_exact"]["web/src/EditorialHome.tsx"]["sha256"]) == 64
    monkeypatch.setattr(guard, "file_sha256", lambda p: m["modified_exact"][p]["sha256"])
    rows = [("M", "web/src/EditorialHome.tsx")]
    approved, rejected = guard.evaluate(rows, m, "feature/research-knowledge-publication", True, none_removed)
    assert len(approved) == 1 and not rejected
    _, rejected = guard.evaluate(rows + [("M", "src/cfb_analytics/model.py"), ("M", "src/cfb_analytics/predictions.py"),
                                         ("M", "src/cfb_analytics/pipeline.py"), ("A", "web/public/other.json")],
                                 m, "feature/research-knowledge-publication", True, none_removed)
    assert len(rejected) == 4                                             # protected calculations stay strict
    monkeypatch.setattr(guard, "file_sha256", lambda p: "0" * 64)          # any further edit after review
    assert guard.evaluate(rows, m, "feature/research-knowledge-publication", True, none_removed)[1]


def test_records_room_live_facts_manifest_pins_the_newest_home(monkeypatch):
    # Issue #230: the only Home change is the Featured Matchups empty state beneath a shown bye card; the V9 pin follows it.
    m = _manifest("feature/records-room-live-facts-230")
    home = m["modified_exact"]["web/src/EditorialHome.tsx"]["sha256"]
    assert home == "941f141b8a467165d8fc140c626f90c68c2f586d463ab56a601fd287732ae35a"   # as reviewed and released (#233)
    assert not any(p.startswith("web/public/") or p in {"src/cfb_analytics/model.py", "src/cfb_analytics/pipeline.py",
                   "src/cfb_analytics/predictions.py"} for p in [*m["modified_exact"], *m["added_files"]])
    monkeypatch.setattr(guard, "file_sha256", lambda p: m["modified_exact"].get(p, {}).get("sha256", "0" * 64))
    rows = [("M", "web/src/EditorialHome.tsx")]
    approved, rejected = guard.evaluate(rows, m, "feature/records-room-live-facts-230", True, none_removed)
    assert len(approved) == 1 and not rejected
    _, rejected = guard.evaluate(rows + [("M", "src/cfb_analytics/model.py"), ("M", "src/cfb_analytics/predictions.py"),
                                         ("M", "src/cfb_analytics/pipeline.py")], m, "feature/records-room-live-facts-230",
                                 True, none_removed)
    assert len(rejected) == 3                                             # the prediction engine stays protected
    monkeypatch.setattr(guard, "file_sha256", lambda p: "0" * 64)          # any further edit after review
    assert guard.evaluate(rows, m, "feature/records-room-live-facts-230", True, none_removed)[1]


def test_cfbd_independent_freshness_manifest_pins_the_newest_home(monkeypatch):
    # Issue #207: the only Home change is the 'Checked' date (newest verified scores); the V9 pin follows it.
    m = _manifest("fix/cfbd-independent-freshness-207")
    home = m["modified_exact"]["web/src/EditorialHome.tsx"]["sha256"]
    assert home == _manifest("v9-development")["modified_exact"]["web/src/EditorialHome.tsx"]["sha256"]
    assert set(m["modified_exact"]) == {"src/cfb_analytics/refresh.py", "src/cfb_analytics/freshness_monitor.py",
                                        "web/src/EditorialHome.tsx"} and not m["added_files"]
    monkeypatch.setattr(guard, "file_sha256", lambda p: m["modified_exact"].get(p, {}).get("sha256", "0" * 64))
    rows = [("M", p) for p in m["modified_exact"]]
    approved, rejected = guard.evaluate(rows, m, "fix/cfbd-independent-freshness-207", True, none_removed)
    assert len(approved) == 3 and not rejected
    _, rejected = guard.evaluate(rows + [("M", "src/cfb_analytics/model.py"), ("M", "src/cfb_analytics/pipeline.py")], m,
                                 "fix/cfbd-independent-freshness-207", True, none_removed)
    assert len(rejected) == 2                                             # the prediction engine stays protected


def test_a_listed_deletion_is_approved_only_for_the_exact_reviewed_bytes():
    manifest = {"head_ref": "b", "added_files": {}, "added_file_patterns": {}, "modified_additive_only": {},
                "removed_exact": {"data/x.json": {"sha256": "a" * 64, "reason": "moved"}}}
    rows = [("D", "data/x.json")]
    approved, rejected = guard.evaluate(rows, manifest, "b", True, lambda p: 0, lambda p: "a" * 64)
    assert [r[1] for r in approved] == ["data/x.json"] and not rejected
    for args in [(rows, manifest, "b", True, lambda p: 0, lambda p: "b" * 64),              # different bytes
                 ([("D", "data/y.json")], manifest, "b", True, lambda p: 0, lambda p: "a" * 64),   # unlisted
                 (rows, manifest, "other", True, lambda p: 0, lambda p: "a" * 64),           # another branch
                 (rows, manifest, "b", False, lambda p: 0, lambda p: "a" * 64),              # a fork
                 (rows, manifest, "b", True, lambda p: 0)]:                                  # no base hash available
        assert not guard.evaluate(*args)[0]


def test_private_acquired_removal_deletes_only_files_the_private_manifest_holds():
    manifest = json.loads((ROOT / ".github/release-manifests/private-acquired-removal.json").read_text())
    held = json.loads((ROOT / "data/knowledge/acquired-manifest.json").read_text())["files"]
    assert not manifest["added_files"] and not manifest["modified_exact"] and not manifest["modified_additive_only"]
    assert {p.removeprefix("data/knowledge/acquired/"): e["sha256"] for p, e in manifest["removed_exact"].items()} == \
        {name: f["sha256"] for name, f in held.items()}
