"""Point d'entrée de l'application Windows de détection d'humains en temps réel."""

from __future__ import annotations

import sys
from pathlib import Path

# Importer torch avant PySide6 évite tout conflit de recherche DLL sur Windows.
import torch  # noqa: F401
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from ui import MainWindow


def get_base_dir() -> Path:
    """Retourne le dossier racine de l'application (script .py ou exécutable .exe)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Human Detection Realtime")

    model_path = get_base_dir() / "yolo26x.pt"
    if not model_path.is_file():
        print(
            f"[AVERTISSEMENT] Modèle introuvable à l'emplacement attendu : {model_path}",
            file=sys.stderr,
        )

    window = MainWindow(model_path=model_path)
    window.showMaximized()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
