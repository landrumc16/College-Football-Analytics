"""Issue #251: shared official-results input and last-good recap retention."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from cfb_analytics import season_recap as sr

NOW = datetime(2026, 9, 6, 12, tzinfo=timezone.utc)
ROSTER = [{"name": "A", "conference": "C", "prior": 2.0},
          {"name": "B", "conference": "C", "prior": 1.0}]
SNAPSHOT = {"season": 2026, "retrieved_at": "2026-09-01T00:00:00Z", "games": [
    {"game_id": 1, "week": 1, "start_date": "2026-09-05T23:00:00Z",
     "home": "A", "away": "B", "completed": False, "home_score": None,
     "away_score": None, "neutral_site": False}]}


def observation(home_score=31, away_score=28):
    return {"kind": "game_final", "status": "final", "game_id": 1, "home": "A", "away": "B",
            "home_score": home_score, "away_score": away_score,
            "observed_at": "2026-09-06T03:00:00Z", "confirmation_tier": "two_source",
            "conflicts": [], "evidence": [{"family": "school.example"}, {"family": "conference.example"}]}


class VerifiedRecapInputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.public = self.root / "web/public/season-recaps"
        self.inbox = self.root / "operations/rapid-inbox"
        self.inbox.mkdir(parents=True)
        self.write("data/cfbd-2026-games.json", SNAPSHOT)
        self.write("data/season-2026-report.json", {"generated_at": "2026-09-06T12:00:00Z",
                   "rankings": [{"team": "A", "projected_wins": 1, "rating": 2, "rank": 1},
                                {"team": "B", "projected_wins": 0, "rating": 1, "rank": 2}]})
        self.write("operations/rapid-inbox/one.json", {"observations": [observation()]})

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def run_recap(self):
        resolve = sr.verified_current_snapshot
        with patch.multiple(sr, ROOT=self.root, PUBLIC=self.public, LEDGER=self.root / "ledger",
                            HISTORY_SEASONS=range(0)), patch("cfb_analytics.parity.load_baseline",
                            return_value=(ROSTER, [])), patch.object(sr, "membership", return_value={}), \
                patch.object(sr, "personnel_context", return_value={}), \
                patch.object(sr, "verified_current_snapshot",
                             side_effect=lambda snapshot, roster, inbox: resolve(snapshot, roster, inbox, now=NOW)):
            sr.main(["--season", "2026"])

    def test_official_final_reaches_recap_without_provider_access(self):
        self.run_recap()
        path = self.public / "2026.json"
        recap = json.loads(path.read_text())
        self.assertEqual(recap["schools"]["A"]["regular_season"]["wins"], 1)
        self.assertEqual(recap["schools"]["B"]["regular_season"]["losses"], 1)
        evidence = recap["regular_season_inputs"]["official_finals"][0]
        self.assertEqual(evidence["tier"], "two_source")
        self.assertEqual(evidence["publishers"], ["conference.example", "school.example"])
        self.assertFalse(json.loads((self.root / "data/cfbd-2026-games.json").read_text())["games"][0]["completed"])
        first = path.read_bytes()
        self.run_recap()
        self.assertEqual(path.read_bytes(), first)

    def test_conflict_retains_recap_and_recovery_clears_status(self):
        self.run_recap()
        path = self.public / "2026.json"
        original = path.read_bytes()
        self.write("operations/rapid-inbox/conflict.json", {"observations": [observation(28, 31)]})
        self.run_recap()
        self.assertEqual(path.read_bytes(), original)
        status = json.loads((self.public / "index.json").read_text())["seasons"][0]["input_status"]
        self.assertEqual(status["state"], "incomplete")
        self.assertTrue(any("conflicting" in reason for reason in status["reasons"]))
        (self.inbox / "conflict.json").unlink()
        self.run_recap()
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(json.loads((self.public / "index.json").read_text())["seasons"][0]["input_status"],
                         {"state": "verified"})

    def test_unverified_overdue_input_does_not_create_recap(self):
        (self.inbox / "one.json").unlink()
        self.run_recap()
        self.assertFalse((self.public / "2026.json").exists())


if __name__ == "__main__":
    unittest.main()
