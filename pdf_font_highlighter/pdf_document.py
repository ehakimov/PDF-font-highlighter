"""PDF loading, rendering, and text-span extraction."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import fitz
from PySide6.QtGui import QImage


@dataclass(frozen=True)
class SpanInfo:
    """Text span metadata extracted from a PDF page."""

    text: str
    font: str
    size: float
    bbox: tuple[float, float, float, float]
    flags: int


class PdfDocument:
    """Small wrapper around PyMuPDF for the UI layer."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._doc = fitz.open(self.path)

    @property
    def page_count(self) -> int:
        """Return the number of pages in the PDF."""
        return self._doc.page_count

    @property
    def title(self) -> str:
        """Return a display title for the document."""
        metadata_title = (self._doc.metadata or {}).get("title") or ""
        return metadata_title.strip() or self.path.name

    def close(self) -> None:
        """Close the underlying PDF document."""
        self._doc.close()

    def render_page(self, page_index: int, zoom: float) -> QImage:
        """Render a PDF page to a QImage at the requested zoom."""
        page = self._doc[page_index]
        matrix = fitz.Matrix(zoom, zoom)
        pixmap = page.get_pixmap(matrix=matrix, alpha=False, annots=True)

        image = QImage(
            pixmap.samples,
            pixmap.width,
            pixmap.height,
            pixmap.stride,
            QImage.Format.Format_RGB888,
        )
        return image.copy()

    def spans_for_page(self, page_index: int) -> list[SpanInfo]:
        """Extract text spans with font names and PDF-space bounding boxes."""
        page = self._doc[page_index]
        page_text = page.get_text("dict")
        spans: list[SpanInfo] = []

        for block in page_text.get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "")
                    font = span.get("font", "")
                    bbox = span.get("bbox")

                    if not text.strip() or not font or not bbox:
                        continue

                    spans.append(
                        SpanInfo(
                            text=text,
                            font=font,
                            size=float(span.get("size", 0.0)),
                            bbox=tuple(float(value) for value in bbox),
                            flags=int(span.get("flags", 0)),
                        )
                    )

        return spans

    @staticmethod
    def fonts_from_spans(spans: Iterable[SpanInfo]) -> list[str]:
        """Return sorted unique font names from text spans."""
        return sorted({span.font for span in spans}, key=str.casefold)
