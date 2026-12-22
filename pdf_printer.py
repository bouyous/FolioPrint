from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pymupdf
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPageLayout, QPainter
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
from PySide6.QtWidgets import QApplication

from pdf_model import PdfDocumentItem


@dataclass
class PrintSettings:
    printer_name: str
    copies: int = 1
    grayscale: bool = False
    duplex_mode: str = "none"  # "none" | "long_edge" | "short_edge"
    one_job_per_file: bool = True
    dpi: int = 300


def list_available_printers() -> tuple[list[str], str]:
    """Return (printer_names, default_printer_name)."""
    printers = QPrinterInfo.availablePrinters()
    names = [p.printerName() for p in printers]
    default_info = QPrinterInfo.defaultPrinter()
    default_name = default_info.printerName() if not default_info.isNull() else ""
    if not default_name and names:
        default_name = names[0]
    return names, default_name


def _configure_printer(settings: PrintSettings, doc_name: str) -> QPrinter:
    printer_info = QPrinterInfo.printerInfo(settings.printer_name)
    if printer_info.isNull():
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        if settings.printer_name:
            printer.setPrinterName(settings.printer_name)
    else:
        printer = QPrinter(printer_info, QPrinter.PrinterMode.HighResolution)

    printer.setResolution(settings.dpi)
    printer.setCopyCount(max(1, settings.copies))
    printer.setDocName(doc_name)
    printer.setColorMode(
        QPrinter.ColorMode.GrayScale if settings.grayscale else QPrinter.ColorMode.Color
    )

    if settings.duplex_mode == "long_edge":
        printer.setDuplex(QPrinter.DuplexMode.DuplexLongSide)
    elif settings.duplex_mode == "short_edge":
        printer.setDuplex(QPrinter.DuplexMode.DuplexShortSide)
    else:
        printer.setDuplex(QPrinter.DuplexMode.DuplexNone)

    return printer


def _render_page_to_qimage(page: pymupdf.Page, dpi: int, grayscale: bool) -> QImage:
    scale = dpi / 72.0
    matrix = pymupdf.Matrix(scale, scale)
    colorspace = pymupdf.csGRAY if grayscale else pymupdf.csRGB
    pix = page.get_pixmap(matrix=matrix, colorspace=colorspace, alpha=False)

    if grayscale:
        img = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_Grayscale8,
        )
    else:
        img = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        )
    return img.copy()


def _draw_image_on_page(painter: QPainter, image: QImage) -> None:
    viewport = painter.viewport()
    if viewport.width() <= 0 or viewport.height() <= 0 or image.isNull():
        return

    img_w = float(image.width())
    img_h = float(image.height())
    vp_w = float(viewport.width())
    vp_h = float(viewport.height())

    scale = min(vp_w / img_w, vp_h / img_h)
    target_w = img_w * scale
    target_h = img_h * scale
    x = (vp_w - target_w) / 2.0
    y = (vp_h - target_h) / 2.0

    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.drawImage(QRectF(x, y, target_w, target_h), image)


def _orientation_for_page(page: pymupdf.Page) -> QPageLayout.Orientation:
    rect = page.rect
    if rect.width > rect.height:
        return QPageLayout.Orientation.Landscape
    return QPageLayout.Orientation.Portrait


