#!/usr/bin/env python3
"""Paksoft look & motion, ported from paksofts.com (its /services pages):

- PageHeader      overline (short rule + small uppercase label) + light display heading
- IconChip        tinted rounded square with a Heroicon (the service-icon chips on the site)
- HeroCard        white card with a subtle crescent (the site's `crescent-subtle` decoration)
- OrbitHero       the services-hero animation: slowly rotating rings, a pulsing hub, six floating cards
- fade_in         the site's fade-in entrance (opacity, decelerate easing)
"""

import math
import time
from typing import List, Optional, Tuple

from PyQt6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QBrush, QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen
)
from PyQt6.QtWidgets import (
    QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget
)

from gui.styles import icons
from gui.styles.theme import Theme


# ------------------------------------------------------------------ motion
def fade_in(widget: QWidget, duration: int = 380, delay: int = 0):
    """Fade a widget in (the site's 'fade-in var(--duration-long) decelerate')."""
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    animation = QPropertyAnimation(effect, b"opacity", widget)
    animation.setDuration(duration)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    animation.finished.connect(lambda: widget.setGraphicsEffect(None))   # no lingering offscreen rendering
    widget._fade_animation = animation                                    # keep a reference alive
    if delay:
        QTimer.singleShot(delay, animation.start)
    else:
        animation.start()


def crescent_path(cx: float, cy: float, radius: float, bite: float = 0.8, shift: float = 0.42) -> QPainterPath:
    """Crescent like the site's logo mark: a disc with a smaller disc cut from one side."""
    disc = QPainterPath()
    disc.addEllipse(QPointF(cx, cy), radius, radius)
    cut = QPainterPath()
    cut.addEllipse(QPointF(cx + radius * shift, cy), radius * bite, radius * bite)
    return disc.subtracted(cut)


# ------------------------------------------------------------------ widgets
class PageHeader(QWidget):
    """Overline + large light heading (+ optional muted second line and subtitle), like the site's page heroes."""

    def __init__(self, overline: str, title: str, accent: str = "", subtitle: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        c = Theme.get_colors()
        self.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(10)
        rule = QFrame()
        rule.setFixedSize(26, 2)
        rule.setStyleSheet(f"background: {c.text_primary}; border: none;")
        self._overline = QLabel(overline.upper())
        self._overline.setStyleSheet(
            f"color: {c.text_muted}; font-size: 11px; font-weight: 500; letter-spacing: 1.8px; background: transparent;")
        top.addWidget(rule)
        top.addWidget(self._overline)
        top.addStretch()
        layout.addLayout(top)

        self._title = QLabel(title)
        self._title.setStyleSheet(
            f"color: {c.text_primary}; font-size: 32px; font-weight: 300; letter-spacing: -0.6px; background: transparent;")
        layout.addWidget(self._title)
        self._accent = QLabel(accent)
        self._accent.setStyleSheet(
            f"color: {c.text_muted}; font-size: 32px; font-weight: 300; letter-spacing: -0.6px; background: transparent;")
        self._accent.setVisible(bool(accent))
        layout.addWidget(self._accent)
        self._subtitle = QLabel(subtitle)
        self._subtitle.setWordWrap(True)
        self._subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px; background: transparent; padding-top: 2px;")
        self._subtitle.setVisible(bool(subtitle))
        layout.addWidget(self._subtitle)

    def set_title(self, title: str, accent: str = ""):
        self._title.setText(title)
        self._accent.setText(accent)
        self._accent.setVisible(bool(accent))

    def set_subtitle(self, text: str):
        self._subtitle.setText(text)
        self._subtitle.setVisible(bool(text))


def section_label(text: str) -> QWidget:
    """Small section heading in the site's overline style: short rule + uppercase label."""
    c = Theme.get_colors()
    box = QWidget()
    box.setStyleSheet("background: transparent;")
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 8, 0, 0)
    row.setSpacing(10)
    rule = QFrame()
    rule.setFixedSize(22, 2)
    rule.setStyleSheet(f"background: {c.text_primary}; border: none;")
    label = QLabel(text.upper())
    label.setStyleSheet(
        f"color: {c.text_secondary}; font-size: 11px; font-weight: 600; letter-spacing: 1.8px; background: transparent;")
    row.addWidget(rule)
    row.addWidget(label)
    row.addStretch()
    return box


