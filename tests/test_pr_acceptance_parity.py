"""The PR browser acceptance job must stage the files production generates at deploy time.

A PR once passed its browser journeys while the production mobile smoke failed, because the PR build lacked the
V10 evidence files that add panels to the deployed pages. These files must be staged by the PR frontend job
before its mobile smoke runs.
"""
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / '.github' / 'workflows'
GENERATED = ('v10-model-accountability.json', 'v10-team-outlook.json', 'v10-national.json', 'v10-playoff-paths.json', 'historical-backtest.json')


def test_pr_frontend_job_stages_the_generated_files_production_publishes():
    production = (WORKFLOWS / 'dashboard.yml').read_text()
    workflow = (WORKFLOWS / 'v5-acceptance.yml').read_text()
    assert 'pull_request:' in workflow
    before_smoke = workflow.split('\n  frontend:', 1)[1].split('node web/tests/mobile-smoke.mjs', 1)[0]
    for name in GENERATED:
        assert name in production, name
        assert name in before_smoke, f'PR browser acceptance does not stage {name} before mobile smoke'


def test_data_refresh_commits_the_scenario_packet_paired_with_its_report():
    refresh = (WORKFLOWS / 'refresh-data.yml').read_text()
    build = refresh.index('python -m scripts.build_v6_product')
    assert build < refresh.index('Validate exactly the data about to be published')
    commit = refresh[refresh.index('Commit changed snapshot'):]
    assert 'git add web/public/v6-scenario-input.json' in commit.split('publish_refresh_snapshot.sh', 1)[0]
