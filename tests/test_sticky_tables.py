"""Shared sticky table headers and table explanations (application-wide)."""
from pathlib import Path

CSS = Path('web/src/sticky-tables.css').read_text()


def test_shared_sticky_table_styles_are_loaded_once_after_the_design_layers():
    main = Path('web/src/main.tsx').read_text()
    assert main.count("import './sticky-tables.css'") == 1
    assert main.index("import './sticky-tables.css'") > main.index("import './editorial-polish.css'")


def test_headers_stick_opaquely_and_the_team_column_stays_pinned():
    assert '.table-wrap > table > thead th{' in CSS and 'position:sticky' in CSS and 'top:0' in CSS
    assert 'background:#1b2b40' in CSS                                    # opaque heading
    assert '.table-wrap > table > thead th:first-child{z-index:4;left:0' in CSS
    assert '.table-wrap:has(> table)' in CSS                              # card lists reusing .table-wrap unaffected


def test_mobile_frame_stops_above_the_fixed_bottom_navigation():
    assert '@media(max-width:767px)' in CSS and 'env(safe-area-inset-bottom)' in CSS and '100dvh' in CSS


def test_hype_and_trajectory_tables_explain_their_columns_with_expandable_methods():
    # Guides and period labels are published data (rendered by <Guide>/periodLabel) to keep the bundle within budget.
    import json
    card = Path('web/src/ProgramReportCard.tsx').read_text()
    for text in ('<Guide g={depth.copy.guides[view]}', 'aria-label="Report Card seasons"', 'Completed seasons only'):
        assert text in card
    depth = json.loads(Path('web/public/hype-ranking-depth.json').read_text())
    hype, trajectory = depth['copy']['guides']['hype'], depth['copy']['guides']['trajectory']
    # Compact table standard (Nov 30): the essential reading stays visible; definitions and method expand.
    assert hype[0].startswith('**How to read:**') and '**Hype Grade**' in hype[0] and len(hype[0]) < 260
    for text in ('**Preseason Top 25**: started ranked', '**Retained**: started and finished ranked'):
        assert text in hype[2]
    assert hype[1] == 'Column Definitions and How the Grade Is Calculated' and trajectory[1] == 'How the Trajectory Grade Is Calculated'
    labels = json.loads(Path('web/public/v5-program-report-cards.json').read_text())['current_season']['labels']
    assert labels['completed'] == 'Completed seasons 2016–2025.'
    assert 'is provisional, using the latest AP and Coaches polls' in labels['current'] or labels['current'].endswith('.')
