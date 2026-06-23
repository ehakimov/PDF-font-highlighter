"""Legend panel for font colors and visibility toggles."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from pdf_font_highlighter.font_colors import color_for_font


class LegendPanel(QWidget):
    """Panel showing the font-color mapping for the current page."""

    visibleFontsChanged = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checkboxes: dict[str, QCheckBox] = {}
        self._font_visibility: dict[str, bool] = {}
        self._updating = False

        self._page_title = QLabel("Fonts on page")
        self._page_title.setStyleSheet("font-weight: 600;")

        select_all_button = QPushButton("All")
        select_all_button.clicked.connect(lambda: self._set_all_checked(True))

        select_none_button = QPushButton("None")
        select_none_button.clicked.connect(lambda: self._set_all_checked(False))

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(select_all_button)
        buttons_layout.addWidget(select_none_button)

        self._list_widget = QWidget()
        self._list_layout = QVBoxLayout(self._list_widget)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(6)
        self._list_layout.addStretch(1)

        self._document_widget = QWidget()
        self._document_layout = QVBoxLayout(self._document_widget)
        self._document_layout.setContentsMargins(0, 0, 0, 0)
        self._document_layout.setSpacing(6)
        self._document_layout.addStretch(1)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(12)
        scroll_layout.addWidget(self._list_widget)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        scroll_layout.addWidget(separator)

        document_title = QLabel("Fonts in document")
        document_title.setStyleSheet("font-weight: 600;")
        scroll_layout.addWidget(document_title)
        scroll_layout.addWidget(self._document_widget)
        scroll_layout.addStretch(1)

        scroll_area.setWidget(scroll_content)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        layout = QVBoxLayout(self)
        layout.addWidget(self._page_title)
        layout.addLayout(buttons_layout)
        layout.addWidget(scroll_area)

        self.setMinimumWidth(260)

    def set_current_page_fonts(self, page_number: int, fonts: list[str]) -> None:
        """Replace the current-page legend with the given font names."""
        self._updating = True
        self._checkboxes.clear()
        self._clear_list()
        self._page_title.setText(f"Fonts on page {page_number}")

        if not fonts:
            empty_label = QLabel("No text fonts found on this page.")
            empty_label.setWordWrap(True)
            empty_label.setStyleSheet("color: #666;")
            self._list_layout.addWidget(empty_label)
            self._list_layout.addStretch(1)
            self._updating = False
            self.visibleFontsChanged.emit(set())
            return

        for font in fonts:
            checkbox = QCheckBox(font)
            checkbox.setChecked(self._font_visibility.get(font, True))
            checkbox.stateChanged.connect(lambda _state: self._emit_visible_fonts())
            self._checkboxes[font] = checkbox

            swatch = QFrame()
            swatch.setFixedSize(18, 18)
            swatch.setFrameShape(QFrame.Shape.Box)
            swatch.setStyleSheet(f"background-color: {color_for_font(font).name()};")

            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            row_layout.addWidget(swatch, alignment=Qt.AlignmentFlag.AlignTop)
            row_layout.addWidget(checkbox, stretch=1)

            self._list_layout.addWidget(row)

        self._list_layout.addStretch(1)
        self._updating = False
        self._emit_visible_fonts()

    def set_document_font_pages(self, font_pages: dict[str, list[int]]) -> None:
        """Show all document fonts and page numbers where each font appears."""
        self._clear_document_list()

        if not font_pages:
            empty_label = QLabel("No text fonts found in this document.")
            empty_label.setWordWrap(True)
            empty_label.setStyleSheet("color: #666;")
            self._document_layout.addWidget(empty_label)
            self._document_layout.addStretch(1)
            return

        for font in sorted(font_pages, key=str.casefold):
            swatch = QFrame()
            swatch.setFixedSize(14, 14)
            swatch.setFrameShape(QFrame.Shape.Box)
            swatch.setStyleSheet(f"background-color: {color_for_font(font).name()};")

            pages = ", ".join(str(page) for page in font_pages[font])
            label = QLabel(f"{font}\nPages: {pages}")
            label.setWordWrap(True)

            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            row_layout.addWidget(swatch, alignment=Qt.AlignmentFlag.AlignTop)
            row_layout.addWidget(label, stretch=1)

            self._document_layout.addWidget(row)

        self._document_layout.addStretch(1)

    def _clear_list(self) -> None:
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _clear_document_list(self) -> None:
        while self._document_layout.count():
            item = self._document_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _set_all_checked(self, checked: bool) -> None:
        self._updating = True
        for checkbox in self._checkboxes.values():
            checkbox.setChecked(checked)
        self._updating = False
        self._emit_visible_fonts()

    def _emit_visible_fonts(self) -> None:
        if self._updating:
            return

        for font, checkbox in self._checkboxes.items():
            self._font_visibility[font] = checkbox.isChecked()

        visible_fonts = {
            font for font, checkbox in self._checkboxes.items() if checkbox.isChecked()
        }
        self.visibleFontsChanged.emit(visible_fonts)