def print_pdf_batch(
    items: list[PdfDocumentItem],
    settings: PrintSettings,
    on_file_started: Callable[[PdfDocumentItem, int, int], None] | None = None,
    on_page_printed: Callable[[int, int, str], None] | None = None,
    on_file_finished: Callable[[PdfDocumentItem, bool, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> tuple[int, int, bool]:
    """
    Print a list of PDF items directly through the Windows Print Spooler via Qt.
    Returns (printed_files_count, error_files_count, was_cancelled).
    """
    total_files = len(items)
    total_pages = sum(item.page_count for item in items)
    printed_pages = 0
    printed_files = 0
    error_files = 0
    cancelled = False

    if total_files == 0:
        return 0, 0, False

    if settings.one_job_per_file:
        for file_idx, item in enumerate(items, start=1):
            if is_cancelled and is_cancelled():
                cancelled = True
                break

            if on_file_started:
                on_file_started(item, file_idx, total_files)
            QApplication.processEvents()

            try:
                with pymupdf.open(item.path) as doc:
                    if doc.page_count == 0:
                        raise ValueError("Fichier PDF vide.")

                    printer = _configure_printer(settings, item.filename)
                    printer.setPageOrientation(_orientation_for_page(doc[0]))

                    painter = QPainter()
                    if not painter.begin(printer):
                        raise RuntimeError(
                            f"Impossible de démarrer l'impression sur « {settings.printer_name} »."
                        )

                    try:
                        for page_idx in range(doc.page_count):
                            if is_cancelled and is_cancelled():
                                cancelled = True
                                printer.abort()
                                break

                            page = doc[page_idx]
                            if page_idx > 0:
                                printer.setPageOrientation(_orientation_for_page(page))
                                if not printer.newPage():
                                    raise RuntimeError("Erreur lors du passage à la page suivante.")

                            img = _render_page_to_qimage(page, settings.dpi, settings.grayscale)
                            _draw_image_on_page(painter, img)

                            printed_pages += 1
                            if on_page_printed:
                                on_page_printed(printed_pages, total_pages, item.filename)
                            QApplication.processEvents()
                    finally:
                        if painter.isActive():
                            painter.end()

                if cancelled:
                    if on_file_finished:
                        on_file_finished(item, False, "Annulé")
                    break

                printed_files += 1
                if on_file_finished:
                    on_file_finished(item, True, "")
                QApplication.processEvents()

            except Exception as exc:
                error_files += 1
                if on_file_finished:
                    on_file_finished(item, False, str(exc))
                QApplication.processEvents()
    else:
        # Single combined print job for all documents
        first_orientation = QPageLayout.Orientation.Portrait
        try:
            with pymupdf.open(items[0].path) as first_doc:
                if first_doc.page_count > 0:
                    first_orientation = _orientation_for_page(first_doc[0])
        except Exception:
            pass

        printer = _configure_printer(settings, f"Impression groupée ({total_files} PDF)")
        printer.setPageOrientation(first_orientation)
        painter = QPainter()
        if not painter.begin(printer):
            err = f"Impossible de démarrer l'impression sur « {settings.printer_name} »."
            for item in items:
                if on_file_finished:
                    on_file_finished(item, False, err)
            return 0, total_files, False

        first_page_global = True
        try:
            for file_idx, item in enumerate(items, start=1):
                if is_cancelled and is_cancelled():
                    cancelled = True
                    printer.abort()
                    break

                if on_file_started:
                    on_file_started(item, file_idx, total_files)
                QApplication.processEvents()

                try:
                    with pymupdf.open(item.path) as doc:
                        for page_idx in range(doc.page_count):
                            if is_cancelled and is_cancelled():
                                cancelled = True
                                printer.abort()
                                break

                            page = doc[page_idx]
                            if not first_page_global:
                                printer.setPageOrientation(_orientation_for_page(page))
                                if not printer.newPage():
                                    raise RuntimeError("Erreur lors du passage à la page suivante.")
                            first_page_global = False

                            img = _render_page_to_qimage(page, settings.dpi, settings.grayscale)
                            _draw_image_on_page(painter, img)

                            printed_pages += 1
                            if on_page_printed:
                                on_page_printed(printed_pages, total_pages, item.filename)
                            QApplication.processEvents()

                    if cancelled:
                        if on_file_finished:
                            on_file_finished(item, False, "Annulé")
                        break

                    printed_files += 1
                    if on_file_finished:
                        on_file_finished(item, True, "")
                    QApplication.processEvents()
                except Exception as exc:
                    error_files += 1
                    if on_file_finished:
                        on_file_finished(item, False, str(exc))
                    QApplication.processEvents()
        finally:
            if painter.isActive():
                painter.end()

    return printed_files, error_files, cancelled
