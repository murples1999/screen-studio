"""Entrypoint for the PySide6 + QML Screen Studio Hub."""
from __future__ import annotations

import os
import pathlib
import sys

from PySide6.QtCore import QUrl
from PySide6.QtGui import QFont, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine

from ..theme import load_omarchy_theme
from .controller import StudioController


def main() -> None:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Screen Studio")
    app.setOrganizationName("Omarchy")
    icon_path = pathlib.Path.home() / ".local/share/icons/screen-studio.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    theme = load_omarchy_theme()
    app.setFont(QFont(theme.get("fontFamily", "Liberation Sans"), 10))

    engine = QQmlApplicationEngine()
    controller = StudioController(engine)
    engine.rootContext().setContextProperty("studio", controller)

    qml_path = pathlib.Path(__file__).resolve().parent / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_path)))
    if not engine.rootObjects():
        sys.exit(1)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
