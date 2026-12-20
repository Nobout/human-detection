"""Point d'entrée de l'application Windows de détection d'humains en temps réel."""

from __future__ import annotations

import sys
from pathlib import Path

# Importer torch avant PySide6 évite tout conflit de recherche DLL sur Windows.
import torch  # noqa: F401
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from ui import MainWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Human Detection Realtime")

    model_path = Path(__file__).resolve().parent / "yolo26x.pt"
    window = MainWindow(model_path=model_path)
    window.showMaximized()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
