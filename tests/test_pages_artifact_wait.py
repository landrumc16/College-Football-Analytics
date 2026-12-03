"""Fast lane: deploy-pages must not look up github-pages-fast before the run's artifact listing shows it (Dec 2 run
46958069534 failed 0.24 s after upload with 'No artifacts named github-pages-fast')."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _job(text, name):
    start = text.index(f'\n  {name}:\n')
    end = re.search(r'\n  [A-Za-z_-]+:\n', text[start + 1:])
    return text[start:start + 1 + end.start()] if end else text[start:]


def test_fast_lane_waits_for_the_artifact_listing_before_deploying():
    text = (ROOT / '.github' / 'workflows' / 'dashboard.yml').read_text()
    fast = _job(text, 'fast')
    upload = fast.index('uses: actions/upload-pages-artifact@v3')
    wait = fast.index('name: Wait until the uploaded artifact is listed')
    deploy = fast.index('- id: deployment')
    assert upload < wait < deploy and fast.index('uses: actions/deploy-pages@v4') > deploy
    step = fast[wait:deploy]
    assert "if: steps.guard.outputs.deploy == 'true'" in step
    assert 'name=github-pages-fast' in step and 'seq 1 30' in step
    assert 'exit 1' not in step                              # a slow listing never blocks the deployment itself
    assert re.search(r'^  actions: read', text, re.M)
