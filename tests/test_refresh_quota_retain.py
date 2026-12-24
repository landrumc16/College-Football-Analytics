"""Issue #207: a withheld CFBD quota keeps the retained snapshot only when the workflow allows it."""
import json
import sys

import pytest

from cfb_analytics import refresh
from cfb_analytics.quota_client import QuotaUnavailable


def _withheld(*args, **kwargs):
    raise QuotaUnavailable('publication acquisition withheld: remaining=0, protected=0, attempts=0/8')


def _run(monkeypatch, tmp_path, retain, exists=True, error=_withheld):
    out = tmp_path / 'cfbd-2026-games.json'
    if exists:
        out.write_text('{"games": [1]}\n')
    else:
        out.unlink(missing_ok=True)
    monkeypatch.setattr(refresh, 'refresh', error)
    monkeypatch.setattr(sys, 'argv', ['refresh', '--season', '2026', '--output', str(out)])
    if retain:
        monkeypatch.setenv('CFBD_RETAIN_ON_QUOTA', 'true')
    else:
        monkeypatch.delenv('CFBD_RETAIN_ON_QUOTA', raising=False)
    refresh.main()
    return out


def test_withheld_quota_keeps_the_retained_snapshot_when_allowed(monkeypatch, tmp_path, capsys):
    outputs = tmp_path / 'github-output'
    monkeypatch.setenv('GITHUB_OUTPUT', str(outputs))
    out = _run(monkeypatch, tmp_path, retain=True)
    assert outputs.read_text() == 'retained=true\n'          # the workflow keeps the published report
    assert out.read_text() == '{"games": [1]}\n'
    printed = capsys.readouterr().out
    assert '::warning::CFBD acquisition withheld' in printed and '"reason": "quota_withheld"' in printed


def test_withheld_quota_still_fails_without_the_setting_or_without_a_snapshot(monkeypatch, tmp_path):
    with pytest.raises(QuotaUnavailable):
        _run(monkeypatch, tmp_path, retain=False)
    with pytest.raises(QuotaUnavailable):
        _run(monkeypatch, tmp_path, retain=True, exists=False)


def test_any_other_refresh_failure_still_fails(monkeypatch, tmp_path):
    def broken(*args, **kwargs):
        raise ValueError('CFBD returned invalid games')
    with pytest.raises(ValueError):
        _run(monkeypatch, tmp_path, retain=True, error=broken)


def test_the_workflow_allows_retention_only_on_the_snapshot_step():
    text = open('.github/workflows/refresh-data.yml').read()
    assert text.count("CFBD_RETAIN_ON_QUOTA: 'true'") == 1
    step = text[text.index('- name: Refresh validated CFBD snapshot'):text.index('- name: Refresh 2026 recruiting research snapshot')]
    assert "CFBD_RETAIN_ON_QUOTA: 'true'" in step and 'continue-on-error' not in step


def test_a_retained_snapshot_keeps_the_published_report_and_later_steps_still_run():
    """Production, 2026-12-23: the retained Dec 15 snapshot reached the report builder, which refuses snapshots older
    than 72 hours, and the whole refresh failed. Only the rebuild is skipped; nothing after it is."""
    text = open('.github/workflows/refresh-data.yml').read()
    snap = text[text.index('- name: Refresh validated CFBD snapshot'):text.index('- name: Refresh 2026 recruiting research snapshot')]
    assert 'id: snapshot' in snap
    build = text[text.index('- name: Build season rankings and predictions'):text.index('- name: Reconcile rapid results')]
    assert "if: steps.snapshot.outputs.retained != 'true' || steps.official.outputs.ready == 'true'" in build
    assert '${OFFICIAL_SNAPSHOT:+--snapshot "$OFFICIAL_SNAPSHOT"}' in build
    official = text[text.index('- name: Complete a retained snapshot with verified official finals'):text.index('- name: Build season rankings and predictions')]
    assert "if: steps.snapshot.outputs.retained == 'true'" in official and '$RUNNER_TEMP/official-' in official
    assert text.count('steps.snapshot.outputs.retained') == 2
