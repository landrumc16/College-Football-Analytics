"""The selected cast recordings are taken from the private archive only by recorded name and checksum."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("voice_archive_refs", Path(__file__).resolve().parents[2] / "scripts/voice_archive_refs.py")
refs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refs)


def _setup(tmp_path, tamper=None, drop=None):
    archive, cast = tmp_path / "archive", {}
    for persona in ("bard", "chronicler"):
        data = f"RIFF {persona} audio".encode()
        cast[persona] = {"reference": {"file": f"{persona}--maya1.wav", "wav_sha256": hashlib.sha256(data).hexdigest()}}
        if persona == drop:
            continue
        folder = archive / "auditions" / persona
        folder.mkdir(parents=True)
        (folder / f"{persona}--maya1.wav").write_bytes(b"changed" if persona == tamper else data)
    path = tmp_path / "cast.json"
    path.write_text(json.dumps({"cast": cast}))
    return archive, path


def test_every_selected_recording_is_found_by_name_and_checksum(tmp_path, monkeypatch):
    archive, cast = _setup(tmp_path)
    monkeypatch.setattr(refs, "CAST", cast)
    monkeypatch.chdir(tmp_path)
    assert refs.main([str(archive), "bard"]) == 0
    assert (tmp_path / "reference/bard--maya1.wav").exists()
    assert sorted(p.name for p in (tmp_path / "peers").glob("*/*--*.wav")) == ["bard--maya1.wav", "chronicler--maya1.wav"]


def test_a_changed_or_missing_recording_is_refused(tmp_path, monkeypatch, capsys):
    archive, cast = _setup(tmp_path, tamper="bard", drop="chronicler")
    monkeypatch.setattr(refs, "CAST", cast)
    monkeypatch.chdir(tmp_path)
    assert refs.main([str(archive), "bard"]) == 1 and not (tmp_path / "reference").exists()
    out = capsys.readouterr().out
    assert "bard: bard--maya1.wav has the wrong checksum" in out and "chronicler: chronicler--maya1.wav is not in the archive" in out
