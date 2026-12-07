import numpy as np

from songfinder.recognition.base import RecognitionError
from songfinder.recognition.models import Track
from songfinder.recognition.session import ListenResult, listen_and_identify

SONG = Track(title="Song", artist="Artist")


class FakeBuffer:
    def __init__(self, loudness):
        self.loudness = loudness
        self.received_seconds = 0.0

    def snapshot(self):
        return np.full(int(self.received_seconds * 100), self.loudness, dtype=np.float32)


class FakeRecorder:
    samplerate = 100

    def __init__(self, loudness=0.2, error=None):
        self.buffer = FakeBuffer(loudness)
        self.error = error

    def wait_ready(self, timeout=None):
        return True


class FakeService:
    def __init__(self, answers):
        self.answers = list(answers)  # one per call: Track, None or an exception
        self.calls = []

    async def identify(self, wav, final):
        self.calls.append((len(wav), final))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def make_sleep(recorder):
    async def fake_sleep(seconds):
        recorder.buffer.received_seconds += seconds  # audio arrives in real time

    return fake_sleep


async def run(recorder, service, **kwargs):
    return await listen_and_identify(recorder, service, sleep=make_sleep(recorder), **kwargs)


async def test_stops_at_first_match():
    rec, svc = FakeRecorder(), FakeService([None, SONG, None])
    result = await run(rec, svc, checkpoints=(4, 8, 12))
    assert result == ListenResult("match", SONG)
    assert len(svc.calls) == 2


async def test_only_last_attempt_is_final():
    rec, svc = FakeRecorder(), FakeService([None, None, None])
    result = await run(rec, svc, checkpoints=(4, 8, 12))
    assert result.status == "no_match"
    assert [final for _, final in svc.calls] == [False, False, True]


async def test_each_attempt_sends_all_audio_so_far():
    rec, svc = FakeRecorder(), FakeService([None, None])
    await run(rec, svc, checkpoints=(4, 8))
    assert svc.calls[1][0] > svc.calls[0][0]


async def test_silence_skips_lookup_and_reports_silent():
    rec, svc = FakeRecorder(loudness=0.0), FakeService([])
    result = await run(rec, svc, checkpoints=(4, 8))
    assert result.status == "silent"
    assert svc.calls == []


async def test_service_error_ends_listen_with_message():
    rec, svc = FakeRecorder(), FakeService([RecognitionError("Shazam: offline")])
    result = await run(rec, svc, checkpoints=(4, 8))
    assert result.status == "error"
    assert "offline" in result.message


async def test_capture_error_is_reported():
    rec = FakeRecorder(error=RuntimeError("device unplugged"))
    result = await run(rec, FakeService([]), checkpoints=(4,))
    assert result.status == "error"
    assert "device unplugged" in result.message


async def test_cancel_stops_before_lookup():
    rec, svc = FakeRecorder(), FakeService([])
    result = await run(rec, svc, checkpoints=(4,), is_cancelled=lambda: True)
    assert result.status == "cancelled"
    assert svc.calls == []


async def test_progress_reports_listening_seconds_then_searching():
    rec, svc = FakeRecorder(), FakeService([SONG])
    events = []
    await run(rec, svc, checkpoints=(1,), on_progress=lambda phase, secs: events.append(phase))
    assert events[0] == "listening"
    assert events[-1] == "searching"


async def test_stalled_audio_device_ends_listen_instead_of_waiting_forever():
    rec, svc = FakeRecorder(), FakeService([])
    now = [0.0]

    async def sleep_without_audio(seconds):
        now[0] += seconds  # time passes, but the device delivers nothing

    result = await listen_and_identify(rec, svc, checkpoints=(4,), sleep=sleep_without_audio,
                                       clock=lambda: now[0], stall_seconds=5)
    assert result.status == "error"
    assert "stopped sending audio" in result.message
    assert 5 <= now[0] < 6
