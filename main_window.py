from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Iterable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pdf_model import PdfDocumentItem, collect_pdfs_from_paths, inspect_pdf, natural_sort_key
from pdf_printer import PrintSettings, list_available_printers, print_pdf_batch
from pdf_viewer import PdfViewerWidget


APP_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #f8fafc;
    color: #0f172a;
    font-family: "Segoe UI", "SF Pro Text", "Ubuntu", "Noto Sans", sans-serif;
    font-size: 13px;
}
QFrame#dropZone {
    background-color: #eff6ff;
    border: 2px dashed #3b82f6;
    border-radius: 10px;
}
QFrame#dropZone[dragActive="true"] {
    background-color: #dbeafe;
    border: 2px solid #1d4ed8;
}
QFrame#card {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
}
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    gridline-color: #e2e8f0;
    selection-background-color: #dbeafe;
    selection-color: #0f172a;
}
QHeaderView::section {
    background-color: #f1f5f9;
    color: #334155;
    font-weight: 600;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #cbd5e1;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    color: #1e293b;
}
QPushButton:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}
QPushButton:disabled {
    background-color: #f1f5f9;
    color: #94a3b8;
    border-color: #e2e8f0;
}
QPushButton#primaryBtn {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    font-weight: 600;
    font-size: 14px;
    padding: 10px 18px;
    border-radius: 8px;
}
QPushButton#primaryBtn:hover {
    background-color: #1d4ed8;
}
QPushButton#primaryBtn:disabled {
    background-color: #93c5fd;
    color: #eff6ff;
}
QPushButton#dangerBtn {
    background-color: #fee2e2;
    color: #b91c1c;
    border: 1px solid #fca5a5;
    font-weight: 600;
}
QPushButton#dangerBtn:hover {
    background-color: #fecaca;
}
QComboBox, QSpinBox {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 5px 8px;
}
QProgressBar {
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    background-color: #e2e8f0;
    text-align: center;
    height: 18px;
}
QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 5px;
}
"""


def resource_path(relative_path: str) -> str:
    """Resolve resource path both in development and inside a PyInstaller bundle."""
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return str(Path(base) / relative_path)


class MainWindow(QMainWindow):
    def __init__(self, initial_paths: Iterable[str] = ()) -> None:
        super().__init__()
        self.setWindowTitle("FolioPrint — Lecteur & Imprimante PDF par lot")
        self.resize(1240, 780)
        self.setMinimumSize(960, 620)
        self.setAcceptDrops(True)
        self.setStyleSheet(APP_STYLESHEET)

        icon_file = resource_path(os.path.join("assets", "icon.png"))
        if os.path.exists(icon_file):
            self.setWindowIcon(QIcon(icon_file))

        self._items: list[PdfDocumentItem] = []
        self._is_printing: bool = False
        self._cancel_requested: bool = False
        self._updating_table: bool = False

        self._setup_ui()
        self._refresh_printers()
        self._update_summary()

        delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self._table)
        delete_shortcut.activated.connect(self._remove_selected_rows)
        backspace_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Backspace), self._table)
        backspace_shortcut.activated.connect(self._remove_selected_rows)

        if initial_paths:
            QTimer.singleShot(100, lambda: self.add_paths(list(initial_paths)))

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self._viewer.clear()
        super().closeEvent(event)

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(14, 14, 14, 14)
        root_layout.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(8)
        root_layout.addWidget(splitter, 1)

        # ==================== LEFT PANEL: Queue ====================
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(8)

        # Drop zone
        self._drop_zone = QFrame()
        self._drop_zone.setObjectName("dropZone")
        self._drop_zone.setProperty("dragActive", False)
        dz_layout = QVBoxLayout(self._drop_zone)
        dz_layout.setContentsMargins(14, 14, 14, 14)
        dz_layout.setSpacing(8)

        dz_title = QLabel("📂 Glissez-déposez vos fichiers PDF (ou un dossier) ici")
        dz_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dz_title.setStyleSheet("font-size: 14px; font-weight: 600; color: #1e40af; background: transparent;")

        dz_sub = QLabel("Sélectionnez tous vos fichiers PDF et déposez-les d'un coup.")
        dz_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dz_sub.setStyleSheet("font-size: 12px; color: #3b82f6; background: transparent;")

        dz_btn_row = QHBoxLayout()
        dz_btn_row.setSpacing(8)
        self._btn_add_files = QPushButton("➕ Ajouter des PDF...")
        self._btn_add_files.clicked.connect(self._browse_files)
        self._btn_add_folder = QPushButton("📁 Ajouter un dossier...")
        self._btn_add_folder.clicked.connect(self._browse_folder)
        dz_btn_row.addStretch(1)
        dz_btn_row.addWidget(self._btn_add_files)
        dz_btn_row.addWidget(self._btn_add_folder)
        dz_btn_row.addStretch(1)

        dz_layout.addWidget(dz_title)
        dz_layout.addWidget(dz_sub)
        dz_layout.addLayout(dz_btn_row)
        left_layout.addWidget(self._drop_zone)

        # Deduplication option + info banner
        dedup_row = QHBoxLayout()
        self._chk_dedup = QCheckBox("Ignorer automatiquement les doublons (même fichier ou contenu identique)")
        self._chk_dedup.setChecked(True)
        self._chk_dedup.setStyleSheet("color: #334155;")
        dedup_row.addWidget(self._chk_dedup)
        dedup_row.addStretch(1)
        left_layout.addLayout(dedup_row)

        self._info_banner = QLabel("")
        self._info_banner.setWordWrap(True)
        self._info_banner.setVisible(False)
        self._info_banner.setStyleSheet(
            "background-color: #fef3c7; color: #92400e; border: 1px solid #fcd34d; "
            "border-radius: 6px; padding: 6px 10px; font-size: 12px;"
        )
        left_layout.addWidget(self._info_banner)

        # Queue toolbar
        queue_toolbar = QHBoxLayout()
        queue_toolbar.setSpacing(6)
        self._btn_check_all = QPushButton("Tout cocher")
        self._btn_check_all.clicked.connect(lambda: self._set_all_checked(True))
        self._btn_uncheck_all = QPushButton("Tout décocher")
        self._btn_uncheck_all.clicked.connect(lambda: self._set_all_checked(False))
        self._btn_move_up = QPushButton("↑")
        self._btn_move_up.setFixedWidth(30)
        self._btn_move_up.setToolTip("Monter")
        self._btn_move_up.clicked.connect(lambda: self._move_current_row(-1))
        self._btn_move_down = QPushButton("↓")
        self._btn_move_down.setFixedWidth(30)
        self._btn_move_down.setToolTip("Descendre")
        self._btn_move_down.clicked.connect(lambda: self._move_current_row(1))
        self._btn_sort = QPushButton("Trier A→Z")
        self._btn_sort.clicked.connect(self._sort_items)
        self._btn_remove = QPushButton("Retirer")
        self._btn_remove.clicked.connect(self._remove_selected_rows)
        self._btn_clear = QPushButton("Vider")
        self._btn_clear.clicked.connect(self._clear_all)

        queue_toolbar.addWidget(self._btn_check_all)
        queue_toolbar.addWidget(self._btn_uncheck_all)
        queue_toolbar.addWidget(self._btn_move_up)
        queue_toolbar.addWidget(self._btn_move_down)
        queue_toolbar.addWidget(self._btn_sort)
        queue_toolbar.addStretch(1)
        queue_toolbar.addWidget(self._btn_remove)
        queue_toolbar.addWidget(self._btn_clear)
        left_layout.addLayout(queue_toolbar)

        # Files table
        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["", "Fichier PDF", "Pages", "Taille", "Statut"])
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.setAlternatingRowColors(True)

        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(0, 32)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        self._table.itemSelectionChanged.connect(self._on_selection_changed)
        self._table.itemChanged.connect(self._on_item_changed)
        left_layout.addWidget(self._table, 1)

        # Summary label
        self._summary_label = QLabel("0 fichier sélectionné · 0 page au total")
        self._summary_label.setStyleSheet("color: #475569; font-weight: 500; padding: 2px 4px;")
        left_layout.addWidget(self._summary_label)

        splitter.addWidget(left_widget)

        # ==================== RIGHT PANEL: Viewer + Print Controls ====================
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 0, 0, 0)
        right_layout.setSpacing(10)

        self._viewer = PdfViewerWidget()
        right_layout.addWidget(self._viewer, 1)

        # Print settings card
        print_card = QFrame()
        print_card.setObjectName("card")
        card_layout = QVBoxLayout(print_card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(10)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        # Row 0: Printer selection
        lbl_printer = QLabel("Imprimante :")
        lbl_printer.setStyleSheet("font-weight: 600; background: transparent;")
        self._printer_combo = QComboBox()
        self._btn_refresh_printers = QPushButton("🔄")
        self._btn_refresh_printers.setFixedWidth(34)
        self._btn_refresh_printers.setToolTip("Actualiser la liste des imprimantes du système")
        self._btn_refresh_printers.clicked.connect(self._refresh_printers)

        printer_row = QHBoxLayout()
        printer_row.setSpacing(6)
        printer_row.addWidget(self._printer_combo, 1)
        printer_row.addWidget(self._btn_refresh_printers)

        grid.addWidget(lbl_printer, 0, 0)
        grid.addLayout(printer_row, 0, 1, 1, 3)

        # Row 1: Copies & Color
        lbl_copies = QLabel("Exemplaires :")
        lbl_copies.setStyleSheet("background: transparent;")
        self._copies_spin = QSpinBox()
        self._copies_spin.setRange(1, 99)
        self._copies_spin.setValue(1)

        lbl_color = QLabel("Couleur :")
        lbl_color.setStyleSheet("background: transparent;")
        self._color_combo = QComboBox()
        self._color_combo.addItem("Couleur", False)
        self._color_combo.addItem("Noir & Blanc", True)

        grid.addWidget(lbl_copies, 1, 0)
        grid.addWidget(self._copies_spin, 1, 1)
        grid.addWidget(lbl_color, 1, 2)
        grid.addWidget(self._color_combo, 1, 3)

        # Row 2: Duplex & Job mode
        lbl_duplex = QLabel("Recto-verso :")
        lbl_duplex.setStyleSheet("background: transparent;")
        self._duplex_combo = QComboBox()
        self._duplex_combo.addItem("Recto simple", "none")
        self._duplex_combo.addItem("Recto-verso (bord long)", "long_edge")
        self._duplex_combo.addItem("Recto-verso (bord court)", "short_edge")

        lbl_mode = QLabel("Mode :")
        lbl_mode.setStyleSheet("background: transparent;")
        self._job_mode_combo = QComboBox()
        self._job_mode_combo.addItem("1 travail par fichier (recommandé)", True)
        self._job_mode_combo.addItem("1 seul travail groupé", False)
        self._job_mode_combo.setToolTip(
            "« 1 travail par fichier » garantit que chaque fiche de paie commence "
            "sur une nouvelle feuille, même en recto-verso."
        )

        grid.addWidget(lbl_duplex, 2, 0)
        grid.addWidget(self._duplex_combo, 2, 1)
        grid.addWidget(lbl_mode, 2, 2)
        grid.addWidget(self._job_mode_combo, 2, 3)

        card_layout.addLayout(grid)

        # Progress bar + status
        self._progress_bar = QProgressBar()
        self._progress_bar.setVisible(False)
        self._status_label = QLabel("")
        self._status_label.setStyleSheet("color: #334155; font-size: 12px; background: transparent;")
        self._status_label.setVisible(False)
        card_layout.addWidget(self._progress_bar)
        card_layout.addWidget(self._status_label)

        # Action buttons
        action_row = QHBoxLayout()
        action_row.setSpacing(8)

        self._btn_print_current = QPushButton("Imprimer ce fichier")
        self._btn_print_current.clicked.connect(self._print_current_only)

        self._btn_cancel = QPushButton("Annuler")
        self._btn_cancel.setObjectName("dangerBtn")
        self._btn_cancel.setVisible(False)
        self._btn_cancel.clicked.connect(self._request_cancel)

        self._btn_print_all = QPushButton("🖨️ Imprimer tout")
        self._btn_print_all.setObjectName("primaryBtn")
        self._btn_print_all.clicked.connect(self._print_all_selected)

        action_row.addWidget(self._btn_print_current)
        action_row.addStretch(1)
        action_row.addWidget(self._btn_cancel)
        action_row.addWidget(self._btn_print_all)
        card_layout.addLayout(action_row)

        right_layout.addWidget(print_card)
        splitter.addWidget(right_widget)

        splitter.setSizes([520, 700])

    # ==================== Drag & Drop ====================

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # type: ignore[override]
        if self._is_printing:
            event.ignore()
            return
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_drag_active(True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:  # type: ignore[override]
        self._set_drag_active(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # type: ignore[override]
        self._set_drag_active(False)
        if self._is_printing:
            event.ignore()
            return
        urls = event.mimeData().urls()
        paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
        if paths:
            self.add_paths(paths)
            event.acceptProposedAction()

    def _set_drag_active(self, active: bool) -> None:
        self._drop_zone.setProperty("dragActive", active)
        self._drop_zone.style().unpolish(self._drop_zone)
        self._drop_zone.style().polish(self._drop_zone)

    # ==================== Adding & Managing PDFs ====================

    def _browse_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Sélectionner des fichiers PDF",
            "",
            "Fichiers PDF (*.pdf);;Tous les fichiers (*.*)",
        )
        if files:
            self.add_paths(files)

    def _browse_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Sélectionner un dossier contenant des PDF")
        if folder:
            self.add_paths([folder])

    def add_paths(self, raw_paths: list[str]) -> None:
        pdf_paths = collect_pdfs_from_paths(raw_paths)
        if not pdf_paths:
            self._show_info_banner("Aucun fichier PDF trouvé dans la sélection.")
            return

        dedup_enabled = self._chk_dedup.isChecked()
        existing_paths = {os.path.normcase(item.path) for item in self._items}
        existing_hashes = {item.sha256 for item in self._items}

        added = 0
        dup_path_count = 0
        dup_content_count = 0
        errors: list[str] = []

        for path in pdf_paths:
            norm = os.path.normcase(path)
            if dedup_enabled and norm in existing_paths:
                dup_path_count += 1
                continue

            try:
                doc_item = inspect_pdf(path)
            except Exception as exc:
                errors.append(f"{os.path.basename(path)} : {exc}")
                continue

            if dedup_enabled and doc_item.sha256 in existing_hashes:
                dup_content_count += 1
                continue

            self._items.append(doc_item)
            existing_paths.add(norm)
            existing_hashes.add(doc_item.sha256)
            added += 1

        self._rebuild_table()
        self._update_summary()

        # Select first newly added item if nothing is previewed yet
        if self._items and self._table.currentRow() < 0:
            self._table.selectRow(0)

        # Build helpful feedback banner
        messages: list[str] = []
        if added > 0:
            messages.append(f"{added} fichier(s) PDF ajouté(s).")
        total_dups = dup_path_count + dup_content_count
        if total_dups > 0:
            detail = []
            if dup_path_count:
                detail.append(f"{dup_path_count} déjà dans la liste")
            if dup_content_count:
                detail.append(f"{dup_content_count} contenu identique")
            messages.append(f"{total_dups} doublon(s) ignoré(s) ({', '.join(detail)}).")
        if errors:
            messages.append(f"{len(errors)} fichier(s) illisible(s).")

        if messages:
            self._show_info_banner(" ".join(messages), is_warning=bool(total_dups or errors))

        if errors:
            QMessageBox.warning(
                self,
                "Certains PDF n'ont pas pu être ouverts",
                "\n".join(errors[:10]) + ("\n..." if len(errors) > 10 else ""),
            )

    def _show_info_banner(self, text: str, is_warning: bool = False) -> None:
        if is_warning:
            self._info_banner.setStyleSheet(
                "background-color: #fef3c7; color: #92400e; border: 1px solid #fcd34d; "
                "border-radius: 6px; padding: 6px 10px; font-size: 12px;"
            )
        else:
            self._info_banner.setStyleSheet(
                "background-color: #dcfce7; color: #166534; border: 1px solid #86efac; "
                "border-radius: 6px; padding: 6px 10px; font-size: 12px;"
            )
        self._info_banner.setText(text)
        self._info_banner.setVisible(True)

    def _rebuild_table(self) -> None:
        current_path = self._get_current_item_path()
        self._updating_table = True
        self._table.setRowCount(len(self._items))

        row_to_select = -1
        for row, item in enumerate(self._items):
            if item.path == current_path:
                row_to_select = row

            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            chk_item.setCheckState(Qt.CheckState.Checked if item.selected else Qt.CheckState.Unchecked)
            self._table.setItem(row, 0, chk_item)

            name_item = QTableWidgetItem(item.filename)
            name_item.setToolTip(item.path)
            self._table.setItem(row, 1, name_item)

            pages_item = QTableWidgetItem(str(item.page_count))
            pages_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(row, 2, pages_item)

            size_item = QTableWidgetItem(item.size_label)
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._table.setItem(row, 3, size_item)

            status_item = QTableWidgetItem(item.status)
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._apply_status_color(status_item, item.status)
            if item.error_message:
                status_item.setToolTip(item.error_message)
            self._table.setItem(row, 4, status_item)

        self._updating_table = False

        if row_to_select >= 0:
            self._table.selectRow(row_to_select)
        elif not self._items:
            self._viewer.clear()

    def _apply_status_color(self, cell: QTableWidgetItem, status: str) -> None:
        if status.startswith("Imprimé"):
            cell.setForeground(QColor("#15803d"))
        elif status.startswith("Erreur") or status == "Annulé":
            cell.setForeground(QColor("#b91c1c"))
        elif status.startswith("Impression"):
            cell.setForeground(QColor("#1d4ed8"))
        else:
            cell.setForeground(QColor("#64748b"))

    def _update_row_status(self, item: PdfDocumentItem) -> None:
        try:
            row = self._items.index(item)
        except ValueError:
            return
        cell = self._table.item(row, 4)
        if cell is not None:
            self._updating_table = True
            cell.setText(item.status)
            cell.setToolTip(item.error_message)
            self._apply_status_color(cell, item.status)
            self._updating_table = False

    def _get_current_item_path(self) -> str:
        row = self._table.currentRow()
        if 0 <= row < len(self._items):
            return self._items[row].path
        return ""

    def _on_selection_changed(self) -> None:
        row = self._table.currentRow()
        if 0 <= row < len(self._items):
            item = self._items[row]
            self._viewer.load_pdf(item.path, item.filename)
            self._btn_print_current.setEnabled(not self._is_printing and self._printer_combo.count() > 0)
        else:
            self._btn_print_current.setEnabled(False)

    def _on_item_changed(self, table_item: QTableWidgetItem) -> None:
        if self._updating_table or table_item.column() != 0:
            return
        row = table_item.row()
        if 0 <= row < len(self._items):
            self._items[row].selected = table_item.checkState() == Qt.CheckState.Checked
            self._update_summary()

    def _set_all_checked(self, checked: bool) -> None:
        for item in self._items:
            item.selected = checked
        self._rebuild_table()
        self._update_summary()

    def _move_current_row(self, delta: int) -> None:
        row = self._table.currentRow()
        target = row + delta
        if 0 <= row < len(self._items) and 0 <= target < len(self._items):
            self._items[row], self._items[target] = self._items[target], self._items[row]
            self._rebuild_table()
            self._table.selectRow(target)

    def _sort_items(self) -> None:
        self._items.sort(key=lambda it: natural_sort_key(it.filename))
        self._rebuild_table()

    def _remove_selected_rows(self) -> None:
        if self._is_printing:
            return
        selected_rows = sorted({idx.row() for idx in self._table.selectedIndexes()}, reverse=True)
        if not selected_rows:
            return
        for row in selected_rows:
            if 0 <= row < len(self._items):
                self._items.pop(row)
        self._rebuild_table()
        self._update_summary()
        if self._items:
            next_row = min(selected_rows[-1], len(self._items) - 1)
            self._table.selectRow(next_row)

    def _clear_all(self) -> None:
        if self._is_printing or not self._items:
            return
        self._items.clear()
        self._info_banner.setVisible(False)
        self._rebuild_table()
        self._update_summary()

    def _update_summary(self) -> None:
        selected_items = [it for it in self._items if it.selected]
        total_files = len(self._items)
        sel_files = len(selected_items)
        sel_pages = sum(it.page_count for it in selected_items)

        self._summary_label.setText(
            f"{sel_files} / {total_files} fichier(s) coché(s) · {sel_pages} page(s) à imprimer"
        )

        has_printer = self._printer_combo.count() > 0
        if sel_files > 0:
            self._btn_print_all.setText(f"🖨️ Imprimer tout ({sel_files} fichier{'s' if sel_files > 1 else ''})")
        else:
            self._btn_print_all.setText("🖨️ Imprimer tout")

        self._btn_print_all.setEnabled(not self._is_printing and sel_files > 0 and has_printer)
        self._btn_print_current.setEnabled(
            not self._is_printing and 0 <= self._table.currentRow() < len(self._items) and has_printer
        )

    # ==================== Printing ====================

    def _refresh_printers(self) -> None:
        current = self._printer_combo.currentText()
        names, default_name = list_available_printers()
        self._printer_combo.clear()
        for name in names:
            self._printer_combo.addItem(name)

        if current and current in names:
            self._printer_combo.setCurrentText(current)
        elif default_name and default_name in names:
            self._printer_combo.setCurrentText(default_name)

        if not names:
            self._show_info_banner(
                "Aucune imprimante détectée. Vérifiez que votre imprimante est allumée ou configurée dans le système.",
                is_warning=True,
            )
        self._update_summary()

    def _collect_print_settings(self) -> PrintSettings:
        return PrintSettings(
            printer_name=self._printer_combo.currentText(),
            copies=self._copies_spin.value(),
            grayscale=bool(self._color_combo.currentData()),
            duplex_mode=str(self._duplex_combo.currentData()),
            one_job_per_file=bool(self._job_mode_combo.currentData()),
            dpi=300,
        )

    def _set_printing_state(self, printing: bool) -> None:
        self._is_printing = printing
        for widget in (
            self._btn_add_files,
            self._btn_add_folder,
            self._btn_check_all,
            self._btn_uncheck_all,
            self._btn_move_up,
            self._btn_move_down,
            self._btn_sort,
            self._btn_remove,
            self._btn_clear,
            self._printer_combo,
            self._btn_refresh_printers,
            self._copies_spin,
            self._color_combo,
            self._duplex_combo,
            self._job_mode_combo,
        ):
            widget.setEnabled(not printing)

        self._btn_cancel.setVisible(printing)
        self._btn_cancel.setEnabled(printing)
        self._progress_bar.setVisible(printing)
        self._status_label.setVisible(printing)
        self._update_summary()

    def _request_cancel(self) -> None:
        self._cancel_requested = True
        self._btn_cancel.setEnabled(False)
        self._status_label.setText("Annulation en cours...")

    def _print_current_only(self) -> None:
        row = self._table.currentRow()
        if not (0 <= row < len(self._items)):
            return
        self._run_print([self._items[row]])

    def _print_all_selected(self) -> None:
        selected = [it for it in self._items if it.selected]
        if not selected:
            return

        already_printed = [it for it in selected if it.status.startswith("Imprimé")]
        if already_printed:
            pending = [it for it in selected if not it.status.startswith("Imprimé")]
            box = QMessageBox(self)
            box.setWindowTitle("Éviter les doublons d'impression")
            box.setIcon(QMessageBox.Icon.Question)
            if pending:
                box.setText(
                    f"{len(already_printed)} fichier(s) coché(s) ont déjà été imprimé(s) dans cette session.\n"
                    f"Il reste {len(pending)} fichier(s) en attente."
                )
                btn_pending = box.addButton(
                    f"Imprimer uniquement les {len(pending)} restants",
                    QMessageBox.ButtonRole.AcceptRole,
                )
                btn_all = box.addButton(
                    f"Tout réimprimer ({len(selected)})",
                    QMessageBox.ButtonRole.ActionRole,
                )
                box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
                box.exec()
                clicked = box.clickedButton()
                if clicked == btn_pending:
                    selected = pending
                elif clicked == btn_all:
                    pass
                else:
                    return
            else:
                box.setText(
                    f"Tous les fichiers cochés ({len(selected)}) ont déjà été imprimés dans cette session.\n"
                    "Voulez-vous vraiment les réimprimer ?"
                )
                btn_all = box.addButton("Oui, réimprimer", QMessageBox.ButtonRole.AcceptRole)
                box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
                box.exec()
                if box.clickedButton() != btn_all:
                    return

        settings = self._collect_print_settings()
        total_pages = sum(it.page_count for it in selected) * settings.copies
        reply = QMessageBox.question(
            self,
            "Confirmer l'impression par lot",
            f"Imprimer {len(selected)} fichier(s) PDF ({total_pages} page(s) au total)\n"
            f"sur l'imprimante :\n« {settings.printer_name} » ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._run_print(selected)

    def _run_print(self, items: list[PdfDocumentItem]) -> None:
        settings = self._collect_print_settings()
        if not settings.printer_name:
            QMessageBox.warning(self, "Imprimante manquante", "Veuillez sélectionner une imprimante.")
            return

        self._cancel_requested = False
        self._set_printing_state(True)

        total_pages = max(1, sum(it.page_count for it in items))
        self._progress_bar.setRange(0, total_pages)
        self._progress_bar.setValue(0)
        self._status_label.setText(f"Préparation de l'impression de {len(items)} fichier(s)...")

        def on_file_started(item: PdfDocumentItem, idx: int, total: int) -> None:
            item.status = "Impression..."
            item.error_message = ""
            self._update_row_status(item)
            self._status_label.setText(f"Impression {idx} / {total} : {item.filename}")

        def on_page_printed(done_pages: int, all_pages: int, filename: str) -> None:
            self._progress_bar.setValue(done_pages)
            self._status_label.setText(f"Page {done_pages} / {all_pages} — {filename}")

        def on_file_finished(item: PdfDocumentItem, ok: bool, err: str) -> None:
            if ok:
                item.status = "Imprimé ✓"
                item.error_message = ""
            elif err == "Annulé":
                item.status = "Annulé"
                item.error_message = ""
            else:
                item.status = "Erreur"
                item.error_message = err
            self._update_row_status(item)

        printed_count, error_count, cancelled = print_pdf_batch(
            items=items,
            settings=settings,
            on_file_started=on_file_started,
            on_page_printed=on_page_printed,
            on_file_finished=on_file_finished,
            is_cancelled=lambda: self._cancel_requested,
        )

        self._set_printing_state(False)

        if cancelled:
            self._show_info_banner(
                f"Impression annulée ({printed_count} fichier(s) envoyé(s) à l'imprimante avant l'arrêt).",
                is_warning=True,
            )
        elif error_count > 0:
            self._show_info_banner(
                f"Impression terminée : {printed_count} réussi(s), {error_count} erreur(s). "
                "Survolez « Erreur » pour voir le détail.",
                is_warning=True,
            )
        else:
            self._show_info_banner(
                f"✓ {printed_count} fichier(s) envoyé(s) avec succès à « {settings.printer_name} » !",
                is_warning=False,
            )
