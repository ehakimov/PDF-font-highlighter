"""Main window for the PDF Font Highlighter application."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QCloseEvent, QDragEnterEvent, QDropEvent, QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QToolBar,
)

from pdf_font_highlighter.legend_panel import LegendPanel
from pdf_font_highlighter.page_view import PageCanvas, PageView
from pdf_font_highlighter.pdf_document import PdfDocument


class PageSpinBox(QSpinBox):
    """Page selector where down means moving forward through the document."""

    def stepBy(self, steps: int) -> None:
        """Invert the default spinbox arrows: down goes to the next page."""
        super().stepBy(-steps)


class MainWindow(QMainWindow):
    """Application shell for inspecting fonts in PDF files."""

    MIN_ZOOM = 0.5
    MAX_ZOOM = 4.0
    ZOOM_STEP = 0.25

    def __init__(self) -> None:
        super().__init__()
        self._document: PdfDocument | None = None
        self._page_index = 0
        self._zoom = 1.5
        self._font_count = 0
        self._span_count = 0
        self._syncing_scroll = False
        self._page_fonts: list[list[str]] = []
        self._font_pages: dict[str, list[int]] = {}

        self.setWindowTitle("PDF Font Highlighter")
        self.resize(1280, 900)
        self.setAcceptDrops(True)

        self._page_view = PageView()
        self._legend_panel = LegendPanel()
        self._legend_panel.visibleFontsChanged.connect(self._page_view.set_visible_fonts)

        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(False)
        self._scroll_area.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._scroll_area.setWidget(self._page_view)
        self._scroll_area.verticalScrollBar().valueChanged.connect(
            self._scroll_position_changed
        )

        splitter = QSplitter()
        splitter.addWidget(self._scroll_area)
        splitter.addWidget(self._legend_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        self.setCentralWidget(splitter)

        self._create_toolbar()
        self._update_actions()
        self.statusBar().showMessage("Open a PDF or drag one into the window.")

    def open_pdf(self, path: str | Path) -> None:
        """Open a PDF document and display its first page."""
        pdf_path = Path(path)
        if pdf_path.suffix.lower() != ".pdf":
            QMessageBox.warning(self, "Unsupported file", "Please choose a PDF file.")
            return

        try:
            new_document = PdfDocument(pdf_path)
        except Exception as exc:  # noqa: BLE001 - show readable UI error
            QMessageBox.critical(self, "Could not open PDF", str(exc))
            return

        if new_document.page_count == 0:
            new_document.close()
            QMessageBox.warning(self, "Empty PDF", "The selected PDF has no pages.")
            return

        if self._document is not None:
            self._document.close()

        self._document = new_document
        self._page_index = 0
        self._page_spin.setMaximum(self._document.page_count)
        self._page_spin.setEnabled(True)
        self._render_document(scroll_to_page=0)
        self.setWindowTitle(f"{self._document.title} - PDF Font Highlighter")

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Accept drag events that contain local PDF files."""
        if self._first_pdf_from_drop(event):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        """Open the dropped PDF file."""
        pdf_path = self._first_pdf_from_drop(event)
        if pdf_path:
            self.open_pdf(pdf_path)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Close the PDF before the application exits."""
        if self._document is not None:
            self._document.close()
        super().closeEvent(event)

    def _create_toolbar(self) -> None:
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self._open_action = QAction("Open PDF", self)
        self._open_action.setShortcut(QKeySequence.StandardKey.Open)
        self._open_action.triggered.connect(self._choose_pdf)
        toolbar.addAction(self._open_action)
        toolbar.addSeparator()

        self._previous_action = QAction("Previous", self)
        self._previous_action.setShortcuts(
            [
                QKeySequence(Qt.Key.Key_Up),
                QKeySequence(Qt.Key.Key_PageUp),
            ]
        )
        self._previous_action.triggered.connect(self._previous_page)
        toolbar.addAction(self._previous_action)

        self._next_action = QAction("Next", self)
        self._next_action.setShortcuts(
            [
                QKeySequence(Qt.Key.Key_Down),
                QKeySequence(Qt.Key.Key_PageDown),
            ]
        )
        self._next_action.triggered.connect(self._next_page)
        toolbar.addAction(self._next_action)

        toolbar.addWidget(QLabel("Page "))
        self._page_spin = PageSpinBox()
        self._page_spin.setMinimum(1)
        self._page_spin.setMaximum(1)
        self._page_spin.setEnabled(False)
        self._page_spin.valueChanged.connect(self._page_spin_changed)
        toolbar.addWidget(self._page_spin)

        self._page_total_label = QLabel(" / 0")
        toolbar.addWidget(self._page_total_label)
        toolbar.addSeparator()

        self._zoom_out_action = QAction("Zoom Out", self)
        self._zoom_out_action.setShortcut(QKeySequence.StandardKey.ZoomOut)
        self._zoom_out_action.triggered.connect(self._zoom_out)
        toolbar.addAction(self._zoom_out_action)

        self._zoom_in_action = QAction("Zoom In", self)
        self._zoom_in_action.setShortcut(QKeySequence.StandardKey.ZoomIn)
        self._zoom_in_action.triggered.connect(self._zoom_in)
        toolbar.addAction(self._zoom_in_action)

        self._reset_zoom_action = QAction("Reset Zoom", self)
        self._reset_zoom_action.triggered.connect(self._reset_zoom)
        toolbar.addAction(self._reset_zoom_action)

        self._zoom_label = QLabel()
        toolbar.addWidget(self._zoom_label)

    def _choose_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open PDF",
            str(Path.home()),
            "PDF files (*.pdf)",
        )
        if path:
            self.open_pdf(path)

    def _render_document(self, scroll_to_page: int | None = None) -> None:
        if self._document is None:
            return

        pages: list[PageCanvas] = []
        all_spans = []
        self._page_fonts = []
        font_page_sets: dict[str, set[int]] = {}
        for page_index in range(self._document.page_count):
            image = self._document.render_page(page_index, self._zoom)
            spans = self._document.spans_for_page(page_index)
            pages.append(PageCanvas(image=image, spans=spans))
            all_spans.extend(spans)
            page_fonts = self._document.fonts_from_spans(spans)
            self._page_fonts.append(page_fonts)
            for font in page_fonts:
                font_page_sets.setdefault(font, set()).add(page_index + 1)

        fonts = self._document.fonts_from_spans(all_spans)
        self._font_pages = {
            font: sorted(page_numbers) for font, page_numbers in font_page_sets.items()
        }
        self._font_count = len(fonts)
        self._span_count = len(all_spans)

        self._page_view.set_pages(pages, self._zoom)
        self._legend_panel.set_document_font_pages(self._font_pages)
        self._update_current_page_fonts()

        self._page_spin.blockSignals(True)
        self._page_spin.setValue(self._page_index + 1)
        self._page_spin.blockSignals(False)

        self._page_total_label.setText(f" / {self._document.page_count}")
        self._update_status()
        self._update_actions()

        if scroll_to_page is not None:
            self._scroll_to_page(scroll_to_page)

    def _update_status(self) -> None:
        if self._document is None:
            return

        self.statusBar().showMessage(
            f"Page {self._page_index + 1} of {self._document.page_count} | "
            f"{self._font_count} font(s), {self._span_count} text span(s)"
        )

    def _update_current_page_fonts(self) -> None:
        if not self._page_fonts:
            self._legend_panel.set_current_page_fonts(self._page_index + 1, [])
            return

        self._legend_panel.set_current_page_fonts(
            self._page_index + 1,
            self._page_fonts[self._page_index],
        )

    def _page_spin_changed(self, value: int) -> None:
        if self._document is None:
            return

        new_index = value - 1
        if new_index != self._page_index:
            self._page_index = new_index
            self._scroll_to_page(self._page_index)
            self._update_current_page_fonts()
            self._update_actions()
            self._update_status()

    def _previous_page(self) -> None:
        if self._document is None or self._page_index <= 0:
            return

        self._page_index -= 1
        self._scroll_to_page(self._page_index)
        self._update_current_page_fonts()
        self._update_actions()
        self._update_status()

    def _next_page(self) -> None:
        if self._document is None or self._page_index >= self._document.page_count - 1:
            return

        self._page_index += 1
        self._scroll_to_page(self._page_index)
        self._update_current_page_fonts()
        self._update_actions()
        self._update_status()

    def _zoom_in(self) -> None:
        self._set_zoom(self._zoom + self.ZOOM_STEP)

    def _zoom_out(self) -> None:
        self._set_zoom(self._zoom - self.ZOOM_STEP)

    def _reset_zoom(self) -> None:
        self._set_zoom(1.5)

    def _set_zoom(self, zoom: float) -> None:
        clamped_zoom = min(self.MAX_ZOOM, max(self.MIN_ZOOM, round(zoom, 2)))
        if clamped_zoom == self._zoom:
            return

        self._zoom = clamped_zoom
        self._render_document(scroll_to_page=self._page_index)

    def _scroll_to_page(self, page_index: int) -> None:
        self._syncing_scroll = True
        self._scroll_area.verticalScrollBar().setValue(self._page_view.page_top(page_index))
        self._syncing_scroll = False

    def _scroll_position_changed(self, value: int) -> None:
        if self._document is None or self._syncing_scroll:
            return

        viewport_y = value + max(1, self._scroll_area.viewport().height() // 4)
        new_index = self._page_view.page_at_y(viewport_y)
        if new_index == self._page_index:
            return

        self._page_index = new_index
        self._page_spin.blockSignals(True)
        self._page_spin.setValue(self._page_index + 1)
        self._page_spin.blockSignals(False)
        self._update_current_page_fonts()
        self._update_actions()
        self._update_status()

    def _update_actions(self) -> None:
        has_document = self._document is not None
        page_count = self._document.page_count if self._document is not None else 0

        self._previous_action.setEnabled(has_document and self._page_index > 0)
        self._next_action.setEnabled(has_document and self._page_index < page_count - 1)
        self._zoom_in_action.setEnabled(has_document and self._zoom < self.MAX_ZOOM)
        self._zoom_out_action.setEnabled(has_document and self._zoom > self.MIN_ZOOM)
        self._reset_zoom_action.setEnabled(has_document and self._zoom != 1.5)
        self._zoom_label.setText(f"  {int(self._zoom * 100)}%")

    @staticmethod
    def _first_pdf_from_drop(event: QDragEnterEvent | QDropEvent) -> Path | None:
        if not event.mimeData().hasUrls():
            return None

        for url in event.mimeData().urls():
            if not url.isLocalFile():
                continue
            path = Path(url.toLocalFile())
            if path.suffix.lower() == ".pdf":
                return path
        return None
