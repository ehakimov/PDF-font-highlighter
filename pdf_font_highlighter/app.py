"""Application entry point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from pdf_font_highlighter.main_window import MainWindow


def main() -> int:
    """Run the PDF Font Highlighter application."""
    app = QApplication(sys.argv)
    app.setApplicationDisplayName("PDF Font Highlighter")
    app.setOrganizationName("PDF Font Highlighter")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
