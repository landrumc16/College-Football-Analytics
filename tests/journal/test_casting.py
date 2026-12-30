"""Voice casting auditions: definitions, objective checks and the owner listening page (no synthesis here)."""
import json
import re

from cfb_journal import casting


def test_every_personality_has_one_passage_for_all_auditions_and_a_male_american_brief():
    specs = casting.auditions()
    assert set(specs) == set(casting.PERSONA_NAMES)
    for persona, spec in specs.items():
        assert 80 <= spec["words"] == len(spec["passage"].split()) <= 130, persona  # roughly 30 to 60 seconds
        for key in ("description", "maya1", "qwen3alt"):
            text = spec[key].lower()
            assert ("man" in text or "male" in text) and "american" in text, (persona, key)
            assert "british" not in text and "young" not in text
        # the passage is verbatim text from an already reviewed Journal article
        body = (casting.ROOT / "research/journal/articles" / f"{spec['source_article']}.md").read_text()
        plain = re.sub(r"\[\^[^\]]+\]", "", body)
        assert all(s in plain for s in re.split(r"(?<=[.!?])\s+", spec["passage"])), persona


def test_word_error_rate_and_sentence_chunks():
    assert casting.wer("Texas Tech beat Auburn 35 to 13.", "texas tech beat auburn 35 to 13") == 0
    assert casting.wer("one two three four", "one two four") == 0.25
    chunks = casting.sentences("A b c. D e f g. H i.", 4)
    assert chunks == ["A b c.", "D e f g.", "H i."] and casting.sentences("A b. C d.", 10) == ["A b. C d."]


def test_listening_page_labels_auditions_blind_and_reports_missing_ones(tmp_path):
    for persona in casting.PERSONA_NAMES:
        for engine in ("maya1", "qwen3"):
            (tmp_path / f"{persona}--{engine}.mp3").write_bytes(b"ID3fake")
            (tmp_path / f"{persona}--{engine}.json").write_text(json.dumps(
                {"description": "A man in his sixties", "seconds": 40.0, "median_pitch_hz": 95.0, "word_error_rate": 0.02,
                 "words_per_minute": 150, "generation_seconds": 400.0}))
    page = casting.page(tmp_path, embed=True)
    assert page.count("<audio") == 12 and page.count("did not complete") == 6
    assert 'name="robots" content="noindex,nofollow"' in page and "data:audio/mpeg;base64," in page
    first = page.index('id="old_sportswriter"'), page.index('id="chronicler"')
    # engine order rotates by personality, so "Audition A" is not always the same model
    a_old = page[first[0]:first[1]].split("<h3>Audition A", 1)[1].split("<h3>Audition B", 1)[0]
    a_chr = page[first[1]:].split("<h3>Audition A", 1)[1].split("<h3>Audition B", 1)[0]
    assert ("maya1" in a_old) != ("maya1" in a_chr)
    ids = re.findall(r'\sid="([^"]+)"', page)
    assert len(ids) == len(set(ids))
