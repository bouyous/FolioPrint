from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pymupdf


@dataclass
class PdfDocumentItem:
    path: str
    filename: str
    page_count: int
    file_size: int
    sha256: str
    selected: bool = True
    status: str = "En attente"
    error_message: str = ""

    @property
    def size_label(self) -> str:
        size = float(self.file_size)
        for unit in ("o", "Ko", "Mo", "Go"):
            if size < 1024.0 or unit == "Go":
                if unit == "o":
                    return f"{int(size)} {unit}"
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{self.file_size} o"


def natural_sort_key(text: str) -> list[int | str]:
    """Sort strings with numbers in human order (e.g. fiche_2 before fiche_10)."""
    parts = re.split(r"(\d+)", text.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def compute_sha256(file_path: str) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def collect_pdfs_from_paths(paths: Iterable[str]) -> list[str]:
    """Expand files and folders into a naturally sorted list of unique PDF paths."""
    found: list[str] = []
    seen: set[str] = set()

    for raw in paths:
        p = Path(raw)
        if not p.exists():
            continue
        if p.is_file():
            if p.suffix.lower() == ".pdf":
                real = os.path.realpath(str(p))
                norm = os.path.normcase(real)
                if norm not in seen:
                    seen.add(norm)
                    found.append(real)
        elif p.is_dir():
            dir_pdfs = [
                os.path.realpath(str(child))
                for child in p.rglob("*")
                if child.is_file() and child.suffix.lower() == ".pdf"
            ]
            dir_pdfs.sort(key=lambda s: natural_sort_key(os.path.basename(s)))
            for pdf_path in dir_pdfs:
                norm = os.path.normcase(pdf_path)
                if norm not in seen:
                    seen.add(norm)
                    found.append(pdf_path)

    found.sort(key=lambda s: natural_sort_key(os.path.basename(s)))
    return found


def inspect_pdf(file_path: str) -> PdfDocumentItem:
    """Validate a PDF file and return its metadata + SHA-256 hash."""
    abs_path = os.path.realpath(file_path)
    filename = os.path.basename(abs_path)
    file_size = os.path.getsize(abs_path)
    sha256 = compute_sha256(abs_path)

    with pymupdf.open(abs_path) as doc:
        if doc.needs_pass:
            raise ValueError("Ce fichier PDF est protégé par un mot de passe.")
        page_count = doc.page_count
        if page_count <= 0:
            raise ValueError("Ce fichier PDF ne contient aucune page.")

    return PdfDocumentItem(
        path=abs_path,
        filename=filename,
        page_count=page_count,
        file_size=file_size,
        sha256=sha256,
    )
