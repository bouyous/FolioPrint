from __future__ import annotations

import pymupdf
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap, QWheelEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class PdfViewerWidget(QWidget):
    """Interactive PDF page preview widget with navigation and zoom."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._doc: pymupdf.Document | None = None
        self._current_path: str = ""
        self._current_page: int = 0
        self._zoom: float = 1.0
        self._fit_mode: bool = True

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)

        self._title_label = QLabel("Aucun document sélectionné")
        self._title_label.setStyleSheet("font-weight: 600; color: #1e293b;")
        self._title_label.setMinimumWidth(120)

        self._btn_prev = QPushButton("◀")
        self._btn_prev.setFixedWidth(32)
        self._btn_prev.setToolTip("Page précédente")
        self._btn_prev.clicked.connect(self.prev_page)

        self._page_spin = QSpinBox()
        self._page_spin.setMinimum(1)
        self._page_spin.setMaximum(1)
        self._page_spin.setFixedWidth(60)
        self._page_spin.valueChanged.connect(self._on_spin_changed)

        self._page_total_label = QLabel("/ 0")
        self._page_total_label.setStyleSheet("color: #475569;")

        self._btn_next = QPushButton("▶")
        self._btn_next.setFixedWidth(32)
        self._btn_next.setToolTip("Page suivante")
        self._btn_next.clicked.connect(self.next_page)

        self._btn_zoom_out = QPushButton("−")
        self._btn_zoom_out.setFixedWidth(30)
        self._btn_zoom_out.setToolTip("Zoom arrière (Ctrl + Molette)")
        self._btn_zoom_out.clicked.connect(self.zoom_out)

        self._zoom_label = QLabel("Ajusté")
        self._zoom_label.setFixedWidth(56)
        self._zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._zoom_label.setStyleSheet("color: #334155;")

        self._btn_zoom_in = QPushButton("+")
        self._btn_zoom_in.setFixedWidth(30)
        self._btn_zoom_in.setToolTip("Zoom avant (Ctrl + Molette)")
        self._btn_zoom_in.clicked.connect(self.zoom_in)

        self._btn_fit = QPushButton("Ajuster")
        self._btn_fit.setToolTip("Ajuster la page à la largeur de la fenêtre")
        self._btn_fit.clicked.connect(self.fit_to_width)

        toolbar.addWidget(self._title_label, 1)
        toolbar.addWidget(self._btn_prev)
        toolbar.addWidget(self._page_spin)
        toolbar.addWidget(self._page_total_label)
        toolbar.addWidget(self._btn_next)
        toolbar.addSpacing(12)
        toolbar.addWidget(self._btn_zoom_out)
        toolbar.addWidget(self._zoom_label)
        toolbar.addWidget(self._btn_zoom_in)
        toolbar.addWidget(self._btn_fit)

        layout.addLayout(toolbar)

        # Scrollable canvas
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._scroll.setStyleSheet(
            """
            QScrollArea {
                background-color: #e2e8f0;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
            }
            """
        )

        self._image_label = QLabel(
            "Sélectionnez un PDF dans la liste à gauche\npour le lire et le vérifier avant impression."
        )
        self._image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_label.setStyleSheet("color: #64748b; font-size: 13px; padding: 24px;")
        self._scroll.setWidget(self._image_label)

        layout.addWidget(self._scroll, 1)

        self._update_controls_enabled(False)

    def _update_controls_enabled(self, enabled: bool) -> None:
        self._btn_prev.setEnabled(enabled and self._current_page > 0)
        self._btn_next.setEnabled(
            enabled and self._doc is not None and self._current_page < self._doc.page_count - 1
        )
        self._page_spin.setEnabled(enabled)
        self._btn_zoom_out.setEnabled(enabled)
        self._btn_zoom_in.setEnabled(enabled)
        self._btn_fit.setEnabled(enabled)

    def load_pdf(self, file_path: str, display_name: str = "") -> None:
        self.clear()
        try:
            self._doc = pymupdf.open(file_path)
            self._current_path = file_path
            self._current_page = 0
            self._fit_mode = True

            self._title_label.setText(display_name or file_path)
            self._title_label.setToolTip(file_path)
            self._page_spin.blockSignals(True)
            self._page_spin.setMinimum(1)
            self._page_spin.setMaximum(max(1, self._doc.page_count))
            self._page_spin.setValue(1)
            self._page_spin.blockSignals(False)
            self._page_total_label.setText(f"/ {self._doc.page_count}")

            self._render_current_page()
            self._update_controls_enabled(True)
        except Exception as exc:
            self.clear()
            self._image_label.setText(f"Impossible d'ouvrir le PDF :\n{exc}")

    def clear(self) -> None:
        if self._doc is not None:
            try:
                self._doc.close()
            except Exception:
                pass
            self._doc = None
        self._current_path = ""
        self._current_page = 0
        self._title_label.setText("Aucun document sélectionné")
        self._title_label.setToolTip("")
        self._page_spin.blockSignals(True)
        self._page_spin.setMinimum(1)
        self._page_spin.setMaximum(1)
        self._page_spin.setValue(1)
        self._page_spin.blockSignals(False)
        self._page_total_label.setText("/ 0")
        self._zoom_label.setText("Ajusté")
        self._image_label.setPixmap(QPixmap())
        self._image_label.setText(
            "Sélectionnez un PDF dans la liste à gauche\npour le lire et le vérifier avant impression."
        )
        self._update_controls_enabled(False)

    def _on_spin_changed(self, value: int) -> None:
        if self._doc is None:
            return
        idx = value - 1
        if 0 <= idx < self._doc.page_count and idx != self._current_page:
            self._current_page = idx
            self._render_current_page()
            self._update_controls_enabled(True)

    def prev_page(self) -> None:
        if self._doc is not None and self._current_page > 0:
            self._page_spin.setValue(self._current_page)

    def next_page(self) -> None:
        if self._doc is not None and self._current_page < self._doc.page_count - 1:
            self._page_spin.setValue(self._current_page + 2)

    def zoom_in(self) -> None:
        if self._doc is None:
            return
        self._fit_mode = False
        self._zoom = min(3.5, self._zoom * 1.2)
        self._render_current_page()

    def zoom_out(self) -> None:
        if self._doc is None:
            return
        self._fit_mode = False
        self._zoom = max(0.3, self._zoom / 1.2)
        self._render_current_page()

    def fit_to_width(self) -> None:
        if self._doc is None:
            return
        self._fit_mode = True
        self._render_current_page()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if self._doc is not None and self._fit_mode:
            self._render_current_page()

    def wheelEvent(self, event: QWheelEvent) -> None:  # type: ignore[override]
        if self._doc is not None and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
            return
        super().wheelEvent(event)

    def _render_current_page(self) -> None:
        if self._doc is None or not (0 <= self._current_page < self._doc.page_count):
            return

        page = self._doc[self._current_page]
        if self._fit_mode:
            avail_w = max(200, self._scroll.viewport().width() - 32)
            page_w = max(1.0, float(page.rect.width))
            self._zoom = max(0.3, min(3.0, avail_w / page_w))
            self._zoom_label.setText("Ajusté")
        else:
            self._zoom_label.setText(f"{int(round(self._zoom * 100))}%")

        dpr = self.devicePixelRatioF() or 1.0
        matrix = pymupdf.Matrix(self._zoom * dpr, self._zoom * dpr)
        pix = page.get_pixmap(matrix=matrix, alpha=False)

        img = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        ).copy()
        pixmap = QPixmap.fromImage(img)
        pixmap.setDevicePixelRatio(dpr)

        self._image_label.setText("")
        self._image_label.setStyleSheet("background-color: transparent; padding: 12px;")
        self._image_label.setPixmap(pixmap)
