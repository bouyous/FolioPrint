from __future__ import annotations

import os
import sys

from PySide6.QtCore import QEvent
from PySide6.QtGui import QFileOpenEvent, QIcon
from PySide6.QtWidgets import QApplication

from main_window import MainWindow, resource_path


class FolioPrintApplication(QApplication):
    """QApplication subclass that also handles macOS file-open drop events."""

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        self.main_window: MainWindow | None = None

    def event(self, event: QEvent) -> bool:  # type: ignore[override]
        if event.type() == QEvent.Type.FileOpen and isinstance(event, QFileOpenEvent):
            file_path = event.file()
            if file_path and self.main_window is not None:
                self.main_window.add_paths([file_path])
                return True
        return super().event(event)


def main() -> int:
    app = FolioPrintApplication(sys.argv)
    app.setApplicationName("FolioPrint")
    app.setOrganizationName("FolioPrint")
    app.setApplicationVersion("1.0.0")

    icon_file = resource_path(os.path.join("assets", "icon.png"))
    if os.path.exists(icon_file):
        app.setWindowIcon(QIcon(icon_file))

    initial_paths = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    window = MainWindow(initial_paths=initial_paths)
    app.main_window = window
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
