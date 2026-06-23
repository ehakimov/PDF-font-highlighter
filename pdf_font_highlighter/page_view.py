"""PDF page canvas with font overlays."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QImage, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QWidget

from pdf_font_highlighter.font_colors import border_color, overlay_color
from pdf_font_highlighter.pdf_document import SpanInfo


@dataclass(frozen=True)
class PageCanvas:
    """Rendered page plus its text spans."""

    image: QImage
    spans: list[SpanInfo]


class PageView(QWidget):
    """Widget that paints all rendered PDF pages as one continuous strip."""

    PAGE_MARGIN = 24
    PAGE_GAP = 28

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pages: list[PageCanvas] = []
        self._page_tops: list[int] = []
        self._page_lefts: list[int] = []
        self._visible_fonts: set[str] = set()
        self._zoom = 1.0
        self.setMouseTracking(True)
        self.setAutoFillBackground(False)

    def set_pages(self, pages: list[PageCanvas], zoom: float) -> None:
        """Set all rendered pages and their span overlays."""
        self._pages = pages
        self._zoom = zoom
        self._visible_fonts = {
            span.font for page in self._pages for span in page.spans
        }
        self._recalculate_layout()
        self.updateGeometry()
        self.update()

    def set_visible_fonts(self, fonts: set[str]) -> None:
        """Update which font overlays should be painted."""
        self._visible_fonts = set(fonts)
        self.update()

    def clear(self) -> None:
        """Clear the currently displayed document."""
        self._pages = []
        self._page_tops = []
        self._page_lefts = []
        self._visible_fonts = set()
        self.setFixedSize(QSize(720, 920))
        self.update()

    def sizeHint(self) -> QSize:
        """Return the continuous canvas size."""
        if not self._pages:
            return QSize(720, 920)
        return self.size()

    def page_top(self, page_index: int) -> int:
        """Return the top Y coordinate for a rendered page."""
        if not self._page_tops:
            return 0
        return self._page_tops[max(0, min(page_index, len(self._page_tops) - 1))]

    def page_at_y(self, y: int) -> int:
        """Return the page index that is closest to the given canvas Y coordinate."""
        if not self._pages:
            return 0

        for index, top in enumerate(self._page_tops):
            bottom = top + self._pages[index].image.height()
            if y < bottom + self.PAGE_GAP // 2:
                return index
        return len(self._pages) - 1

    def paintEvent(self, event) -> None:  # noqa: ANN001 - Qt event signature
        """Paint the rendered pages and all enabled font overlays."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if not self._pages:
            painter.fillRect(self.rect(), Qt.GlobalColor.white)
            painter.setPen(Qt.GlobalColor.darkGray)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Open a PDF to inspect fonts")
            return

        painter.fillRect(self.rect(), Qt.GlobalColor.lightGray)

        exposed = event.rect()
        for page_index, page in enumerate(self._pages):
            left = self._page_lefts[page_index]
            top = self._page_tops[page_index]
            page_rect = QRectF(left, top, page.image.width(), page.image.height())

            if not page_rect.intersects(exposed):
                continue

            painter.fillRect(page_rect.adjusted(-1, -1, 1, 1), Qt.GlobalColor.white)
            painter.drawImage(left, top, page.image)

            for span in page.spans:
                if span.font not in self._visible_fonts:
                    continue

                rect = self._scaled_rect(span, page_index)
                painter.fillRect(rect, QBrush(overlay_color(span.font)))
                painter.setPen(QPen(border_color(span.font), max(1.0, self._zoom)))
                painter.drawRect(rect)

            painter.setPen(Qt.GlobalColor.darkGray)
            painter.drawText(left, top - 6, f"Page {page_index + 1}")

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Show font metadata for the span under the cursor."""
        span = self._span_at(event.position().toPoint())
        if not span:
            self.setToolTip("")
            return

        preview = span.text.replace("\n", " ").strip()
        if len(preview) > 120:
            preview = f"{preview[:117]}..."
        self.setToolTip(f"{span.font} | {span.size:.1f} pt\n{preview}")

    def _recalculate_layout(self) -> None:
        if not self._pages:
            self.setFixedSize(QSize(720, 920))
            return

        max_width = max(page.image.width() for page in self._pages)
        total_height = self.PAGE_MARGIN

        self._page_tops = []
        self._page_lefts = []
        for page in self._pages:
            self._page_tops.append(total_height)
            self._page_lefts.append(self.PAGE_MARGIN + (max_width - page.image.width()) // 2)
            total_height += page.image.height() + self.PAGE_GAP

        total_height += self.PAGE_MARGIN - self.PAGE_GAP
        self.setFixedSize(max_width + self.PAGE_MARGIN * 2, total_height)

    def _scaled_rect(self, span: SpanInfo, page_index: int) -> QRectF:
        x0, y0, x1, y1 = span.bbox
        left = self._page_lefts[page_index]
        top = self._page_tops[page_index]
        return QRectF(
            left + x0 * self._zoom,
            top + y0 * self._zoom,
            (x1 - x0) * self._zoom,
            (y1 - y0) * self._zoom,
        )

    def _span_at(self, point: QPoint) -> SpanInfo | None:
        for page_index in reversed(range(len(self._pages))):
            page = self._pages[page_index]
            for span in reversed(page.spans):
                if span.font in self._visible_fonts and self._scaled_rect(span, page_index).contains(point):
                    return span
        return None
