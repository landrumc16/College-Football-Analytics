"""Place the owner-selected cast recordings from the private voice archive, verified by checksum.

python scripts/voice_archive_refs.py ARCHIVE_DIR [PERSONA]

The archive is a checkout of the private store's `voice-archive` branch. Each cast member's selected audition is found by
its recorded file name (operations/journal/voice-cast.json), as the WAV itself or as its lossless FLAC copy decoded back
to 16-bit PCM WAV the way casting wrote it, and accepted only if the WAV's sha256 matches. With PERSONA, that
member's recording is copied to reference/ and all six to peers/<persona>/; without it, all six are only verified.
Prints file names and checksums only; audio never leaves the runner.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

CAST = Path(__file__).resolve().parents[1] / "operations/journal/voice-cast.json"


def as_wav(path, scratch):
    """The WAV bytes an archived file stands for: the file itself, or its FLAC copy decoded back to 16-bit PCM WAV."""
    if path.suffix.lower() == ".wav":
        return path
    import soundfile as sf
    audio, rate = sf.read(path, dtype="int16")
    target = Path(scratch) / (path.stem + ".wav")
    sf.write(target, audio, rate, subtype="PCM_16")
    return target


def locate(archive, cast, scratch):
    found, problems = {}, []
    files = [p for p in Path(archive).rglob("*") if p.suffix.lower() in (".wav", ".flac") and ".git" not in p.parts]
    for persona, member in cast.items():
        ref = member["reference"]
        stem = Path(ref["file"]).stem
        named = [p for p in files if p.stem == stem]
        matches = [w for w in (as_wav(p, scratch) for p in named)
                   if hashlib.sha256(w.read_bytes()).hexdigest() == ref["wav_sha256"]]
        if matches:
            found[persona] = matches[0]
        else:
            problems.append(f"{persona}: {ref['file']} " + ("has the wrong checksum" if named else "is not in the archive"))
    if problems:   # names only (persona--engine labels already public in voice-cast.json); never audio
        problems.append("audio files in the archive: " + ", ".join(sorted(str(p.relative_to(archive)) for p in files)))
    return found, problems


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    cast = json.loads(CAST.read_text())["cast"]
    import tempfile
    found, problems = locate(args[0], cast, tempfile.mkdtemp())
    for persona, path in sorted(found.items()):
        print(f"verified\t{persona}\t{cast[persona]['reference']['file']}\t{cast[persona]['reference']['wav_sha256'][:16]}")
    if problems:
        print("\n".join("MISSING\t" + p for p in problems))
        return 1
    if len(args) > 1:
        Path("reference").mkdir(exist_ok=True)
        shutil.copy(found[args[1]], Path("reference") / cast[args[1]]["reference"]["file"])
        for persona, path in found.items():
            (Path("peers") / persona).mkdir(parents=True, exist_ok=True)
            shutil.copy(path, Path("peers") / persona / cast[persona]["reference"]["file"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
