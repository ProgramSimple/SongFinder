"""Linux capture through the PulseAudio API (also served by PipeWire on Fedora/Ubuntu/Debian).

"Desktop audio" is the *monitor* source of the current default output device — the same
source OBS Studio records as "Desktop Audio".
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .base import DEFAULT_DESKTOP, DEFAULT_MIC, AudioSource, to_mono

SAMPLERATE = 48000
BLOCK = 2400  # 50 ms


class LinuxStream:
    def __init__(self, device: Any) -> None:
        self.samplerate = SAMPLERATE
        self._recording = device.recorder(samplerate=SAMPLERATE, blocksize=BLOCK)
        self._recording.__enter__()

    def read(self) -> np.ndarray:
        return to_mono(self._recording.record(numframes=BLOCK))

    def close(self) -> None:
        self._recording.__exit__(None, None, None)


class LinuxBackend:
    def __init__(self, soundcard_module: Any = None) -> None:
        if soundcard_module is None:
            import soundcard as soundcard_module  # connects to the sound server on import
        self._sc = soundcard_module

    def sources(self) -> list[AudioSource]:
        found = [
            AudioSource(DEFAULT_DESKTOP, "Desktop audio (default output)", "desktop"),
            AudioSource(DEFAULT_MIC, "Microphone (default)", "mic"),
        ]
        for device in self._sc.all_microphones(include_loopback=True):
            found.append(AudioSource(device.id, device.name, "desktop" if device.isloopback else "mic"))
        return found

    def open(self, source_id: str) -> LinuxStream:
        if source_id == DEFAULT_DESKTOP:
            source_id = f"{self._sc.default_speaker().id}.monitor"
        elif source_id == DEFAULT_MIC:
            source_id = self._sc.default_microphone().id
        return LinuxStream(self._sc.get_microphone(source_id, include_loopback=True))
