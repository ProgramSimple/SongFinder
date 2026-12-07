from PySide6.QtCore import QSettings

from songfinder.audio.base import DEFAULT_DESKTOP
from songfinder.settings import Settings


def make(tmp_path):
    return Settings(QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))


def test_defaults(tmp_path):
    s = make(tmp_path)
    assert s.source_id == DEFAULT_DESKTOP
    assert s.theme == "system"
    assert s.audd_token == ""
    assert s.auto_mode is False


def test_values_persist(tmp_path):
    s = make(tmp_path)
    s.source_id = "alsa_input.mic"
    s.theme = "dark"
    s.audd_token = "abc"
    s.auto_mode = True
    s.sync()
    again = make(tmp_path)
    assert (again.source_id, again.theme, again.audd_token, again.auto_mode) == ("alsa_input.mic", "dark", "abc", True)


def test_unknown_theme_falls_back_to_system(tmp_path):
    s = make(tmp_path)
    s.theme = "purple"
    assert s.theme == "system"
