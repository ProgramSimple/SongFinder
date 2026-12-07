import time
from datetime import datetime

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication, QSettings, Qt

from songfinder.audio.base import DEFAULT_DESKTOP, AudioSource
from songfinder.controller import Controller, format_found_at, level_from_rms, track_to_map
from songfinder.history import HistoryStore
from songfinder.qt_models import TrackListModel
from songfinder.recognition.models import Track
from songfinder.settings import Settings

SONG = Track(title="Blinding Lights", artist="The Weeknd", album="After Hours", year="2019", genre="Pop",
             cover_url="https://img/c.jpg", source="shazam")
SIMILAR = Track(title="Levitating", artist="Dua Lipa")


def wait_until(condition, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        QCoreApplication.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return False


class LoudStream:
    samplerate = 1000

    def read(self):
        time.sleep(0.002)
        return np.full(1000, 0.2, dtype=np.float32)

    def close(self):
        pass


class FakeBackend:
    def sources(self):
        return [AudioSource(DEFAULT_DESKTOP, "Desktop audio (default output)", "desktop")]

    def open(self, source_id):
        return LoudStream()


class FakeService:
    def __init__(self, track):
        self.track = track
        self.identify_calls = 0

    async def identify(self, wav, final):
        self.identify_calls += 1
        return self.track

    async def similar(self, track, limit=10):
        return [SIMILAR]


@pytest.fixture
def make_controller(qapp, tmp_path):
    def _make(track=SONG, **kwargs):
        service = FakeService(track)
        settings = Settings(QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
        controller = Controller(
            settings, HistoryStore(tmp_path / "h.json"),
            backend_factory=FakeBackend, service_factory=lambda token: service, **kwargs,
        )
        made.append(controller)
        return controller, service

    made = []
    yield _make
    for controller in made:
        controller.shutdown()


def test_track_to_map_has_display_fields():
    data = track_to_map(SONG)
    assert data["title"] == "Blinding Lights"
    assert data["details"] == "After Hours · 2019 · Pop"
    assert data["coverUrl"] == "https://img/c.jpg"
    assert data["links"]["youtube"].startswith("https://www.youtube.com/")


def test_format_found_at():
    now = datetime(2026, 12, 7, 18, 0)
    assert format_found_at(datetime(2026, 12, 7, 14, 3), now) == "Today, 14:03"
    assert format_found_at(datetime(2026, 12, 6, 9, 5), now) == "Yesterday, 09:05"
    assert format_found_at(datetime(2026, 11, 2, 20, 0), now) == "2 Nov 2026, 20:00"


def test_level_from_rms_maps_decibels_to_unit_range():
    assert level_from_rms(0.0) == 0.0
    assert level_from_rms(1.0) == 1.0
    assert 0.5 < level_from_rms(0.1) < 0.7


def test_track_list_model_exposes_roles(qapp):
    model = TrackListModel()
    model.set_items([track_to_map(SONG)])
    roles = {bytes(v).decode(): k for k, v in model.roleNames().items()}
    index = model.index(0, 0)
    assert model.rowCount() == 1
    assert model.data(index, roles["title"]) == "Blinding Lights"
    assert model.data(index, roles["artist"]) == "The Weeknd"


def test_listen_finds_song_records_history_and_loads_similar(make_controller):
    controller, _ = make_controller()
    controller.listen()
    assert controller.phase in ("listening", "searching")
    assert wait_until(lambda: controller.phase == "idle" and controller.similarModel.rowCount() == 1)
    assert controller.track["title"] == "Blinding Lights"
    assert controller.historyModel.rowCount() == 1
    assert not controller.statusIsError


def test_listen_without_match_reports_it(make_controller):
    controller, _ = make_controller(track=None)
    controller.listen()
    assert wait_until(lambda: controller.phase == "idle")
    assert controller.track == {}
    assert "No match" in controller.statusText


def test_auto_mode_listens_again(make_controller):
    controller, service = make_controller(auto_delay_ms=10)
    controller.autoMode = True
    assert wait_until(lambda: service.identify_calls >= 2)
    controller.cancel()
    assert controller.autoMode is False


def test_show_history_item_displays_it_and_loads_similar(make_controller):
    controller, _ = make_controller()
    controller.listen()
    assert wait_until(lambda: controller.phase == "idle" and controller.similarModel.rowCount() == 1)
    controller.similarModel.set_items([])
    controller.showHistoryItem(0)
    assert controller.track["title"] == "Blinding Lights"
    assert wait_until(lambda: controller.similarModel.rowCount() == 1)


def test_sources_and_settings_round_trip(make_controller):
    controller, _ = make_controller()
    assert controller.sources[0]["id"] == DEFAULT_DESKTOP
    controller.theme = "dark"
    controller.auddToken = " key "
    assert (controller.theme, controller.auddToken) == ("dark", "key")


QUIT_DURING_SLOW_LOOKUP = r'''
import asyncio, sys, tempfile, time
from pathlib import Path
import numpy as np
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QGuiApplication
from songfinder.audio.base import AudioSource, DEFAULT_DESKTOP
from songfinder.controller import Controller
from songfinder.history import HistoryStore
from songfinder.recognition.models import Track
from songfinder.settings import Settings

class Stream:
    samplerate = 1000
    def read(self):
        time.sleep(0.002)
        return np.full(1000, 0.2, dtype=np.float32)
    def close(self):
        pass

class Backend:
    def sources(self):
        return [AudioSource(DEFAULT_DESKTOP, "Desktop", "desktop")]
    def open(self, source_id):
        return Stream()

class SlowService:
    async def identify(self, wav, final):
        return Track(title="Song", artist="Artist")
    async def similar(self, track, limit=10):
        await asyncio.sleep(30)  # a lookup hanging on a slow network
        return []

app = QGuiApplication(sys.argv)
tmp = Path(tempfile.mkdtemp())
c = Controller(Settings(QSettings(str(tmp / "s.ini"), QSettings.Format.IniFormat)), HistoryStore(tmp / "h.json"),
               backend_factory=Backend, service_factory=lambda token: SlowService())
app.aboutToQuit.connect(c.shutdown)
c.listen()

def quit_when_found():
    if c.hasTrack:
        app.quit()
    else:
        QTimer.singleShot(20, quit_when_found)

QTimer.singleShot(20, quit_when_found)
app.exec()
del c
print("clean exit")
'''


def test_quitting_during_a_slow_similar_lookup_exits_cleanly(tmp_path):
    import os
    import subprocess
    import sys

    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    proc = subprocess.run([sys.executable, "-c", QUIT_DURING_SLOW_LOOKUP], env=env,
                          capture_output=True, text=True, timeout=25)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "clean exit" in proc.stdout


class BrokenSourcesBackend(FakeBackend):
    def sources(self):
        raise OSError("audio service is not running")


def test_failing_device_list_shows_an_error_instead_of_crashing(qapp, tmp_path):
    settings = Settings(QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
    controller = Controller(settings, HistoryStore(tmp_path / "h.json"),
                            backend_factory=BrokenSourcesBackend, service_factory=lambda token: FakeService(SONG))
    assert controller.sources == []
    assert controller.statusIsError
    assert "audio service is not running" in controller.statusText
