import numpy as np

from songfinder.audio.base import DEFAULT_DESKTOP, DEFAULT_MIC
from songfinder.audio.linux import LinuxBackend
from songfinder.audio.windows import WindowsBackend


# ---------- Linux (soundcard / PulseAudio / PipeWire) ----------

class FakeDevice:
    def __init__(self, id, name, isloopback=False):
        self.id, self.name, self.isloopback = id, name, isloopback
        self.recorder_args = None

    def recorder(self, samplerate, channels=None, blocksize=None):
        self.recorder_args = (samplerate, blocksize)
        return FakeRecording()


class FakeRecording:
    entered = exited = False

    def __enter__(self):
        FakeRecording.entered = True
        return self

    def __exit__(self, *exc):
        FakeRecording.exited = True

    def record(self, numframes):
        return np.full((numframes, 2), 0.5, dtype=np.float32)


class FakeSoundcard:
    def __init__(self):
        self.speaker = FakeDevice("alsa_output.usb-JBL.analog-stereo", "JBL")
        self.devices = [
            FakeDevice("alsa_output.usb-JBL.analog-stereo.monitor", "Monitor of JBL", isloopback=True),
            FakeDevice("alsa_input.usb-JBL.mono", "JBL Mono"),
        ]
        self.requested = None

    def default_speaker(self):
        return self.speaker

    def default_microphone(self):
        return self.devices[1]

    def all_microphones(self, include_loopback=False):
        return self.devices

    def get_microphone(self, id, include_loopback=False):
        self.requested = (id, include_loopback)
        return next(d for d in self.devices if d.id == id)


def test_linux_sources_lists_defaults_then_devices_with_kinds():
    sources = LinuxBackend(FakeSoundcard()).sources()
    assert [s.id for s in sources[:2]] == [DEFAULT_DESKTOP, DEFAULT_MIC]
    assert [(s.name, s.kind) for s in sources[2:]] == [("Monitor of JBL", "desktop"), ("JBL Mono", "mic")]


def test_linux_default_desktop_opens_monitor_of_default_speaker():
    sc = FakeSoundcard()
    stream = LinuxBackend(sc).open(DEFAULT_DESKTOP)
    assert sc.requested == ("alsa_output.usb-JBL.analog-stereo.monitor", True)
    chunk = stream.read()
    assert chunk.ndim == 1 and np.allclose(chunk, 0.5)
    assert stream.samplerate == 48000
    stream.close()
    assert FakeRecording.exited


def test_linux_specific_device_is_opened_by_id():
    sc = FakeSoundcard()
    LinuxBackend(sc).open("alsa_input.usb-JBL.mono")
    assert sc.requested == ("alsa_input.usb-JBL.mono", True)


# ---------- Windows (PyAudioWPatch / WASAPI loopback) ----------

SPEAKERS = {"index": 3, "name": "Speakers (Realtek)", "hostApi": 1, "maxInputChannels": 0,
            "maxOutputChannels": 2, "defaultSampleRate": 48000.0, "isLoopbackDevice": False}
LOOPBACK = {"index": 7, "name": "Speakers (Realtek) [Loopback]", "hostApi": 1, "maxInputChannels": 2,
            "maxOutputChannels": 0, "defaultSampleRate": 48000.0, "isLoopbackDevice": True}
MIC = {"index": 5, "name": "Microphone (USB)", "hostApi": 1, "maxInputChannels": 1,
       "maxOutputChannels": 0, "defaultSampleRate": 44100.0, "isLoopbackDevice": False}
MME_MIC = {"index": 0, "name": "Microsoft Sound Mapper", "hostApi": 0, "maxInputChannels": 2,
           "maxOutputChannels": 0, "defaultSampleRate": 44100.0, "isLoopbackDevice": False}


class FakeStreamHandle:
    def __init__(self, callback):
        self.callback = callback
        self.closed = False

    def stop_stream(self):
        pass

    def close(self):
        self.closed = True


class FakePyAudioInstance:
    def __init__(self):
        self.opened = None
        self.terminated = False

    def get_host_api_info_by_type(self, kind):
        return {"index": 1, "defaultOutputDevice": 3, "defaultInputDevice": 5}

    def get_device_count(self):
        return 8

    def get_device_info_by_index(self, index):
        known = {d["index"]: d for d in (SPEAKERS, LOOPBACK, MIC, MME_MIC)}
        unused = {"index": index, "name": f"Other {index}", "hostApi": 2, "maxInputChannels": 0,
                  "maxOutputChannels": 2, "defaultSampleRate": 44100.0, "isLoopbackDevice": False}
        return known.get(index, unused)

    def get_loopback_device_info_generator(self):
        yield LOOPBACK

    def open(self, **kwargs):
        self.opened = kwargs
        self.handle = FakeStreamHandle(kwargs["stream_callback"])
        return self.handle

    def terminate(self):
        self.terminated = True


class FakePyAudioModule:
    paWASAPI = 13
    paInt16 = 8
    paContinue = 0

    def __init__(self):
        self.instance = FakePyAudioInstance()

    def PyAudio(self):
        return self.instance


def test_windows_sources_lists_loopbacks_as_desktop_and_wasapi_inputs_as_mics():
    sources = WindowsBackend(FakePyAudioModule()).sources()
    assert [s.id for s in sources[:2]] == [DEFAULT_DESKTOP, DEFAULT_MIC]
    assert [(s.id, s.kind) for s in sources[2:]] == [("7", "desktop"), ("5", "mic")]


def test_windows_default_desktop_opens_loopback_of_default_speakers():
    module = FakePyAudioModule()
    stream = WindowsBackend(module).open(DEFAULT_DESKTOP)
    opened = module.instance.opened
    assert opened["input_device_index"] == 7
    assert opened["channels"] == 2
    assert opened["rate"] == 48000
    assert stream.samplerate == 48000
    stereo = np.array([[16384, 0], [16384, 16384]], dtype="<i2").tobytes()
    assert opened["stream_callback"](stereo, 2, {}, 0) == (None, module.paContinue)
    assert np.allclose(stream.read(), [0.25, 0.5])
    stream.close()
    assert module.instance.handle.closed and module.instance.terminated


def test_windows_read_returns_silence_when_loopback_delivers_nothing():
    module = FakePyAudioModule()
    stream = WindowsBackend(module, idle_seconds=0.01).open(DEFAULT_DESKTOP)
    chunk = stream.read()
    assert chunk.size == 480 and not chunk.any()  # 10 ms of zeros at 48 kHz
    stream.close()


def test_windows_default_mic_uses_wasapi_default_input():
    module = FakePyAudioModule()
    stream = WindowsBackend(module).open(DEFAULT_MIC)
    assert module.instance.opened["input_device_index"] == 5
    assert stream.samplerate == 44100
    stream.close()
