# PyInstaller spec: builds a one-folder app in <distpath>/songfinder.
# Run from the project root:  pyinstaller --noconfirm packaging/songfinder.spec
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parent
PKG = ROOT / "src" / "songfinder"
ICON = ROOT / "build" / "icons" / ("songfinder.ico" if sys.platform == "win32" else "songfinder.png")

datas = [
    (str(PKG / "qml"), "songfinder/qml"),
    (str(PKG / "assets"), "songfinder/assets"),
]
datas += collect_data_files("certifi")
hiddenimports = ["shazamio", "shazamio_core", "certifi"]

if sys.platform.startswith("linux"):
    datas += collect_data_files("soundcard")  # the PulseAudio C header that soundcard's cffi reads at runtime
    hiddenimports += ["songfinder.audio.linux", "soundcard.pulseaudio"]
elif sys.platform == "win32":
    hiddenimports += ["songfinder.audio.windows", "pyaudiowpatch"]

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT / "src")],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "PySide6.QtWebEngineCore", "PySide6.Qt3DCore", "PySide6.QtCharts"],
)
# Libraries that must come from the user's system, never from the (older) build system. The system's
# graphics driver (Mesa) and desktop plugins load them too, and an older bundled copy that loads first
# breaks them: e.g. Fedora's Mesa needs a newer libstdc++ than Ubuntu 22.04's, so a bundled libstdc++
# leaves Qt without OpenGL ("EGL not available") and the app aborts. Every supported distribution
# ships these at least as new as the build system's (see packaging/linux/nfpm.yaml dependencies).
HOST_LIBRARIES = (
    "libstdc++.so", "libgcc_s.so",
    "libgbm.so", "libdrm", "libEGL", "libGL", "libGLX", "libGLdispatch", "libOpenGL", "libwayland-",
    "libexpat.so", "libz.so",
    "libglib-2.0.so", "libgobject-2.0.so", "libgio-2.0.so", "libgmodule-2.0.so", "libgthread-2.0.so",
    "libdbus-1.so", "libfontconfig.so", "libfreetype.so",
    "libX11.so", "libX11-xcb.so", "libxcb.so",
)

if sys.platform.startswith("linux"):
    a.binaries = [b for b in a.binaries if not Path(b[0]).name.startswith(HOST_LIBRARIES)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="songfinder",
    console=False,
    icon=str(ICON) if ICON.exists() else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="songfinder")
