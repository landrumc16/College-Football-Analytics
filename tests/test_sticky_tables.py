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
    card = Path('web/src/ProgramReportCard.tsx').read_text()
    for text in ('How to read:', 'Preseason Top 25</strong>: started ranked',
                 'Retained</strong>: started and finished ranked', 'How the Hype Grade Is Calculated',
                 'How the Trajectory Grade Is Calculated', 'aria-label="Report Card seasons"',
                 'Completed seasons only', 'is provisional, using the latest AP and Coaches polls'):
        assert text in card
