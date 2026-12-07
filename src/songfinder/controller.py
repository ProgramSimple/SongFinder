"""The bridge between the QML interface and the listening/recognition code."""

from __future__ import annotations

import asyncio
import logging
import math
import threading
from datetime import datetime, timedelta
from typing import Any, Callable

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

from .audio.base import Recorder
from .history import HistoryStore
from .qt_models import TrackListModel
from .recognition.models import Track
from .recognition.session import ListenResult, listen_and_identify
from .settings import Settings

log = logging.getLogger(__name__)

AUTO_DELAY_MS = 20_000  # auto mode: pause between listens after a song was found

STATUS_TEXT = {
    "match": "",
    "no_match": "No match. Try again while the song is louder or at a different part.",
    "silent": "Nothing is playing. Start some music, then press Listen.",
    "cancelled": "",
}


def track_to_map(track: Track) -> dict[str, Any]:
    return {
        "title": track.title,
        "artist": track.artist,
        "album": track.album,
        "year": track.year,
        "genre": track.genre,
        "details": " · ".join(x for x in (track.album, track.year, track.genre) if x),
        "coverUrl": track.cover_url,
        "links": dict(track.links),
        "source": track.source,
    }


def format_found_at(when: datetime, now: datetime) -> str:
    if when.date() == now.date():
        return f"Today, {when:%H:%M}"
    if when.date() == (now - timedelta(days=1)).date():
        return f"Yesterday, {when:%H:%M}"
    return f"{when.day} {when:%b %Y, %H:%M}"


def level_from_rms(value: float) -> float:
    """Map loudness to 0..1 on a decibel scale (-50 dBFS → 0, 0 dBFS → 1) for the level ring."""
    if value <= 0:
        return 0.0
    return max(0.0, min(1.0, (20 * math.log10(value) + 50) / 50))


class _Signals(QObject):
    """Carries results from the background threads to the GUI thread (signals are queued across threads)."""

    progress = Signal(str, float)
    level = Signal(float)
    listenDone = Signal(object)
    similarDone = Signal(object, object)


def _emit(signal: Any, *args: Any) -> None:
    try:
        signal.emit(*args)
    except RuntimeError:  # the window was closed and the receiver is gone
        pass


def _listen_thread(open_stream: Callable[[], Any], service: Any, signals: _Signals, cancel: threading.Event) -> None:
    recorder = Recorder(open_stream, on_level=signals.level.emit)
    recorder.start()
    try:
        result = asyncio.run(
            listen_and_identify(
                recorder,
                service,
                on_progress=lambda phase, seconds: _emit(signals.progress, phase, seconds),
                is_cancelled=cancel.is_set,
            )
        )
    except Exception as exc:
        log.exception("listening failed")
        result = ListenResult("error", message=str(exc))
    finally:
        recorder.stop()
    _emit(signals.listenDone, result)


def _similar_thread(service: Any, track: Track, signals: _Signals) -> None:
    try:
        tracks = asyncio.run(service.similar(track))
    except Exception:
        log.exception("similar songs failed")
        tracks = []
    _emit(signals.similarDone, track, tracks)


