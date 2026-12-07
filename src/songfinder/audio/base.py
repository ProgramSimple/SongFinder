"""Platform-independent audio pieces: sources, capture streams, buffering and WAV encoding."""

from __future__ import annotations

import io
import logging
import threading
import wave
from dataclasses import dataclass
from typing import Callable, Protocol

import numpy as np

log = logging.getLogger(__name__)

DEFAULT_DESKTOP = "default-desktop"
DEFAULT_MIC = "default-mic"
SILENCE_RMS = 0.002  # about -54 dBFS: quieter than this is treated as "nothing playing"


@dataclass(frozen=True)
class AudioSource:
    id: str
    name: str
    kind: str  # "desktop" (what the speakers play) or "mic"


class CaptureStream(Protocol):
    samplerate: int

    def read(self) -> np.ndarray:
        """Block for a short moment (~50 ms) and return mono float32 samples."""
        ...

    def close(self) -> None:
        ...


class AudioBackend(Protocol):
    def sources(self) -> list[AudioSource]:
        ...

    def open(self, source_id: str) -> CaptureStream:
        ...


def to_mono(frames: np.ndarray) -> np.ndarray:
    frames = np.asarray(frames, dtype=np.float32)
    if frames.ndim == 2:
        return frames.mean(axis=1, dtype=np.float32)
    return frames


def rms(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))


def is_silent(samples: np.ndarray, threshold: float = SILENCE_RMS) -> bool:
    return rms(samples) < threshold


def to_wav_bytes(samples: np.ndarray, samplerate: int) -> bytes:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(samplerate)
        wav.writeframes(pcm.tobytes())
    return out.getvalue()


class AudioBuffer:
    """Thread-safe buffer holding the newest `max_seconds` of mono audio."""

    def __init__(self, samplerate: int, max_seconds: float) -> None:
        self.samplerate = samplerate
        self._max = int(samplerate * max_seconds)
        self._data = np.zeros(0, dtype=np.float32)
        self._received = 0
        self._lock = threading.Lock()

    def append(self, chunk: np.ndarray) -> None:
        with self._lock:
            self._data = np.concatenate([self._data, chunk.astype(np.float32, copy=False)])[-self._max :]
            self._received += len(chunk)

    def snapshot(self) -> np.ndarray:
        with self._lock:
            return self._data.copy()

    @property
    def received_seconds(self) -> float:
        with self._lock:
            return self._received / self.samplerate


class Recorder:
    """Reads a capture stream on a background thread into an AudioBuffer."""

    def __init__(
        self,
        open_stream: Callable[[], CaptureStream],
        on_level: Callable[[float], None] | None = None,
        max_seconds: float = 20.0,
    ) -> None:
        self._open_stream = open_stream
        self._on_level = on_level
        self._max_seconds = max_seconds
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, name="songfinder-capture", daemon=True)
        self.buffer = AudioBuffer(samplerate=1, max_seconds=0)
        self.samplerate = 0
        self.error: Exception | None = None

    def start(self) -> None:
        self._thread.start()

    def wait_ready(self, timeout: float | None = None) -> bool:
        """Wait until the stream is open (or failed to open; see `error`)."""
        return self._ready.wait(timeout)

    def stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=3)

    def _run(self) -> None:
        try:
            stream = self._open_stream()
        except Exception as exc:
            log.exception("could not open audio source")
            self.error = exc
            self._ready.set()
            return
        try:
            self.samplerate = int(stream.samplerate)
            self.buffer = AudioBuffer(self.samplerate, self._max_seconds)
            self._ready.set()
            while not self._stop.is_set():
                chunk = stream.read()
                if chunk.size:
                    self.buffer.append(chunk)
                    if self._on_level:
                        self._on_level(rms(chunk))
        except Exception as exc:
            log.exception("audio capture stopped")
            self.error = exc
        finally:
            self._ready.set()
            stream.close()
