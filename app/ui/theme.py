"""Açık/koyu tema renkleri."""
from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap, QBrush, QPen
from PyQt6.QtCore import QRectF, Qt

from ..config import config
from ..winutil import accent_rgb, system_dark_mode


@dataclass
class Theme:
    dark: bool
    base: QColor
    base2: QColor
    text: QColor
    subtext: QColor
    border: QColor
    accent: QColor
    accent_text: QColor
    shadow: QColor


def current_theme() -> Theme:
    mode = config.get("theme", "auto")
    dark = system_dark_mode() if mode == "auto" else mode == "dark"
    accent = QColor(*accent_rgb())
    # çok açık/koyu vurgu renklerinde okunabilirliği koru
    if dark and accent.lightness() < 70:
        accent = accent.lighter(160)
    if not dark and accent.lightness() > 200:
        accent = accent.darker(150)
    accent_text = QColor(255, 255, 255) if accent.lightness() < 160 else QColor(20, 20, 20)
    if dark:
        return Theme(True, QColor(32, 32, 36, 242), QColor(44, 44, 50, 242), QColor(240, 240, 244),
                     QColor(165, 165, 175), QColor(255, 255, 255, 28), accent, accent_text,
                     QColor(0, 0, 0, 110))
    return Theme(False, QColor(251, 251, 253, 245), QColor(238, 238, 243, 245), QColor(24, 24, 28),
                 QColor(95, 95, 105), QColor(0, 0, 0, 30), accent, accent_text, QColor(0, 0, 0, 60))


def app_icon(size: int = 64) -> QIcon:
    icon = QIcon()
    for s in (16, 20, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(icon_pixmap(s))
    return icon


def icon_pixmap(size: int) -> QPixmap:
    """Dört dilimli pie menü şeklinde uygulama ikonu."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    m = size * 0.04
    rect = QRectF(m, m, size - 2 * m, size - 2 * m)
    colors = [QColor(0, 120, 215), QColor(16, 185, 129), QColor(245, 158, 11), QColor(239, 68, 68)]
    gap_pen = QPen(QColor(255, 255, 255, 0))
    p.setPen(gap_pen)
    for i, c in enumerate(colors):
        p.setBrush(QBrush(c))
        p.drawPie(rect, int((45 + i * 90) * 16), int(86 * 16))
    hole = size * 0.36
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    p.setBrush(QBrush(Qt.GlobalColor.black))
    p.drawEllipse(QRectF((size - hole) / 2, (size - hole) / 2, hole, hole))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    dot = size * 0.2
    p.setBrush(QBrush(QColor(255, 255, 255)))
    p.setPen(QPen(QColor(40, 40, 40, 160), max(1.0, size / 48)))
    p.drawEllipse(QRectF((size - dot) / 2, (size - dot) / 2, dot, dot))
    p.end()
    return pm
