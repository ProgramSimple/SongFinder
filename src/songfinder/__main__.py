"""Start the Song Finder window. `--smoke-test` loads every screen offscreen and reports QML problems."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QStandardPaths, QTimer, QUrl, QtMsgType, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent, qmlRegisterSingletonInstance
from PySide6.QtQuickControls2 import QQuickStyle

from . import __version__
from .controller import Controller
from .history import HistoryStore
from .settings import Settings

HERE = Path(__file__).resolve().parent
QML_DIR = HERE / "qml"
APP_ICON = HERE / "assets" / "songfinder.svg"


def _smoke_check(engine: QQmlApplicationEngine, problems: list[str]) -> None:
    """Load the recognition libraries, compile every QML file and build the on-demand pages."""
    try:  # imported lazily at runtime, so check here that a packaged build contains them
        import aiohttp  # noqa: F401
        import shazamio  # noqa: F401
        import shazamio_core  # noqa: F401
    except ImportError as exc:
        problems.append(f"recognition library missing: {exc}")
    for qml_file in sorted(QML_DIR.glob("*.qml")):
        component = QQmlComponent(engine, QUrl.fromLocalFile(str(qml_file)))
        if component.isError():
            problems.extend(error.toString() for error in component.errors())
    for page in ("HistoryPage.qml", "SettingsPage.qml"):
        component = QQmlComponent(engine, QUrl.fromLocalFile(str(QML_DIR / page)))
        instance = component.create()
        if instance is None:
            problems.extend(error.toString() for error in component.errors())
        else:
            instance.deleteLater()


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    smoke_test = "--smoke-test" in argv
    logging.basicConfig(level=logging.INFO if "--verbose" in argv else logging.WARNING)

    QCoreApplication.setOrganizationName("SongFinder")
    QCoreApplication.setApplicationName("SongFinder")
    QCoreApplication.setApplicationVersion(__version__)
    QGuiApplication.setApplicationDisplayName("Song Finder")
    QGuiApplication.setDesktopFileName("songfinder")
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        QQuickStyle.setStyle("Basic")

    problems: list[str] = []
    previous_handler = None

    def on_message(kind, context, message):
        if kind != QtMsgType.QtDebugMsg and (".qml" in message or (context.file or "").endswith(".qml")):
            problems.append(message)
        if previous_handler:
            previous_handler(kind, context, message)
        elif sys.stderr is not None:  # None in windowed (no-console) Windows builds
            sys.stderr.write(message + "\n")

    if smoke_test:
        previous_handler = qInstallMessageHandler(on_message)

    app = QGuiApplication(argv)
    app.setWindowIcon(QIcon(str(APP_ICON)))

    data_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))
    controller = Controller(Settings(), HistoryStore(data_dir / "history.json"))
    app.aboutToQuit.connect(controller.shutdown)
    qmlRegisterSingletonInstance(Controller, "SongFinder.Backend", 1, 0, "Backend", controller)

    engine = QQmlApplicationEngine()
    engine.warnings.connect(lambda errors: problems.extend(e.toString() for e in errors))
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        print("Could not load the interface:\n" + "\n".join(problems), file=sys.stderr)
        return 1

    if not smoke_test:
        return app.exec()

    _smoke_check(engine, problems)
    QTimer.singleShot(1500, app.quit)
    app.exec()
    print(f"audio sources found: {len(controller.sources)}")
    report = "smoke test FAILED:\n" + "\n".join(problems) if problems else "smoke test passed"
    print(report)
    if os.environ.get("SONGFINDER_SMOKE_REPORT"):  # windowed Windows builds have no console to print to
        Path(os.environ["SONGFINDER_SMOKE_REPORT"]).write_text(report + "\n", encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
