"""The retired Google Sheet is an inactive backup: GitHub must not depend on it, and its archive must stay intact."""
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'research/archive/legacy-spreadsheet'
LIVE_GOOGLE = re.compile(r'docs\.google\.com/spreadsheets|sheets\.googleapis\.com|script\.google\.com|gspread|googleapiclient')


def test_no_runtime_dependency_on_google_sheets():
    roots = [ROOT / 'src', ROOT / 'scripts', ROOT / '.github/workflows', ROOT / 'web/src']
    offenders = [str(p.relative_to(ROOT)) for r in roots for p in r.rglob('*')
                 if p.is_file() and p.suffix in {'.py', '.yml', '.yaml', '.ts', '.tsx', '.js', '.mjs', '.sh'}
                 and LIVE_GOOGLE.search(p.read_text(errors='ignore'))]
    assert not offenders, offenders


def test_archive_files_match_recorded_hashes():
    readme = (ARCHIVE / 'README.md').read_text()
    for name in ('workbook-snapshot-2026-11-29.json.gz', 'apps-script-cfb_auto_update-2026-09-09.gs',
                 'research-code-bundle-2026-10-13.txt'):
        digest = hashlib.sha256((ARCHIVE / name).read_bytes()).hexdigest()
        assert f'`{name}`' in readme and digest in readme, name


def test_snapshot_preserves_every_tab_and_the_unique_history():
    snap = json.load(gzip.open(ARCHIVE / 'workbook-snapshot-2026-11-29.json.gz'))
    sheets = {s['title']: s for s in snap['sheets']}
    assert len(sheets) == 26 and len(snap['named_ranges']) == 10
    for hidden in ('Teams', 'Games', 'FullSchedule', 'Results SOS', 'RatingHistory', 'PredictionHistory', 'PreseasonPrior'):
        assert sheets[hidden]['state'] == 'hidden' and sheets[hidden]['non_empty_cells'] > 0, hidden
    ph = sheets['PredictionHistory']['cells']
    weeks = {ph[f'A{r}']['v'] for r in range(2, 2002) if f'A{r}' in ph and isinstance(ph[f'A{r}']['v'], (int, float))}
    assert {2, 13} <= {int(w) for w in weeks}
    assert sheets['Games']['formula_cells'] > 30000   # formulas are kept, not only values


def test_public_snapshot_carries_no_cfbd_betting_lines():
    """CFBD permits lines only inside team and game pages, never as a standalone dataset (Nov 16, 2026)."""
    snap = json.load(gzip.open(ARCHIVE / 'workbook-snapshot-2026-11-29.json.gz'))
    sheets = {s['title']: s['cells'] for s in snap['sheets']}
    number = lambda c: isinstance(c['v'], (int, float)) and not isinstance(c['v'], bool)
    lines = [(t, k) for t, col in (('Predictions', 'M'), ('PredictionHistory', 'O'))
             for k, c in sheets[t].items() if re.fullmatch(col + r'\d+', k) and number(c)]
    assert not lines, lines[:5]
    # Every row that had a line also lost the probability derived from it; the formula itself is kept.
    redacted_rows = {k[1:] for k, c in sheets['PredictionHistory'].items() if k.startswith('O') and c.get('redacted')}
    assert redacted_rows and all(sheets['PredictionHistory'][f'E{r}']['v'] is None for r in redacted_rows)
    assert sheets['Predictions']['H6'].get('f', '').startswith('=IF(') and sheets['Predictions']['H6']['v'] is None
    assert snap['redaction']['cells'] == 431


def test_archive_has_no_credentials_or_personal_contact_details():
    secret = re.compile(r'[A-Za-z0-9._%+-]+@(?!email\.com)[A-Za-z0-9.-]+\.[a-z]{2,}|Bearer [A-Za-z0-9+/=]{20,}|'
                        r'(?:api[_-]?key|token|secret)\s*[:=]\s*["\'][A-Za-z0-9+/=_-]{16,}', re.I)
    for path in ARCHIVE.iterdir():
        text = gzip.open(path).read().decode() if path.suffix == '.gz' else path.read_text()
        assert not secret.search(text), (path.name, secret.search(text).group())
