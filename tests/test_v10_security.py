"""V10-2.4 security and dependency policy (static checks; the CI 'security' job audits dependencies)."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / '.github' / 'workflows').glob('*.yml'))
ALLOWED_ACTIONS = {'actions/checkout', 'actions/setup-python', 'actions/setup-node', 'actions/upload-artifact',
                   'actions/download-artifact', 'actions/upload-pages-artifact', 'actions/deploy-pages',
                   'actions/configure-pages'}
SECRET_PATTERNS = re.compile(r'(sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}'
                             r'|-----BEGIN (RSA |EC )?PRIVATE KEY-----|xox[bp]-[A-Za-z0-9-]{20,})')


def test_every_workflow_declares_least_privilege_permissions():
    for wf in WORKFLOWS:
        assert re.search(r'^permissions:', wf.read_text(), re.M), f'{wf.name} has no top-level permissions'


# Workflows that write through a script or the git refs API rather than an inline git push (reviewed).
WRITES_THROUGH_SCRIPTS = {'refresh-data.yml': 'scripts/publish_refresh_snapshot.sh pushes the validated snapshot',
                          'shared-quota-acceptance.yml': 'quota_client compare-and-swap ledger ref',
                          'v5-acceptance.yml': 'legacy V5 refresh verification job',
                          'event-watcher.yml': 'the results research step writes rapid inbox batches through the contents API'}


def test_contents_write_only_where_a_workflow_commits_or_publishes():
    for wf in WORKFLOWS:
        text = wf.read_text()
        if re.search(r'contents:\s*write', text):
            assert ('git push' in text or 'git commit' in text or 'deploy-pages' in text
                    or wf.name in WRITES_THROUGH_SCRIPTS), wf.name


def test_only_first_party_actions_pinned_to_a_released_major_version():
    for wf in WORKFLOWS:
        for name, ref in re.findall(r'uses:\s*([\w.-]+/[\w.-]+)@([\w.-]+)', wf.read_text()):
            assert name in ALLOWED_ACTIONS, f'{wf.name}: unreviewed action {name}'
            assert re.fullmatch(r'v\d+', ref), f'{wf.name}: {name}@{ref} must be a released major version, not a branch'


def test_no_credentials_in_tracked_files():
    tracked = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    leaks = []
    for rel in tracked:
        path = ROOT / rel
        if path.suffix in {'.png', '.gz', '.ico', '.webp', '.jpg', '.zip'} or not path.is_file() or path.stat().st_size > 5_000_000:
            continue
        try:
            text = path.read_text(errors='ignore')
        except OSError:
            continue
        if SECRET_PATTERNS.search(text):
            leaks.append(rel)
    assert leaks == []


def test_secrets_only_reach_workflows_through_the_secrets_context():
    for wf in WORKFLOWS:
        for line in wf.read_text().splitlines():
            if line.strip().startswith('#'):
                continue
            if re.search(r'(API_KEY|TOKEN|SECRET)\s*:\s*\S', line) and 'secrets.' not in line and 'github.token' not in line:
                assert re.search(r":\s*('?'|\"\"|\$\{\{\s*vars\.)", line) or 'FAKE' in line or 'dummy' in line.lower(), f'{wf.name}: {line.strip()}'


def test_security_job_audits_dependencies():
    text = (ROOT / '.github' / 'workflows' / 'tests.yml').read_text()
    assert 'npm audit --omit=dev --audit-level=high' in text and 'pip check' in text
    assert 'pip-audit --skip-editable' in text                              # vulnerabilities, not only compatibility


def test_development_servers_are_never_publicly_exposed():
    """The open dev-only advisories (esbuild through Vite, GHSA-67mh-4wv8-2f99) concern a running development server.
    Production is static files; no workflow or test starts `vite dev`, and every preview server binds to loopback."""
    sources = list((ROOT / 'web' / 'tests').glob('*.mjs')) + list((ROOT / '.github' / 'workflows').glob('*.yml'))
    starts = 0
    for path in sources:
        text = path.read_text()
        assert not re.search(r"vite['\"]?\s*,?\s*['\"]?dev\b|npm run dev\b|'run',\s*'dev'", text), path.name
        for line in text.splitlines():
            if re.search(r"vite['\"]?,\s*\[?['\"]preview|'run',\s*'preview'|vite preview|npm run preview", line):
                starts += 1
                assert "'--host', '127.0.0.1'" in line or "'--host','127.0.0.1'" in line or '--host 127.0.0.1' in line, \
                    f'{path.name}: preview server not bound to loopback: {line.strip()[:120]}'
    assert starts >= 20
