"""Place the owner-selected cast recordings from the private voice archive, verified by checksum.

python scripts/voice_archive_refs.py ARCHIVE_DIR [PERSONA]

The archive is a checkout of the private store's `voice-archive` branch. Each cast member's selected audition is found by
its recorded file name (operations/journal/voice-cast.json) and accepted only if its sha256 matches. With PERSONA, that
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


def locate(archive, cast):
    found, problems = {}, []
    files = [p for p in Path(archive).rglob("*.wav") if ".git" not in p.parts]
    for persona, member in cast.items():
        ref = member["reference"]
        matches = [p for p in files if p.name == ref["file"]
                   and hashlib.sha256(p.read_bytes()).hexdigest() == ref["wav_sha256"]]
        if matches:
            found[persona] = matches[0]
        else:
            named = [p for p in files if p.name == ref["file"]]
            problems.append(f"{persona}: {ref['file']} " + ("has the wrong checksum" if named else "is not in the archive"))
    return found, problems


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    cast = json.loads(CAST.read_text())["cast"]
    found, problems = locate(args[0], cast)
    for persona, path in sorted(found.items()):
        print(f"verified\t{persona}\t{path.name}\t{cast[persona]['reference']['wav_sha256'][:16]}")
    if problems:
        print("\n".join("MISSING\t" + p for p in problems))
        return 1
    if len(args) > 1:
        Path("reference").mkdir(exist_ok=True)
        shutil.copy(found[args[1]], Path("reference") / found[args[1]].name)
        for persona, path in found.items():
            (Path("peers") / persona).mkdir(parents=True, exist_ok=True)
            shutil.copy(path, Path("peers") / persona / path.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
