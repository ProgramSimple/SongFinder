"""Audio capture: picks the right backend for the operating system."""

from __future__ import annotations

import sys

from .base import DEFAULT_DESKTOP, DEFAULT_MIC, AudioBackend, AudioSource, Recorder  # noqa: F401


def get_backend() -> AudioBackend:
    if sys.platform.startswith("linux"):
        from .linux import LinuxBackend

        return LinuxBackend()
    if sys.platform == "win32":
        from .windows import WindowsBackend

        return WindowsBackend()
    raise RuntimeError(f"Audio capture is not supported on {sys.platform} yet")
