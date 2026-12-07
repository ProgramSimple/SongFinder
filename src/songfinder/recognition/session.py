"""One "Listen" press: wait for audio, try to identify it at a few checkpoints, stop at the first match."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from ..audio.base import is_silent, to_wav_bytes
from .base import RecognitionError
from .models import Track

CHECKPOINTS = (4.0, 8.0, 12.0)  # seconds of audio at which a lookup is tried
POLL_SECONDS = 0.1
STALL_SECONDS = 5.0  # no new audio for this long means the device stopped working


@dataclass
class ListenResult:
    status: str  # "match", "no_match", "silent", "error" or "cancelled"
    track: Track | None = None
    message: str = ""


async def listen_and_identify(
    recorder: Any,
    service: Any,
    checkpoints: tuple[float, ...] = CHECKPOINTS,
    on_progress: Callable[[str, float], None] | None = None,
    is_cancelled: Callable[[], bool] = lambda: False,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    clock: Callable[[], float] = time.monotonic,
    stall_seconds: float = STALL_SECONDS,
) -> ListenResult:
    """`recorder` must already be started. Progress phases: "listening" (with seconds) and "searching"."""

    def progress(phase: str, seconds: float) -> None:
        if on_progress:
            on_progress(phase, seconds)

    last = len(checkpoints) - 1
    last_received, last_change = -1.0, clock()
    for index, checkpoint in enumerate(checkpoints):
        while recorder.buffer.received_seconds < checkpoint:
            if is_cancelled():
                return ListenResult("cancelled")
            if recorder.error is not None:
                return ListenResult("error", message=f"Audio capture failed: {recorder.error}")
            received = recorder.buffer.received_seconds
            if received != last_received:
                last_received, last_change = received, clock()
            elif clock() - last_change >= stall_seconds:
                return ListenResult("error", message="The audio device stopped sending audio. Check the audio source in Settings.")
            progress("listening", recorder.buffer.received_seconds)
            await sleep(POLL_SECONDS)

        if is_cancelled():
            return ListenResult("cancelled")
        audio = recorder.buffer.snapshot()
        if is_silent(audio):
            if index == last:
                return ListenResult("silent", message="No audio is playing.")
            continue

        progress("searching", recorder.buffer.received_seconds)
        try:
            track = await service.identify(to_wav_bytes(audio, recorder.samplerate), final=index == last)
        except RecognitionError as exc:
            return ListenResult("error", message=str(exc))
        if track is not None:
            return ListenResult("match", track)
    return ListenResult("no_match", message="No match found.")
