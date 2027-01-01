"""The private listening package: every recording verified by checksum, with an accessible page and transcripts."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import voice_listening_package as pkg  # noqa: E402

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def _fake(tmp_path, monkeypatch):
    """One synthetic receipt whose recording is a one-second tone (no voice)."""
    archive, receipts = tmp_path / "archive" / "recordings", tmp_path / "receipts"
    archive.mkdir(parents=True), receipts.mkdir()
    flac = archive / "bard--written-in-a-hotel-room.flac"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=1", str(flac)], check=True)
    real = json.loads((ROOT / "research/journal/audio/production/bard--article.json").read_text())
    receipt = {**real, "sha256": hashlib.sha256(flac.read_bytes()).hexdigest(), "seconds": 1.0}
    (receipts / "bard--article.json").write_text(json.dumps(receipt))
    monkeypatch.setattr(pkg, "RECEIPTS", receipts)
    return tmp_path / "archive", flac


def test_every_recording_in_the_receipts_is_present_in_the_real_receipt_set():
    names = sorted(json.loads(p.read_text())["file"] for p in pkg.RECEIPTS.glob("*--article.json"))
    assert len(names) == 6 and all(n.endswith(".flac") for n in names)


@needs_ffmpeg
def test_the_package_holds_players_transcripts_and_the_disclosure(tmp_path, monkeypatch):
    archive, flac = _fake(tmp_path, monkeypatch)
    items, problems = pkg.build(archive, tmp_path / "out")
    assert problems == [] and len(items) == 1
    out = tmp_path / "out"
    assert (out / flac.name).read_bytes() == flac.read_bytes()
    assert (out / "bard--written-in-a-hotel-room.mp3").stat().st_size > 0
    page = (out / "index.html").read_text()
    assert 'lang="en"' in page and "<audio controls" in page and "aria-label=" in page and "<caption>" in page
    assert "Full transcript" in page and "not a real person" in page and "noindex" in page
    assert "Written in a Hotel Room" in (out / "bard--written-in-a-hotel-room.txt").read_text()


@needs_ffmpeg
def test_a_changed_recording_is_refused_and_nothing_is_written(tmp_path, monkeypatch):
    archive, flac = _fake(tmp_path, monkeypatch)
    flac.write_bytes(flac.read_bytes() + b"\0")
    items, problems = pkg.build(archive, tmp_path / "out")
    assert items is None and problems == ["bard--written-in-a-hotel-room.flac has the wrong checksum"]
    assert not (tmp_path / "out").exists()
