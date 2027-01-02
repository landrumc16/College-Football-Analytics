"""The owner-selected voice cast must stay exactly as chosen, and narration must cover the whole article."""
import json
import re

from cfb_journal import article
from cfb_journal import voice_production as vp
from cfb_journal.casting import AUDITIONS, _words
from cfb_journal.narration import spoken

SELECTED = {"old_sportswriter": ("A", "maya1"), "chronicler": ("C", "maya1"), "bard": ("A", "qwen3alt"),
            "folklorist": ("A", "maya1"), "strategist": ("C", "maya1"), "investigator": ("C", "qwen3")}


def test_cast_is_the_owner_selection_and_matches_the_audition_receipts():
    receipts = json.loads((AUDITIONS.parent / "receipts.json").read_text())["auditions"]
    receipts = {(r["persona"], r["engine"]): r for r in receipts}
    order = list(json.loads(AUDITIONS.read_text())["personas"])
    assert {p: (c["audition"], c["engine"]) for p, c in vp.CAST["cast"].items()} == SELECTED
    for persona, cast in vp.CAST["cast"].items():
        shift = order.index(persona) % 3  # the listening page's rotation
        engines = ["maya1", "qwen3", "qwen3alt"]
        assert (engines[shift:] + engines[:shift])["ABC".index(cast["audition"])] == cast["engine"]
        receipt = receipts[persona, cast["engine"]]
        assert cast["reference"]["wav_sha256"] == receipt["sha256"]
        assert (cast["description"], cast["seed"]) == (receipt["description"], receipt["seed"])


def test_passages_cover_the_whole_article_in_order():
    for cast in vp.CAST["cast"].values():
        path = vp.ROOT / f"research/journal/articles/{cast['article']}.md"
        meta = article.load(path)
        parts = vp.passages(path)
        said = _words(" ".join(text for text, _ in parts))
        assert said == _words(spoken(meta["title"]) + " " + spoken(meta["body"]) + " " + vp.CLOSING)
        assert parts[-1][0] == vp.CLOSING
        assert all(8 <= len(text.split()) <= vp.MAX_WORDS + 15 for text, _ in parts)
        assert not re.search(r"\[\^", " ".join(text for text, _ in parts))
