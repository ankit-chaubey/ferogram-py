import types
import wave

import pytest

from ferogram.methods.media.meta import audio as meta
from ferogram.raw import tl as _tl
from ferogram.raw.generated._tl_schema import _SCHEMA


def fake(tags, length):
    info = types.SimpleNamespace(length=length)
    return types.SimpleNamespace(File=lambda path, easy=False: types.SimpleNamespace(tags=tags, info=info))


def test_nothing_without_mutagen(monkeypatch):
    monkeypatch.setattr(meta, "mutagen", None)
    assert meta.audio_attr("x.mp3") is None


def test_tags_fill_missing(monkeypatch):
    monkeypatch.setattr(meta, "mutagen", fake({"title": ["Song"], "artist": ["Band"]}, 200.4))
    assert meta.audio_attr("x.mp3") == {
        "_": "documentAttributeAudio", "duration": 200, "title": "Song", "performer": "Band",
    }


def test_user_values_win(monkeypatch):
    monkeypatch.setattr(meta, "mutagen", fake({"title": ["Song"], "artist": ["Band"]}, 200))
    attr = meta.audio_attr("x.mp3", title="Mine", duration=5)
    assert attr["title"] == "Mine" and attr["duration"] == 5 and attr["performer"] == "Band"


def test_user_values_without_mutagen(monkeypatch):
    monkeypatch.setattr(meta, "mutagen", None)
    attr = meta.audio_attr("x.mp3", performer="Me")
    assert attr == {"_": "documentAttributeAudio", "duration": 0, "performer": "Me"}
    assert _tl.serialize(attr, _SCHEMA)


def test_unreadable_file(monkeypatch):
    def boom(path, easy=False):
        raise ValueError("bad")
    monkeypatch.setattr(meta, "mutagen", types.SimpleNamespace(File=boom))
    assert meta.audio_attr("x.mp3") is None


def test_real_mutagen_duration(tmp_path):
    pytest.importorskip("mutagen")
    path = tmp_path / "a.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * 8000 * 3)
    assert meta.audio_attr(str(path))["duration"] == 3
