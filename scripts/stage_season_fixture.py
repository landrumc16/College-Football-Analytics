"""Controlled season-stage data for browser tests (offline; no source API calls).

Browser tests that need games still to be played (market finder, calculator, explanations) cannot rely on the live
publication: after the regular season, conference championships and Selection Sunday there may be none. They fall
back to this frozen, genuine stage: the pre-championship snapshot of Dec 4, 2026 (every regular-season game final,
ten conference championship games still to be played, no official CFP selections). This script derives the files
the browser reads (game explanations and the what-if packet) from that frozen report and snapshot with the existing
publishers, so the fixture stays exactly
what production would have published at that point in the season.
"""
import argparse
import json
from pathlib import Path

from cfb_analytics import explain_publish
from scripts.v9_scenario_packet import build_packet

STAGE = Path('tests/fixtures/pre-championship-2026')


def build(stage=STAGE):
    report_bytes, snapshot_bytes = (stage / 'season-2026-report.json').read_bytes(), (stage / 'cfbd-2026-games.json').read_bytes()
    report, snapshot = json.loads(report_bytes), json.loads(snapshot_bytes)
    if report.get('retrieved_at') != snapshot.get('retrieved_at'):
        raise SystemExit('frozen report and snapshot differ')
    explanations = explain_publish.build(report, snapshot, json.loads(explain_publish.pub.EVAL.read_text()),
                                         json.loads(Path('research/v8/fbs-membership.json').read_text()))
    explanations['generated_at'] = report['retrieved_at']        # deterministic: the frozen stage, not the build time
    # The what-if packet paired to the exact frozen report bytes, as production pairs it with the deployed report.
    return {'prediction-explanations.json': explanations, 'v6-scenario-input.json': build_packet(report_bytes, snapshot_bytes)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=STAGE)
    args = parser.parse_args(argv)
    for name, payload in build().items():
        (args.out / name).write_text(json.dumps(payload, separators=(',', ':'), sort_keys=True) + '\n')
        print(f'{args.out / name}: {len(payload["games"])} games')


if __name__ == '__main__':
    main()
