"""PDF validation, SHA-256 hashing, and PyMuPDF page-image rendering."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz


class PDFValidationError(ValueError):
    """Raised when an uploaded file is not a valid or supported PDF."""


@dataclass(frozen=True)
class RenderedPage:
    """Metadata for a single rendered PDF page image."""

    page_number: int
    image_path: Path
    plain_text_baseline: str


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base = Path(filename or "document.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "document.pdf"


def compute_sha256(content: bytes) -> str:
    """Compute hex SHA-256 digest for duplicate detection."""
    return hashlib.sha256(content).hexdigest()


def validate_pdf_bytes(content: bytes, max_size_mb: int = 25) -> None:
    """Validate non-empty size, max upload size, and PDF magic header."""
    if not content:
        raise PDFValidationError("Uploaded file is empty.")
    max_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise PDFValidationError(
            f"File exceeds maximum allowed size of {max_size_mb} MB."
        )
    if not content.lstrip().startswith(b"%PDF-"):
        raise PDFValidationError("Invalid PDF header: file does not start with %PDF-.")


def render_pdf_pages(
    pdf_path: Path,
    output_dir: Path,
    dpi: int = 150,
) -> list[RenderedPage]:
    """Render every page of a PDF to PNG images and capture baseline plain text.

    Note: `plain_text_baseline` is stored strictly for Milestone 6 baseline
    comparison and is never used as a substitute for Patram 1.5 image extraction.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        doc = fitz.open(pdf_path)
    except Exception as exc:
        raise PDFValidationError(f"Failed to open corrupted PDF: {exc}") from exc

    try:
        if doc.page_count == 0:
            raise PDFValidationError("PDF contains zero pages.")

        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        rendered: list[RenderedPage] = []

        for idx in range(doc.page_count):
            page_num = idx + 1
            page = doc.load_page(idx)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            image_path = output_dir / f"page_{page_num:04d}.png"
            pix.save(str(image_path))
            plain_text = page.get_text("text") or ""
            rendered.append(
                RenderedPage(
                    page_number=page_num,
                    image_path=image_path,
                    plain_text_baseline=plain_text.strip(),
                )
            )
        return rendered
    except PDFValidationError:
        raise
    except Exception as exc:
        raise PDFValidationError(f"Failed while rendering PDF pages: {exc}") from exc
    finally:
        doc.close()
