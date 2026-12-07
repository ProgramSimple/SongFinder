import os
import subprocess
import sys


def test_gui_loads_every_screen_without_qml_errors(tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=str(tmp_path), XDG_DATA_HOME=str(tmp_path))
    proc = subprocess.run(
        [sys.executable, "-m", "songfinder", "--smoke-test"],
        env=env, capture_output=True, text=True, timeout=90,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "smoke test passed" in proc.stdout


def test_smoke_test_also_writes_its_report_to_a_file_when_asked(tmp_path):
    report = tmp_path / "smoke.txt"
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=str(tmp_path), XDG_DATA_HOME=str(tmp_path),
               SONGFINDER_SMOKE_REPORT=str(report))
    proc = subprocess.run([sys.executable, "-m", "songfinder", "--smoke-test"], env=env,
                          capture_output=True, text=True, timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert report.read_text(encoding="utf-8") == "smoke test passed\n"
