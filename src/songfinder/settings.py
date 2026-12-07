"""User preferences, stored with QSettings (an .ini/.conf file on Linux, the registry on Windows)."""

from __future__ import annotations

from PySide6.QtCore import QSettings

from .audio.base import DEFAULT_DESKTOP

THEMES = ("system", "light", "dark")


class Settings:
    def __init__(self, qsettings: QSettings | None = None) -> None:
        self._s = qsettings if qsettings is not None else QSettings()

    @property
    def source_id(self) -> str:
        return str(self._s.value("audio/source", DEFAULT_DESKTOP))

    @source_id.setter
    def source_id(self, value: str) -> None:
        self._s.setValue("audio/source", value)

    @property
    def theme(self) -> str:
        value = str(self._s.value("ui/theme", "system"))
        return value if value in THEMES else "system"

    @theme.setter
    def theme(self, value: str) -> None:
        self._s.setValue("ui/theme", value)

    @property
    def audd_token(self) -> str:
        return str(self._s.value("recognition/audd_token", ""))

    @audd_token.setter
    def audd_token(self, value: str) -> None:
        self._s.setValue("recognition/audd_token", value.strip())

    @property
    def auto_mode(self) -> bool:
        value = self._s.value("listen/auto_mode", False)
        return value in (True, "true", "1", 1)

    @auto_mode.setter
    def auto_mode(self, value: bool) -> None:
        self._s.setValue("listen/auto_mode", bool(value))

    def sync(self) -> None:
        self._s.sync()
