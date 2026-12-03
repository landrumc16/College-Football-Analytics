"""Retained research data for the laboratory. Every loader records the content hash of what it read, so a study's
result names exactly which bytes produced it (reproducibility runner, V10-5.2). Nothing here calls an API."""
from __future__ import annotations

import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FEATURES = ROOT / 'research' / 'v8' / 'challenger-features.json.gz'
TEAM_GAMES = ROOT / 'research' / 'v8' / 'team-games'
WEEKLY_AP = ROOT / 'research' / 'archive' / 'polls' / 'cpa-weekly-ap.json'
ACCEPTED_POLLS = ROOT / 'research' / 'archive' / 'verified' / 'accepted-poll-history.json.gz'
RECORDS = ROOT / 'research' / 'archive' / 'results' / 'team-season-records-2016-2025.json'
HISTORICAL_SEASONS = list(range(2016, 2026))
# Chronological separation used by every study unless its registration says otherwise.
TRAIN_SEASONS = [2016, 2017, 2018, 2019, 2021]          # exploration and fitting (2020 reported separately)
HOLDOUT_SEASONS = [2022, 2023, 2024, 2025]              # confirmatory, used once per registered hypothesis
ATYPICAL = [2020]                                       # shortened, uneven COVID season
# College Poll Archive spellings -> the statistics provider's names (verified against both archives).
POLL_NAMES = {'Appalachian State': 'App State', 'Connecticut': 'UConn', 'Hawaii': "Hawai'i", 'Miami (FL)': 'Miami',
              'Mississippi': 'Ole Miss', 'San Jose State': 'San José State'}

_receipts = {}


def _read(path):
    raw = path.read_bytes()
    _receipts[str(path.relative_to(ROOT))] = hashlib.sha256(raw).hexdigest()
    return raw


def receipts():
    return dict(sorted(_receipts.items()))


def reset_receipts():
    _receipts.clear()


@lru_cache(maxsize=None)
def _features():
    return json.loads(gzip.decompress(_read(FEATURES)))['records']


def features():
    """As-of pregame game snapshots (V8): every feature uses games strictly before the game's week. Includes 'gap', the
    retrospective incumbent-method rating gap with home field (a replay, never an archived forecast)."""
    _read(FEATURES)
    return _features()


@lru_cache(maxsize=None)
def _team_games(season):
    return json.loads(gzip.decompress(_read(TEAM_GAMES / f'{season}.json.gz')))['rows']


def team_games(season):
    _read(TEAM_GAMES / f'{season}.json.gz')
    return _team_games(season)


def games(season):
    """One row per game (home perspective, neutral flag) for completed games with an FBS team."""
    out = {}
    for r in team_games(season):
        if r['game_id'] in out or r['site'] == 'away' or r.get('pf') is None:
            continue
        out[r['game_id']] = {'game_id': r['game_id'], 'season': season, 'week': r['week'], 'date': r['date'],
                             'season_type': r['season_type'], 'home': r['team'], 'away': r['opp'],
                             'neutral': r['site'] == 'neutral', 'home_score': r['pf'], 'away_score': r['pa'],
                             'home_fbs': r['team_fbs'], 'away_fbs': r['opp_fbs'],
                             'home_conf': r['team_conf'], 'away_conf': r['opp_conf']}
    return sorted(out.values(), key=lambda g: (g['date'] or '', g['game_id']))


@lru_cache(maxsize=None)
def _weekly_ap():
    return json.loads(_read(WEEKLY_AP))['seasons']


def weekly_ap(season):
    """[(label, {team: rank})] in release order; 'RV' (others receiving votes) rows are excluded."""
    _read(WEEKLY_AP)
    out = []
    for poll in _weekly_ap().get(str(season), []):
        ranks = {}
        for row in poll['rows']:
            if row[0].isdigit():
                ranks[POLL_NAMES.get(row[1], row[1])] = int(row[0])
        out.append((poll['label'], ranks))
    return out


@lru_cache(maxsize=None)
def _accepted():
    return json.loads(gzip.decompress(_read(ACCEPTED_POLLS)))


def accepted_polls():
    _read(ACCEPTED_POLLS)
    return [dict(r, team=POLL_NAMES.get(r['team'], r['team'])) for r in _accepted()]


@lru_cache(maxsize=None)
def _records():
    return json.loads(_read(RECORDS))['seasons']


def records():
    """{season: {team: record}} for FBS team-seasons 2016-2025 (descriptive results)."""
    _read(RECORDS)
    return {s['season']: {t['team']: t for t in s['teams']} for s in _records()}


def split(season):
    return 'holdout' if season in HOLDOUT_SEASONS else 'atypical' if season in ATYPICAL else 'train' if season in TRAIN_SEASONS else 'other'
