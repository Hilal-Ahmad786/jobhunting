#!/usr/bin/env python3
"""Heroicons (the same outline set paksofts.com uses), recoloured on demand."""

from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

ICON_DIR = Path(__file__).resolve().parent.parent / "resources" / "icons" / "heroicons"


@lru_cache(maxsize=512)
def pixmap(name: str, color: str = "#1a1a1a", size: int = 20, stroke: float = 1.5, dpr: int = 2) -> QPixmap:
    """Crisp (retina-ready) pixmap of an icon, e.g. pixmap('MagnifyingGlass', '#0e7c7b', 20)."""
    path = ICON_DIR / f"{name}.svg"
    px = QPixmap(size * dpr, size * dpr)
    px.setDevicePixelRatio(dpr)
    px.fill(Qt.GlobalColor.transparent)
    try:
        svg = path.read_text().replace("currentColor", color).replace('stroke-width="1.5"', f'stroke-width="{stroke}"')
    except OSError:
        return px
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    painter = QPainter(px)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return px


def icon(name: str, color: str = "#1a1a1a", size: int = 20, stroke: float = 1.5, disabled_color: str = "#c9c9c9") -> QIcon:
    qicon = QIcon()
    qicon.addPixmap(pixmap(name, color, size, stroke), QIcon.Mode.Normal)
    qicon.addPixmap(pixmap(name, disabled_color, size, stroke), QIcon.Mode.Disabled)
    return qicon