class IconChip(QLabel):
    """Rounded square with a soft tint of `color` and a Heroicon in that colour."""

    def __init__(self, name: str, color: str, size: int = 44, icon_size: int = 22, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"background: {Theme.tint(color, 0.10)}; border: none; border-radius: {size // 4}px;")
        self.setPixmap(icons.pixmap(name, color, icon_size, 1.6))


class HeroCard(QFrame):
    """White card with hairline border and a barely-there crescent, like the site's hero sections."""

    def __init__(self, parent: Optional[QWidget] = None, radius: int = 20):
        super().__init__(parent)
        self._radius = radius
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, _event):
        c = Theme.get_colors()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip = QPainterPath()
        clip.addRoundedRect(rect, self._radius, self._radius)
        p.setClipPath(clip)
        p.fillPath(clip, QColor(c.bg_secondary))
        # crescent-subtle (opacity .08 on the site): large, partly off the top-right corner
        p.fillPath(crescent_path(rect.right() - 40, rect.top() + 30, 150, bite=0.82, shift=0.30), QColor(26, 26, 26, 14))
        p.setClipping(False)
        p.setPen(QPen(QColor(c.border_light), 1))
        p.drawRoundedRect(rect, self._radius, self._radius)


class OrbitHero(QWidget):
    """The /services hero animation: concentric rings rotating once a minute (outer one dashed), a pulsing dark hub with the
    crescent, and six cards on an orbit that fade/scale in one after another and float up and down. Hover enlarges a card."""

    CARDS: List[Tuple[str, str, str]] = [
        ("Search", "MagnifyingGlass", "#0e7c7b"),
        ("Match", "Sparkles", "#c4572e"),
        ("Inbox", "InboxArrowDown", "#1a3a6b"),
        ("Alerts", "Bell", "#b9770e"),
        ("Apply", "Briefcase", "#095d5c"),
        ("Track", "ChartPie", "#333333"),
    ]
    DESIGN = 420.0   # the site's container is max-w-[420px]

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self._t0 = time.monotonic()
        self._hover = -1
        self._hover_scale = [1.0] * len(self.CARDS)
        self._hit: List[Tuple[QRectF, int]] = []
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self.update)

    def showEvent(self, event):
        self._t0 = time.monotonic()
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()               # no CPU use while another page is showing
        super().hideEvent(event)

    def mouseMoveEvent(self, event):
        pos = event.position()
        self._hover = next((i for rect, i in self._hit if rect.contains(pos)), -1)
        self.setCursor(Qt.CursorShape.PointingHandCursor if self._hover >= 0 else Qt.CursorShape.ArrowCursor)

    def leaveEvent(self, event):
        self._hover = -1
        super().leaveEvent(event)

    # ------------------------------------------------------------------ painting
    @staticmethod
    def _ease(x: float) -> float:
        x = max(0.0, min(1.0, x))
        return 1 - (1 - x) ** 3

    def paintEvent(self, _event):
        t = time.monotonic() - self._t0
        c = Theme.get_colors()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        side = min(self.width(), self.height())
        u = side / self.DESIGN
        cx, cy = self.width() / 2, self.height() / 2

        # soft crescent behind everything (as in the site artwork)
        p.fillPath(crescent_path(cx + 70 * u, cy - 30 * u, 150 * u, bite=0.88, shift=0.30), QColor(26, 26, 26, 12))

        # orbit guide + the three rings (rotate 360 deg in 60 s)
        p.setPen(QPen(QColor(26, 26, 26, 22), 1, Qt.PenStyle.DashLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), 140 * u, 140 * u)
        p.save()
        p.translate(cx, cy)
        p.rotate((t / 60.0) * 360.0)
        for radius, alpha, dashed in ((96, 40, False), (80, 28, False), (64, 46, True)):
            pen = QPen(QColor(26, 26, 26, alpha), 1)
            if dashed:
                pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.drawEllipse(QPointF(0, 0), radius * u, radius * u)
        p.restore()

        # hub: dark rounded square with the crescent, pulsing (scale 1 -> 1.05 -> 1 every 3 s)
        pulse = 1.0 + 0.05 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0))
        half = 40 * u * pulse
        hub = QRectF(cx - half, cy - half, half * 2, half * 2)
        for i, alpha in enumerate((10, 8, 6)):                      # soft shadow
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(hub.adjusted(-i * 4 * u, -i * 2 * u, i * 4 * u, i * 8 * u), 20 * u, 20 * u)
        gradient = QLinearGradient(hub.topLeft(), hub.bottomRight())
        gradient.setColorAt(0, QColor("#1a1a1a"))
        gradient.setColorAt(1, QColor("#3a3a3a"))
        p.setBrush(QBrush(gradient))
        p.drawRoundedRect(hub, 18 * u * pulse, 18 * u * pulse)
        p.fillPath(crescent_path(cx - 3 * u, cy, 21 * u * pulse, bite=0.80, shift=0.46), QColor("#ffffff"))

        # floating cards
        font = QFont(self.font())
        font.setPixelSize(max(10, int(12.5 * u)))
        font.setWeight(QFont.Weight.Medium)
        metrics = QFontMetrics(font)
        self._hit = []
        for i, (label, icon_name, color) in enumerate(self.CARDS):
            appear = self._ease((t - i * 0.1) / 0.5)
            if appear <= 0:
                continue
            target = 1.1 if i == self._hover else 1.0
            self._hover_scale[i] += (target - self._hover_scale[i]) * 0.22
            angle = math.radians(i * 60)
            bob = (-8 if i % 2 == 0 else 8) * u * math.sin(2 * math.pi * t / (3 + 0.5 * i))
            px, py = cx + math.cos(angle) * 140 * u, cy + math.sin(angle) * 140 * u + bob
            chip = 30 * u
            width = 12 * u + chip + 8 * u + metrics.horizontalAdvance(label) + 12 * u
            height = chip + 14 * u
            scale = appear * self._hover_scale[i]
            p.save()
            p.translate(px, py)
            p.scale(scale, scale)
            p.setOpacity(appear)
            body = QRectF(-width / 2, -height / 2, width, height)
            for k, alpha in enumerate((10, 7, 4)):                  # shadow-lg
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 0, 0, alpha))
                p.drawRoundedRect(body.adjusted(-k * 2, k * 1, k * 2, k * 5), 14 * u, 14 * u)
            p.setBrush(QColor(255, 255, 255, 245))
            p.setPen(QPen(QColor(c.border_light), 1))
            p.drawRoundedRect(body, 14 * u, 14 * u)
            chip_rect = QRectF(body.left() + 8 * u, body.top() + 7 * u, chip, chip)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(chip_rect, 9 * u, 9 * u)
            icon_px = icons.pixmap(icon_name, "#ffffff", 20, 1.7)
            side_px = chip * 0.62
            p.drawPixmap(QRectF(chip_rect.center().x() - side_px / 2, chip_rect.center().y() - side_px / 2, side_px, side_px),
                         icon_px, QRectF(icon_px.rect()))
            p.setFont(font)
            p.setPen(QColor(c.text_primary))
            p.drawText(QRectF(chip_rect.right() + 8 * u, body.top(), width, height),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)
            p.restore()
            on_screen = QRectF(px - width * scale / 2, py - height * scale / 2, width * scale, height * scale)
            self._hit.append((on_screen, i))
