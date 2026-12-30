"""Narration: spoken text for browser speech and offline synthesis, and the experimental audio sample.

    python -m cfb_journal.narration spoken FILE.md                 print the text a voice will receive
    python -m cfb_journal.narration sample FILE.md OUT_DIR         synthesize with Kokoro-82M (Apache-2.0), offline

The pronunciation lexicon (operations/journal/pronunciation.json) is shared with the Journal preview's in-browser
narration, so both read "35-13" as "35 to 13" and "Texas A&M" as "Texas A and M". Synthesis needs the optional
packages kokoro and soundfile and the system tool espeak-ng; it runs only in the dispatch-only workflow
journal-audio-sample.yml, never in production, and its output is an experimental sample, not a publication.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from . import article

ROOT = Path(__file__).resolve().parents[2]
LEXICON = json.loads((ROOT / "operations/journal/pronunciation.json").read_text())
# The first experimental sample's Kokoro voices. REJECTED for production by the owner (2026-12-30): too young, too
# little authority and character, partly British. Kept only so the archived sample can be reproduced. Casting for the
# six writers (mature male American voices) is in docs/journal/VOICE-CASTING.md and cfb_journal.casting.
PERSONA_VOICES = {
    "chronicler": {"voice": "bm_george", "speed": 0.92},
    "bard": {"voice": "am_michael", "speed": 0.85},
    "old_sportswriter": {"voice": "am_puck", "speed": 1.08},
    "folklorist": {"voice": "af_heart", "speed": 0.97},
    "strategist": {"voice": "am_fenrir", "speed": 1.02},
    "investigator": {"voice": "bf_emma", "speed": 1.0},
}


def spoken(text):
    """Apply the lexicon: literal replacements (longest first, whole words), then patterns."""
    text = article.MARK.sub("", text)
    text = re.sub(r"\*\*?([^*]+)\*\*?", r"\1", text)
    for entry in sorted(LEXICON["replacements"], key=lambda e: -len(e["text"])):
        text = re.sub(r"(?<![\w&])" + re.escape(entry["text"]) + r"(?![\w&])", entry["say"], text)
    for entry in LEXICON["patterns"]:
        text = re.sub(entry["pattern"], entry["say"], text)
    return text


def sample(path, out_dir):
    import numpy as np                      # optional dependencies, installed only in the audio workflow
    import soundfile as sf
    from kokoro import KPipeline

    meta = article.load(path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pipelines = {"a": KPipeline(lang_code="a"), "b": KPipeline(lang_code="b")}
    receipts = []

    def render(text, persona, name):
        cfg = PERSONA_VOICES[persona]
        pipe = pipelines[cfg["voice"][0]]
        chunks = [audio for _, _, audio in pipe(spoken(text), voice=cfg["voice"], speed=cfg["speed"], split_pattern=r"\n+")]
        audio = np.concatenate([np.asarray(c) for c in chunks])
        target = out_dir / f"{name}.wav"
        sf.write(target, audio, 24000)
        receipts.append({"file": target.name, "persona": persona, **cfg, "seconds": round(len(audio) / 24000, 1),
                         "sha256": hashlib.sha256(target.read_bytes()).hexdigest()})

    render(meta["body"], meta.get("narrator_voice", "folklorist"), meta["id"])
    line = ("This is the College Football Journal. Every story is researched, footnoted and checked "
            "before it reaches you.")
    for persona in PERSONA_VOICES:
        render(f"The {persona.replace('_', ' ')}. {line}", persona, f"voice-{persona}")
    (out_dir / "receipt.json").write_text(json.dumps({"script": str(path), "model": "hexgrad/Kokoro-82M (Apache-2.0)",
                                                      "files": receipts}, indent=1) + "\n")
    return receipts


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[0] == "spoken":
        print(spoken(article.load(argv[1])["body"]))
        return 0
    if argv[0] == "sample":
        print(json.dumps(sample(argv[1], argv[2]), indent=1))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
