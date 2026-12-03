"""Fast lane: deploy-pages must not look up github-pages-fast before the run's artifact listing shows it (Dec 2 run
46958069534 failed 0.24 s after upload with 'No artifacts named github-pages-fast')."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_fast_lane_waits_for_the_artifact_listing_before_deploying():
    flow = yaml.safe_load((ROOT / '.github' / 'workflows' / 'dashboard.yml').read_text())
    steps = flow['jobs']['fast']['steps']
    upload = next(i for i, s in enumerate(steps) if str(s.get('uses', '')).startswith('actions/upload-pages-artifact'))
    deploy = next(i for i, s in enumerate(steps) if s.get('id') == 'deployment')
    wait = steps[upload + 1]
    assert upload < deploy and wait['name'] == 'Wait until the uploaded artifact is listed' and upload + 2 == deploy
    assert wait['if'] == steps[deploy]['if'] == "steps.guard.outputs.deploy == 'true'"
    assert 'name=github-pages-fast' in wait['run'] and 'seq 1 30' in wait['run']
    assert 'exit 1' not in wait['run']                      # a slow listing never blocks the deployment itself
    assert flow['permissions']['actions'] == 'read'
