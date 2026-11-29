"""Browser tests must not hardcode schools where the app only offers schools with an upcoming game.

Prediction suggestions and the market game finder list only schools with a pending forecast, so a fixed school
(Georgia on Nov 28, 2026) disappears once its schedule ends and blocks production deploys. Such tests take their
schools from the report under test via web/tests/schedule-data.mjs.
"""
import re
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1] / 'web/tests'
SCHEDULE_DEPENDENT = [
    # an option clicked in the prediction suggestions listbox
    re.compile(r"name:\s*'Suggested schools'[^\n]*?getByRole\(\s*'option'\s*,\s*\{\s*name:\s*'[^']+'"),
    # a school typed into the market game finder
    re.compile(r"getByLabel\(\s*'Find a Game by Team Name'[^)]*\)\.fill\(\s*'[^']+'\s*\)"),
]


def test_no_literal_schools_in_schedule_dependent_selectors():
    offenders = []
    for path in sorted(TESTS.glob('*.mjs')):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if any(p.search(line) for p in SCHEDULE_DEPENDENT):
                offenders.append(f'{path.name}:{number}')
    assert not offenders, 'Choose schools with pendingSchools() from schedule-data.mjs: ' + ', '.join(offenders)


def test_guard_detects_the_original_failure():
    original = ("await page.getByRole('listbox', { name: 'Suggested schools' }).getByRole('option', "
                "{ name: 'Georgia', exact: true }).click();")
    market = "await p.getByLabel('Find a Game by Team Name',{exact:true}).fill('Georgia')"
    assert SCHEDULE_DEPENDENT[0].search(original) and SCHEDULE_DEPENDENT[1].search(market)
    assert not SCHEDULE_DEPENDENT[0].search(original.replace("'Georgia'", 'school'))


def test_shared_helper_is_used_by_the_deploy_and_favorites_tests():
    for name in ('mobile-smoke.mjs', 'favorite-defaults.mjs'):
        assert "from './schedule-data.mjs'" in (TESTS / name).read_text(), name


DATA_NAME_LOCATOR = re.compile(r"getByRole\(\s*'(?:radio|option)'\s*,\s*\{\s*name:\s*(?![\s'\"`])[^}]*\}")


def test_school_names_from_data_are_matched_exactly():
    """A school name taken from the data must match exactly: 'Arizona' also matches 'Arizona State' (Nov 29)."""
    offenders = []
    for path in sorted(TESTS.glob('*.mjs')):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            for match in DATA_NAME_LOCATOR.finditer(line):
                if 'exact' not in match.group(0):
                    offenders.append(f'{path.name}:{number}')
    assert not offenders, 'Add exact: true to data-derived school locators: ' + ', '.join(offenders)
    assert DATA_NAME_LOCATOR.search("calc.getByRole('radio', { name: first.home })")


UNESCAPED_DATA_REGEX = re.compile(r"new RegExp\(`[^`]*\$\{(?!esc\(|escapeRegExp\()[a-z]\w*\.(?:home|away|team|school)\}")


def test_school_names_from_data_are_escaped_in_regexes():
    """'Miami (FL)' in a RegExp matches no text: the parentheses are a group (Nov 29)."""
    offenders = []
    for path in sorted(TESTS.glob('*.mjs')):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if UNESCAPED_DATA_REGEX.search(line):
                offenders.append(f'{path.name}:{number}')
    assert not offenders, 'Escape data-derived school names with escapeRegExp() from schedule-data.mjs: ' + ', '.join(offenders)
    assert UNESCAPED_DATA_REGEX.search("new RegExp(`${first.away}.*${first.home}`)")
    assert not UNESCAPED_DATA_REGEX.search("new RegExp(`${esc(first.away)}.*Week ${first.week}`)")
