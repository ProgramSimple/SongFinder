import io
import time

import numpy as np

from songfinder.audio.base import DEFAULT_DESKTOP, DEFAULT_MIC, AudioSource
from songfinder.cli import run
from songfinder.recognition.models import Track

SONG = Track(title="Blinding Lights", artist="The Weeknd", album="After Hours", year="2019")
SIMILAR = Track(title="Levitating", artist="Dua Lipa")


class LoudStream:
    samplerate = 1000

    def read(self):
        time.sleep(0.001)
        return np.full(1000, 0.2, dtype=np.float32)  # one second of audio per read

    def close(self):
        pass


class FakeBackend:
    def __init__(self):
        self.opened = None

    def sources(self):
        return [AudioSource(DEFAULT_DESKTOP, "Desktop audio (default output)", "desktop"),
                AudioSource("mon1", "Monitor of Speakers", "desktop")]

    def open(self, source_id):
        self.opened = source_id
        return LoudStream()


class FakeService:
    def __init__(self, track):
        self.track = track

    async def identify(self, wav, final):
        return self.track

    async def similar(self, track, limit=10):
        return [SIMILAR]


def test_sources_lists_ids_and_names():
    out = io.StringIO()
    assert run(["sources"], backend=FakeBackend(), out=out) == 0
    assert "mon1" in out.getvalue() and "Monitor of Speakers" in out.getvalue()


def test_identify_prints_song_and_similar_songs():
    out = io.StringIO()
    backend = FakeBackend()
    code = run(["identify"], backend=backend, service=FakeService(SONG), out=out)
    text = out.getvalue()
    assert code == 0
    assert backend.opened == DEFAULT_DESKTOP
    assert "Blinding Lights — The Weeknd" in text
    assert "Levitating — Dua Lipa" in text


def test_identify_mic_shortcut_and_no_match_exit_code():
    backend = FakeBackend()
    code = run(["identify", "--source", "mic"], backend=backend, service=FakeService(None), out=io.StringIO())
    assert backend.opened == DEFAULT_MIC
    assert code == 1
