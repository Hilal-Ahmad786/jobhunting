#!/usr/bin/env python3
"""Paksoft brand assets: Inter font, logo, app icon (same files as paksofts.com)."""

from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QFont, QFontDatabase, QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

RES = Path(__file__).resolve().parent.parent / "resources"
BRAND = RES / "brand"


def load_fonts() -> bool:
    """Register the bundled Inter weights (absolute paths: Qt fails on relative ones on macOS)."""
    loaded = False
    for ttf in sorted((RES / "fonts").glob("Inter-*.ttf")):
        loaded = QFontDatabase.addApplicationFont(str(ttf.resolve())) >= 0 or loaded
    return loaded


def apply_app_font(app) -> None:
    if load_fonts():
        font = QFont("Inter")
        font.setPixelSize(13)
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        app.setFont(font)


@lru_cache(maxsize=8)
def logo_pixmap(height: int = 28, white: bool = False, dpr: int = 2) -> QPixmap:
    """The PakSoft wordmark with the crescent (black for light surfaces, white for dark ones)."""
    src = QPixmap(str(BRAND / ("paksoft-logo-white.png" if white else "paksoft-logo.png")))
    scaled = src.scaledToHeight(height * dpr, Qt.TransformationMode.SmoothTransformation)
    scaled.setDevicePixelRatio(dpr)
    return scaled


@lru_cache(maxsize=1)
def app_icon() -> QIcon:
    """Crescent mark (the site's rounded avatar) for the dock, window and tray."""
    svg = QSvgRenderer(str(BRAND / "crescent-round.svg"))
    icon = QIcon()
    for size in (16, 32, 64, 128, 256, 512):
        px = QPixmap(size, size)
        px.fill(Qt.GlobalColor.transparent)
        painter = QPainter(px)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        svg.render(painter, QRectF(0, 0, size, size))
        painter.end()
        icon.addPixmap(px)
    return icon
