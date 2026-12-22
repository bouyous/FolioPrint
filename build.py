"""Cross-platform build script for FolioPrint (Windows .exe, macOS .app, Linux binary)."""
from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / "assets"

EXCLUDED_MODULES = [
    "PySide6.QtWebEngine",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebChannel",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtSql",
    "PySide6.QtNetwork",
    "PySide6.QtPositioning",
    "PySide6.QtSensors",
    "PySide6.QtBluetooth",
    "PySide6.QtNfc",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtCharts",
    "PySide6.QtGraphs",
    "onnxruntime",
    "numpy",
    "networkx",
    "pymupdf4llm",
    "pymupdf_layout",
    "PIL",
    "tkinter",
]


def main() -> int:
    system = platform.system()
    sep = ";" if system == "Windows" else ":"
    add_data = f"{ASSETS_DIR}{sep}assets"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "FolioPrint",
        "--add-data",
        add_data,
    ]

    if system == "Windows":
        cmd.append("--onefile")
        icon = ASSETS_DIR / "icon.ico"
        if icon.exists():
            cmd.extend(["--icon", str(icon)])
    elif system == "Darwin":
        # macOS .app bundle
        icon = ASSETS_DIR / "icon.png"
        if icon.exists():
            cmd.extend(["--icon", str(icon)])
        cmd.extend(["--osx-bundle-identifier", "com.folioprint.app"])
    else:
        # Linux standalone binary
        cmd.append("--onefile")

    for mod in EXCLUDED_MODULES:
        cmd.extend(["--exclude-module", mod])

    cmd.append(str(ROOT / "app.py"))

    print("Running:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
