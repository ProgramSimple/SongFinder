import io
import threading
import time
import wave

import numpy as np

from songfinder.audio.base import AudioBuffer, Recorder, is_silent, rms, to_mono, to_wav_bytes


def test_to_mono_averages_channels():
    stereo = np.array([[1.0, 0.0], [0.5, 0.5]], dtype=np.float32)
    assert np.allclose(to_mono(stereo), [0.5, 0.5])


def test_to_mono_keeps_mono_input():
    mono = np.array([0.1, 0.2], dtype=np.float32)
    assert np.allclose(to_mono(mono), mono)


def test_rms_of_full_scale_square_wave_is_one():
    assert rms(np.array([1.0, -1.0, 1.0, -1.0], dtype=np.float32)) == 1.0


def test_rms_of_empty_is_zero():
    assert rms(np.array([], dtype=np.float32)) == 0.0


def test_is_silent():
    assert is_silent(np.zeros(1000, dtype=np.float32))
    assert not is_silent(np.full(1000, 0.1, dtype=np.float32))


def test_to_wav_bytes_writes_16bit_mono_pcm_at_given_rate():
    samples = np.array([0.0, 0.5, -0.5, 2.0], dtype=np.float32)
    with wave.open(io.BytesIO(to_wav_bytes(samples, 44100))) as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 44100
        frames = np.frombuffer(wav.readframes(4), dtype="<i2")
    assert list(frames) == [0, 16383, -16383, 32767]  # out-of-range values are clipped


def test_audio_buffer_keeps_only_the_newest_seconds():
    buf = AudioBuffer(samplerate=10, max_seconds=1.0)
    buf.append(np.arange(8, dtype=np.float32))
    buf.append(np.arange(8, 16, dtype=np.float32))
    assert list(buf.snapshot()) == list(range(6, 16))


def test_audio_buffer_duration_counts_all_received_audio():
    buf = AudioBuffer(samplerate=10, max_seconds=1.0)
    buf.append(np.zeros(25, dtype=np.float32))
    assert buf.received_seconds == 2.5


class FakeStream:
    samplerate = 1000

    def __init__(self):
        self.closed = False

    def read(self):
        time.sleep(0.005)
        return np.full(50, 0.25, dtype=np.float32)

    def close(self):
        self.closed = True


def test_recorder_fills_buffer_reports_levels_and_closes_stream():
    stream = FakeStream()
    levels = []
    got_audio = threading.Event()

    def on_level(level):
        levels.append(level)
        got_audio.set()

    recorder = Recorder(lambda: stream, on_level=on_level, max_seconds=5)
    recorder.start()
    assert got_audio.wait(2)
    time.sleep(0.05)
    recorder.stop()
    assert stream.closed
    assert recorder.samplerate == 1000
    assert recorder.buffer.received_seconds > 0
    assert abs(levels[0] - 0.25) < 1e-6


def test_recorder_reports_stream_open_errors():
    def broken():
        raise RuntimeError("no such device")

    recorder = Recorder(broken)
    recorder.start()
    recorder.wait_ready(2)
    assert "no such device" in str(recorder.error)
    recorder.stop()
