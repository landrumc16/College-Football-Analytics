"""Independently validated publication without CFBD (owner direction, Nov 30, 2026): the 72-hour CFBD snapshot rule
governs the model report only, and a stale report is published unchanged and explicitly marked, never as current."""
from pathlib import Path

DASHBOARD = (Path(__file__).resolve().parents[1] / '.github/workflows/dashboard.yml').read_text()


def test_stale_cfbd_snapshot_never_blocks_validated_publications_and_is_marked():
    rebuild = DASHBOARD[DASHBOARD.index('- name: Rebuild and verify V3.1 report'):DASHBOARD.index('- name: Include and validate published season report')]
    stale, fresh = rebuild.split('elif [ -f "data/cfbd-${SEASON}-games.json" ]; then', 1)
    assert "age.total_seconds() <= 72 * 3600" in stale and "cfbd_snapshot_stale'] = True" in stale
    assert 'cfp_selections.apply' in stale and 'python -m cfb_analytics.report' not in stale    # never rebuilt from stale data
    assert 'python -m cfb_analytics.report --season "$SEASON"' in fresh and 'build_prediction_accuracy' in fresh  # strict checks kept


def test_freshness_gates_accept_an_older_report_only_when_explicitly_marked_and_never_future_dated():
    gates = [part for part in DASHBOARD.split('assert -timedelta(hours=1) <= age')[1:]]
    assert len(gates) == 2
    for gate in gates:
        assert gate.lstrip().startswith('and (age <= timedelta(hours=72) or stale_ok)')
    assert DASHBOARD.count('stale_ok = report.get("data_freshness", {}).get("cfbd_snapshot_stale") is True') == 2


def test_the_site_labels_old_scores_and_records_as_delayed():
    freshness = (Path(__file__).resolve().parents[1] / 'web/src/dataFreshness.ts').read_text()
    assert "(update delayed)" in freshness and "STALE_HOURS" in freshness
