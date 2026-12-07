"""Windows capture through WASAPI, using PyAudioWPatch.

"Desktop audio" is the WASAPI *loopback* of the default output device — what Windows is
playing through the speakers or headphones, as OBS Studio's "Desktop Audio" captures it.
"""

from __future__ import annotations

import queue
from typing import Any

import numpy as np

from .base import DEFAULT_DESKTOP, DEFAULT_MIC, AudioSource, to_mono

BLOCK_SECONDS = 0.05


class WindowsStream:
    def __init__(self, pa_module: Any, pa: Any, device: dict, idle_seconds: float) -> None:
        self._pa = pa
        self._channels = max(1, int(device["maxInputChannels"]))
        self.samplerate = int(device["defaultSampleRate"])
        self._idle = idle_seconds
        self._queue: queue.Queue[np.ndarray] = queue.Queue()
        self._continue = pa_module.paContinue
        self._stream = pa.open(
            format=pa_module.paInt16,
            channels=self._channels,
            rate=self.samplerate,
            input=True,
            input_device_index=int(device["index"]),
            frames_per_buffer=int(self.samplerate * BLOCK_SECONDS),
            stream_callback=self._callback,
        )

    def _callback(self, in_data, frame_count, time_info, status):
        frames = np.frombuffer(in_data, dtype="<i2").reshape(-1, self._channels) / 32768.0
        self._queue.put(to_mono(frames))
        return (None, self._continue)

    def read(self) -> np.ndarray:
        try:
            return self._queue.get(timeout=self._idle)
        except queue.Empty:
            # WASAPI loopback delivers no data at all while nothing is playing; that is silence.
            return np.zeros(int(self.samplerate * self._idle), dtype=np.float32)

    def close(self) -> None:
        try:
            self._stream.stop_stream()
            self._stream.close()
        finally:
            self._pa.terminate()


class WindowsBackend:
    def __init__(self, pyaudio_module: Any = None, idle_seconds: float = 0.25) -> None:
        if pyaudio_module is None:
            import pyaudiowpatch as pyaudio_module
        self._mod = pyaudio_module
        self._idle = idle_seconds

    def _devices(self, pa: Any) -> tuple[dict, list[dict]]:
        wasapi = pa.get_host_api_info_by_type(self._mod.paWASAPI)
        devices = [pa.get_device_info_by_index(i) for i in range(pa.get_device_count())]
        return wasapi, [d for d in devices if d["hostApi"] == wasapi["index"]]

    def sources(self) -> list[AudioSource]:
        pa = self._mod.PyAudio()
        try:
            _, devices = self._devices(pa)
            found = [
                AudioSource(DEFAULT_DESKTOP, "Desktop audio (default output)", "desktop"),
                AudioSource(DEFAULT_MIC, "Microphone (default)", "mic"),
            ]
            for d in devices:
                if d.get("isLoopbackDevice"):
                    found.append(AudioSource(str(d["index"]), d["name"], "desktop"))
            for d in devices:
                if d["maxInputChannels"] > 0 and not d.get("isLoopbackDevice"):
                    found.append(AudioSource(str(d["index"]), d["name"], "mic"))
            return found
        finally:
            pa.terminate()

    def _resolve(self, pa: Any, source_id: str) -> dict:
        wasapi, _ = self._devices(pa)
        if source_id == DEFAULT_DESKTOP:
            speakers = pa.get_device_info_by_index(wasapi["defaultOutputDevice"])
            if speakers.get("isLoopbackDevice"):
                return speakers
            for loopback in pa.get_loopback_device_info_generator():
                if speakers["name"] in loopback["name"]:
                    return loopback
            raise RuntimeError("No loopback device found for the default speakers")
        if source_id == DEFAULT_MIC:
            if wasapi["defaultInputDevice"] < 0:
                raise RuntimeError("No microphone found")
            return pa.get_device_info_by_index(wasapi["defaultInputDevice"])
        return pa.get_device_info_by_index(int(source_id))

    def open(self, source_id: str) -> WindowsStream:
        pa = self._mod.PyAudio()
        try:
            return WindowsStream(self._mod, pa, self._resolve(pa, source_id), self._idle)
        except Exception:
            pa.terminate()
            raise
