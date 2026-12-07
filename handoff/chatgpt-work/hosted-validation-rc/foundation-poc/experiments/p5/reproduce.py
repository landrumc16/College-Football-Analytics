"""Read-only project R5 reproduction, with outbound sockets disabled."""
import argparse
import json
from pathlib import Path
import socket
import sys


def denied(*args, **kwargs):
    raise PermissionError('P5 network policy: no network')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--upstream', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    socket.socket.connect = denied
    socket.create_connection = denied
    # Confirm the deny policy is exercised, rather than only declaring offline intent.
    try:
        socket.create_connection(('127.0.0.1', 1))
    except PermissionError:
        pass
    else:
        raise AssertionError('network was not denied')
    sys.path.insert(0, str(a.upstream / 'src'))
    from cfb_analytics.lab import runner
    registration = next(s for s in runner.registry()['studies'] if s['id'] == 'R5')
    result = runner.run_study(registration)
    baseline = json.loads((a.upstream / 'research/v10/studies/R5.json').read_text())
    if result != baseline:
        a.output.with_suffix('.difference.json').write_text(json.dumps({'expected': baseline, 'actual': result}, indent=2))
        raise AssertionError('R5 differs from committed reference')
    a.output.write_text(json.dumps(result, sort_keys=True, separators=(',', ':')) + '\n')
    print(json.dumps({'study': 'R5', 'exact_committed_result_equal': True, 'network_denied_probe': True}))
