"""Deterministic colors for PDF font names."""

from __future__ import annotations

import hashlib

from PySide6.QtGui import QColor


def color_for_font(font_name: str) -> QColor:
    """Return a stable, readable color for a font name."""
    digest = hashlib.sha256(font_name.encode("utf-8")).digest()
    hue_seed = int.from_bytes(digest[:4], byteorder="big")
    hue = hue_seed % 360

    return QColor.fromHsv(hue, 185, 230)


def overlay_color(font_name: str, alpha: int = 44) -> QColor:
    """Return a transparent fill color for a font overlay."""
    color = QColor(color_for_font(font_name))
    color.setAlpha(alpha)
    return color


def border_color(font_name: str, alpha: int = 220) -> QColor:
    """Return a visible outline color for a font overlay."""
    color = QColor(color_for_font(font_name))
    color.setAlpha(alpha)
    return color