class Controller(QObject):
    phaseChanged = Signal()
    statusChanged = Signal()
    levelChanged = Signal()
    secondsChanged = Signal()
    trackChanged = Signal()
    similarLoadingChanged = Signal()
    sourcesChanged = Signal()
    settingsChanged = Signal()

    def __init__(
        self,
        settings: Settings,
        history: HistoryStore,
        backend_factory: Callable[[], Any] | None = None,
        service_factory: Callable[[str], Any] | None = None,
        auto_delay_ms: int = AUTO_DELAY_MS,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        if backend_factory is None:
            from .audio import get_backend as backend_factory
        if service_factory is None:
            from .recognition.service import build_service as service_factory
        self._settings = settings
        self._history = history
        self._backend_factory = backend_factory
        self._service_factory = service_factory
        self._backend: Any = None

        self._phase = "idle"
        self._status = ""
        self._status_error = False
        self._level = 0.0
        self._seconds = 0.0
        self._track: Track | None = None
        self._similar_loading = False
        self._sources: list[dict[str, str]] = []

        self._similar_model = TrackListModel(self)
        self._history_model = TrackListModel(self)
        # Background work runs on daemon threads, so quitting never waits on a slow network.
        self._listen_thread: threading.Thread | None = None
        self._listen_cancel = threading.Event()
        self._signals = _Signals(self)
        self._signals.progress.connect(self._on_progress)
        self._signals.level.connect(self._on_level)
        self._signals.listenDone.connect(self._on_done)
        self._signals.similarDone.connect(self._on_similar)

        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_delay_ms = auto_delay_ms
        self._auto_timer.timeout.connect(self.listen)

        self._refresh_history()
        self.refreshSources()

    # ---- read-only state for QML ----

    def _get_phase(self) -> str:
        return self._phase

    phase = Property(str, _get_phase, notify=phaseChanged)  # "idle", "listening" or "searching"

    def _get_status(self) -> str:
        return self._status

    statusText = Property(str, _get_status, notify=statusChanged)

    def _get_status_error(self) -> bool:
        return self._status_error

    statusIsError = Property(bool, _get_status_error, notify=statusChanged)

    def _get_level(self) -> float:
        return self._level

    level = Property(float, _get_level, notify=levelChanged)

    def _get_seconds(self) -> float:
        return self._seconds

    seconds = Property(float, _get_seconds, notify=secondsChanged)

    def _get_track(self) -> dict[str, Any]:
        return track_to_map(self._track) if self._track else {}

    track = Property("QVariantMap", _get_track, notify=trackChanged)

    def _get_has_track(self) -> bool:
        return self._track is not None

    hasTrack = Property(bool, _get_has_track, notify=trackChanged)

    def _get_similar_loading(self) -> bool:
        return self._similar_loading

    similarLoading = Property(bool, _get_similar_loading, notify=similarLoadingChanged)

    def _get_similar_model(self) -> QObject:
        return self._similar_model

    similarModel = Property(QObject, _get_similar_model, constant=True)

    def _get_history_model(self) -> QObject:
        return self._history_model

    historyModel = Property(QObject, _get_history_model, constant=True)

    def _get_sources(self) -> list[dict[str, str]]:
        return self._sources

    sources = Property("QVariantList", _get_sources, notify=sourcesChanged)

    # ---- settings ----

    def _get_source_id(self) -> str:
        return self._settings.source_id

    def _set_source_id(self, value: str) -> None:
        if value and value != self._settings.source_id:
            self._settings.source_id = value
            self.settingsChanged.emit()

    sourceId = Property(str, _get_source_id, _set_source_id, notify=settingsChanged)

    def _get_theme(self) -> str:
        return self._settings.theme

    def _set_theme(self, value: str) -> None:
        if value != self._settings.theme:
            self._settings.theme = value
            self.settingsChanged.emit()

    theme = Property(str, _get_theme, _set_theme, notify=settingsChanged)

    def _get_audd_token(self) -> str:
        return self._settings.audd_token

    def _set_audd_token(self, value: str) -> None:
        if value.strip() != self._settings.audd_token:
            self._settings.audd_token = value
            self.settingsChanged.emit()

    auddToken = Property(str, _get_audd_token, _set_audd_token, notify=settingsChanged)

    def _get_auto_mode(self) -> bool:
        return self._settings.auto_mode

    def _set_auto_mode(self, value: bool) -> None:
        if value == self._settings.auto_mode:
            return
        self._settings.auto_mode = value
        self.settingsChanged.emit()
        if value and self._listen_thread is None:
            self.listen()
        elif not value:
            self._auto_timer.stop()

    autoMode = Property(bool, _get_auto_mode, _set_auto_mode, notify=settingsChanged)

    # ---- actions ----

    @Slot()
    def refreshSources(self) -> None:
        backend = self._get_backend()
        sources = []
        if backend is not None:
            try:
                sources = backend.sources()
            except Exception as exc:  # e.g. no audio devices, or the system audio service is off
                log.exception("could not list audio sources")
                self._set_status(f"Could not list audio devices: {exc}", error=True)
        self._sources = [{"id": s.id, "name": s.name, "kind": s.kind} for s in sources]
        self.sourcesChanged.emit()

    @Slot()
    def toggleListen(self) -> None:
        if self._listen_thread is None:
            self.listen()
        else:
            self.cancel()

    @Slot()
    def listen(self) -> None:
        if self._listen_thread is not None:
            return
        self._auto_timer.stop()
        backend = self._get_backend()
        if backend is None:
            return
        source_id = self._settings.source_id
        self._listen_cancel = threading.Event()
        self._listen_thread = threading.Thread(
            target=_listen_thread,
            args=(
                lambda: backend.open(source_id),
                self._service_factory(self._settings.audd_token),
                self._signals,
                self._listen_cancel,
            ),
            name="songfinder-listen",
            daemon=True,
        )
        self._set_seconds(0.0)
        self._set_status("")
        self._set_phase("listening")
        self._listen_thread.start()

    @Slot()
    def cancel(self) -> None:
        """Stop listening. Stopping also switches auto mode off."""
        self._auto_timer.stop()
        if self._settings.auto_mode:
            self._settings.auto_mode = False
            self.settingsChanged.emit()
        self._listen_cancel.set()

    @Slot(int)
    def showHistoryItem(self, row: int) -> None:
        entries = self._history.entries()
        if 0 <= row < len(entries):
            self._show_track(entries[row].track)

    @Slot(int)
    def removeHistoryItem(self, row: int) -> None:
        if 0 <= row < len(self._history.entries()):
            self._history.remove(row)
            self._refresh_history()

    @Slot()
    def clearHistory(self) -> None:
        self._history.clear()
        self._refresh_history()

    @Slot(str)
    def copyToClipboard(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)

    @Slot()
    def shutdown(self) -> None:
        """Ask the listen thread to stop and close the audio device before the application quits.

        Daemon threads still waiting on the network are left behind; they end with the process.
        """
        self._auto_timer.stop()
        self._listen_cancel.set()
        if self._listen_thread is not None:
            self._listen_thread.join(timeout=2)

    # ---- internals ----

    def _get_backend(self) -> Any:
        if self._backend is None:
            try:
                self._backend = self._backend_factory()
            except Exception as exc:
                log.exception("audio backend unavailable")
                self._set_status(f"Audio capture is unavailable: {exc}", error=True)
        return self._backend

    def _on_progress(self, phase: str, seconds: float) -> None:
        self._set_phase(phase)
        self._set_seconds(seconds)

    def _on_level(self, rms_value: float) -> None:
        value = level_from_rms(rms_value)
        if abs(value - self._level) > 0.01:
            self._level = value
            self.levelChanged.emit()

    def _on_done(self, result: ListenResult) -> None:
        self._listen_thread = None
        self._level = 0.0
        self.levelChanged.emit()
        self._set_phase("idle")

        if result.status == "match" and result.track is not None:
            self._history.add(result.track)
            self._refresh_history()
            self._show_track(result.track)
            self._set_status("")
        elif result.status == "error":
            self._set_status(result.message, error=True)
        else:
            self._set_status(STATUS_TEXT.get(result.status, result.message))

        if self._settings.auto_mode and result.status != "cancelled":
            delay = self._auto_delay_ms if result.status == "match" else max(1, self._auto_delay_ms // 4)
            self._auto_timer.start(delay)
            if result.status != "error":
                self._set_status("Auto mode: listening again in a moment…")

    def _show_track(self, track: Track) -> None:
        same_song = self._track is not None and self._track.identity == track.identity
        self._track = track
        self.trackChanged.emit()
        if same_song and self._similar_model.rowCount() > 0:
            return
        self._similar_model.set_items([])
        self._set_similar_loading(True)
        threading.Thread(
            target=_similar_thread,
            args=(self._service_factory(self._settings.audd_token), track, self._signals),
            name="songfinder-similar",
            daemon=True,
        ).start()

    def _on_similar(self, track: Track, tracks: list[Track]) -> None:
        if self._track is not None and self._track.identity == track.identity:
            self._similar_model.set_items([track_to_map(t) for t in tracks])
            self._set_similar_loading(False)

    def _refresh_history(self) -> None:
        now = datetime.now()
        items = []
        for entry in self._history.entries():
            data = track_to_map(entry.track)
            data["foundAt"] = format_found_at(entry.found_at, now)
            items.append(data)
        self._history_model.set_items(items)

    def _set_phase(self, value: str) -> None:
        if value != self._phase:
            self._phase = value
            self.phaseChanged.emit()

    def _set_status(self, text: str, error: bool = False) -> None:
        if (text, error) != (self._status, self._status_error):
            self._status, self._status_error = text, error
            self.statusChanged.emit()

    def _set_seconds(self, value: float) -> None:
        if abs(value - self._seconds) >= 0.1 or value == 0:
            self._seconds = value
            self.secondsChanged.emit()

    def _set_similar_loading(self, value: bool) -> None:
        if value != self._similar_loading:
            self._similar_loading = value
            self.similarLoadingChanged.emit()
