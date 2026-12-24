"""Production, 2026-12-23: the rapid-publication contract check exited 1 when the published file was VALID.

sys.exit('') (an empty error list joined) is a failure exit, so every verified final dispatched to the rapid job since
#234 stopped before publication. A passing check must exit 0, and a failing one must still fail with its errors.
"""
import re
import subprocess
import sys


def _check_line():
    text = open('.github/workflows/refresh-data.yml').read()
    lines = [l.strip() for l in text.splitlines() if 'contracts.validate_bytes' in l and 'fast-results.json' in l]
    assert len(lines) == 1
    return re.search(r'python -c "(.*)"', lines[0]).group(1)


def test_a_valid_file_exits_zero_and_an_invalid_one_fails():
    code = _check_line()
    tail = code[code.rindex('sys.exit('):]                       # the workflow's own exit expression
    assert tail == "sys.exit('; '.join(e) or None)"
    for errors, expected in (([], 0), (['missing field'], 1)):
        done = subprocess.run([sys.executable, '-c', f'import sys; e = {errors!r}; {tail}'], capture_output=True, text=True)
        assert done.returncode == expected, (errors, done.stderr)
        if errors:
            assert 'missing field' in done.stderr
