#!/usr/bin/env python3
"""
Modern Base Widgets for Job Hunter Bot

Custom reusable widgets with modern glassmorphism design:
- LoadingSpinner - Smooth animated loading indicator
- StatusIndicator - Animated status dots
- CollapsibleSection - Expandable panels with smooth transitions
- TagWidget - Modern skill/keyword tags
- SalaryRangeSlider - Dual-handle salary filter
- MatchScoreGauge - Circular progress gauge
- Card - Modern card with shadow effects
- Badge - Status/count chips
- ProgressIndicator - Step wizard progress
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSizePolicy, QSlider, QLineEdit, QCompleter,
    QGraphicsDropShadowEffect, QApplication
)
from PyQt6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    pyqtSignal, QSize, QPoint, QStringListModel
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont,
    QPainterPath, QConicalGradient, QLinearGradient
)
from typing import List, Optional
import math

from gui.styles.theme import Theme, StyleSheets


class LoadingSpinner(QWidget):
    """Modern animated loading spinner with gradient"""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        size: int = 32,
        line_width: int = 3,
        color: str = None
    ):
        super().__init__(parent)

        self._size = size
        self._line_width = line_width
        self._color = color or Theme.get_colors().primary
        self._angle = 0
        self._is_spinning = False

        self.setFixedSize(size, size)

        # Animation timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._rotate)

    def start(self):
        """Start the spinner animation"""
        self._is_spinning = True
        self._timer.start(16)  # ~60 FPS
        self.show()

    def stop(self):
        """Stop the spinner animation"""
        self._is_spinning = False
        self._timer.stop()
        self.hide()

    def _rotate(self):
        """Rotate the spinner"""
        self._angle = (self._angle + 8) % 360
        self.update()

    def paintEvent(self, event):
        """Paint the spinner with gradient"""
        if not self._is_spinning:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Calculate center and radius
        center_x = self.width() // 2
        center_y = self.height() // 2
        radius = (min(self.width(), self.height()) - self._line_width) // 2

        # Create gradient
        gradient = QConicalGradient(center_x, center_y, -self._angle)
        c = Theme.get_colors()
        gradient.setColorAt(0, QColor(c.primary))
        gradient.setColorAt(0.5, QColor(c.primary_light))
        gradient.setColorAt(1, Qt.GlobalColor.transparent)

        # Draw arc
        pen = QPen(QBrush(gradient), self._line_width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(
            center_x - radius, center_y - radius,
            radius * 2, radius * 2,
            0, 300 * 16
        )

    @property
    def is_spinning(self) -> bool:
        return self._is_spinning


class StatusIndicator(QWidget):
    """Modern animated status indicator"""

    class Status:
        OFFLINE = "offline"
        IDLE = "idle"
        ACTIVE = "active"
        SUCCESS = "success"
        WARNING = "warning"
        ERROR = "error"

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        size: int = 12,
        status: str = Status.IDLE
    ):
        super().__init__(parent)

        self._size = size
        self._status = status
        self._pulse = False
        self._pulse_opacity = 1.0

        self.setFixedSize(size + 8, size + 8)

        # Pulse animation timer
        self._pulse_timer = QTimer(self)
        self._pulse_timer.timeout.connect(self._update_pulse)
        self._pulse_direction = -1

    def set_status(self, status: str, pulse: bool = False):
        """Set the status"""
        self._status = status
        self._pulse = pulse

        if pulse and not self._pulse_timer.isActive():
            self._pulse_timer.start(40)
        elif not pulse and self._pulse_timer.isActive():
            self._pulse_timer.stop()
            self._pulse_opacity = 1.0

        self.update()

    def _update_pulse(self):
        """Update pulse animation"""
        self._pulse_opacity += self._pulse_direction * 0.06

        if self._pulse_opacity <= 0.4:
            self._pulse_direction = 1
        elif self._pulse_opacity >= 1.0:
            self._pulse_direction = -1

        self.update()

    def _get_color(self) -> QColor:
        """Get color for current status"""
        c = Theme.get_colors()
        colors = {
            self.Status.OFFLINE: QColor(c.text_muted),
            self.Status.IDLE: QColor(c.secondary),
            self.Status.ACTIVE: QColor(c.primary),
            self.Status.SUCCESS: QColor(c.success),
            self.Status.WARNING: QColor(c.warning),
            self.Status.ERROR: QColor(c.error),
        }
        return colors.get(self._status, QColor(c.secondary))

    def paintEvent(self, event):
        """Paint the indicator with glow effect"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        color = self._get_color()
        center = self.width() // 2

        if self._pulse:
            # Draw outer glow when pulsing
            glow_color = QColor(color)
            glow_color.setAlphaF(self._pulse_opacity * 0.3)
            painter.setBrush(QBrush(glow_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(
                center - self._size // 2 - 3, center - self._size // 2 - 3,
                self._size + 6, self._size + 6
            )

        # Draw main dot
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(
            center - self._size // 2, center - self._size // 2,
            self._size, self._size
        )

    @property
    def status(self) -> str:
        return self._status


class CollapsibleSection(QWidget):
    """Modern expandable/collapsible section with smooth animations"""

    toggled = pyqtSignal(bool)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        title: str = "Section",
        expanded: bool = True
    ):
        super().__init__(parent)

        self._expanded = expanded

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        c = Theme.get_colors()

        # Header button
        self._header = QPushButton()
        self._header.setCheckable(True)
        self._header.setChecked(expanded)
        self._header.clicked.connect(self._toggle)
        self._header.setCursor(Qt.CursorShape.PointingHandCursor)

        self._header.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding: 14px 20px;
                border: none;
                border-radius: 12px;
                background-color: {c.bg_tertiary};
                color: {c.text_primary};
                font-weight: 600;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {c.bg_active};
            }}
        """)
        layout.addWidget(self._header)

        # Content container
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(20, 16, 20, 16)
        self._content_layout.setSpacing(14)

        self._content.setStyleSheet(f"""
            .QWidget {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-top: none;
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
            }}
        """)

        layout.addWidget(self._content)

        # Set initial state
        self._content.setVisible(expanded)
        self._update_title(title)

    def _toggle(self):
        """Toggle the section"""
        self._expanded = self._header.isChecked()
        self._content.setVisible(self._expanded)
        self._update_icon()
        self.toggled.emit(self._expanded)

    def _update_icon(self):
        """Update the expand/collapse icon"""
        icon = "\u25BC" if self._expanded else "\u25B6"
        title = self._header.text()
        # Remove existing icon if present
        for char in ["\u25BC ", "\u25B6 "]:
            if title.startswith(char):
                title = title[2:]
                break
        self._header.setText(f"{icon} {title}")

    def _update_title(self, title: str):
        """Set the section title with icon"""
        icon = "\u25BC" if self._expanded else "\u25B6"
        self._header.setText(f"{icon} {title}")

    def get_content_layout(self) -> QVBoxLayout:
        """Get the content layout for adding widgets"""
        return self._content_layout

    def set_title(self, title: str):
        """Set the section title"""
        self._update_title(title)

    def expand(self):
        """Expand the section"""
        if not self._expanded:
            self._header.setChecked(True)
            self._toggle()

    def collapse(self):
        """Collapse the section"""
        if self._expanded:
            self._header.setChecked(False)
            self._toggle()

    @property
    def is_expanded(self) -> bool:
        return self._expanded


class TagWidget(QWidget):
    """Modern tag widget with smooth interactions"""

    tags_changed = pyqtSignal(list)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        placeholder: str = "Add tag...",
        suggestions: List[str] = None,
        max_tags: int = 20
    ):
        super().__init__(parent)

        self._tags = []
        self._max_tags = max_tags

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        c = Theme.get_colors()

        # Input area
        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)

        self._input = QLineEdit()
        self._input.setPlaceholderText(placeholder)
        self._input.setStyleSheet(StyleSheets.get_input_style())
        self._input.returnPressed.connect(self._add_current_tag)
        input_layout.addWidget(self._input)

        # Add suggestions autocomplete
        if suggestions:
            completer = QCompleter(suggestions)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            self._input.setCompleter(completer)

        add_btn = QPushButton("Add")
        add_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        add_btn.setFixedWidth(70)
        add_btn.clicked.connect(self._add_current_tag)
        input_layout.addWidget(add_btn)

        layout.addLayout(input_layout)

        # Tags display area
        self._tags_container = QWidget()
        self._tags_layout = FlowLayout(self._tags_container)
        self._tags_layout.setSpacing(8)
        layout.addWidget(self._tags_container)

    def _add_current_tag(self):
        """Add the current input as a tag"""
        tag = self._input.text().strip()
        if tag:
            self.add_tag(tag)
            self._input.clear()

    def add_tag(self, tag: str) -> bool:
        """Add a tag"""
        if tag in self._tags:
            return False
        if len(self._tags) >= self._max_tags:
            return False

        self._tags.append(tag)
        self._create_tag_widget(tag)
        self.tags_changed.emit(self._tags.copy())
        return True

    def remove_tag(self, tag: str) -> bool:
        """Remove a tag"""
        if tag not in self._tags:
            return False

        self._tags.remove(tag)
        self._refresh_tags()
        self.tags_changed.emit(self._tags.copy())
        return True

    def _create_tag_widget(self, tag: str):
        """Create a modern tag widget"""
        c = Theme.get_colors()

        tag_widget = QWidget()
        tag_layout = QHBoxLayout(tag_widget)
        tag_layout.setContentsMargins(12, 6, 8, 6)
        tag_layout.setSpacing(6)

        tag_widget.setStyleSheet(f"""
            .QWidget {{
                background-color: {c.primary_light};
                border-radius: 16px;
            }}
        """)

        label = QLabel(tag)
        label.setStyleSheet(f"""
            color: {c.text_light};
            font-size: 13px;
            font-weight: 500;
            background: transparent;
        """)
        tag_layout.addWidget(label)

        remove_btn = QPushButton("\u2715")
        remove_btn.setFixedSize(20, 20)
        remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        remove_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba(255, 255, 255, 0.2);
                border: none;
                color: {c.text_light};
                font-weight: bold;
                font-size: 11px;
                border-radius: 10px;
            }}
            QPushButton:hover {{
                background-color: rgba(255, 255, 255, 0.4);
            }}
        """)
        remove_btn.clicked.connect(lambda: self.remove_tag(tag))
        tag_layout.addWidget(remove_btn)

        self._tags_layout.addWidget(tag_widget)

    def _refresh_tags(self):
        """Refresh all tag widgets"""
        # Clear existing
        while self._tags_layout.count():
            item = self._tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Recreate
        for tag in self._tags:
            self._create_tag_widget(tag)

    def get_tags(self) -> List[str]:
        """Get all tags"""
        return self._tags.copy()

    def set_tags(self, tags: List[str]):
        """Set all tags"""
        self._tags = tags[:self._max_tags]
        self._refresh_tags()
        self.tags_changed.emit(self._tags.copy())

    def clear(self):
        """Clear all tags"""
        self._tags = []
        self._refresh_tags()
        self.tags_changed.emit([])


class FlowLayout(QVBoxLayout):
    """Simple flow layout for tag widgets"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
        self._row_layout = None
        self._ensure_row()

    def _ensure_row(self):
        """Ensure we have a row layout"""
        if self._row_layout is None:
            self._row_layout = QHBoxLayout()
            self._row_layout.setSpacing(8)
            self._row_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
            super().addLayout(self._row_layout)

    def addWidget(self, widget):
        """Add a widget to the flow"""
        self._ensure_row()
        self._row_layout.addWidget(widget)
        self._items.append(widget)

    def count(self):
        """Return item count"""
        return len(self._items)

    def takeAt(self, index):
        """Take item at index"""
        if 0 <= index < len(self._items):
            widget = self._items.pop(index)
            if self._row_layout:
                self._row_layout.removeWidget(widget)
            return type('Item', (), {'widget': lambda: widget})()
        return None


class SalaryRangeSlider(QWidget):
    """Modern dual-handle salary range slider"""

    range_changed = pyqtSignal(int, int)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        min_value: int = 0,
        max_value: int = 300000,
        step: int = 5000,
        currency: str = "USD"
    ):
        super().__init__(parent)

        self._min_value = min_value
        self._max_value = max_value
        self._step = step
        self._currency = currency
        self._current_min = min_value
        self._current_max = max_value

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        c = Theme.get_colors()

        # Current range display
        range_container = QWidget()
        range_container.setStyleSheet(f"""
            background-color: {c.bg_tertiary};
            border-radius: 10px;
            padding: 8px;
        """)
        range_layout = QHBoxLayout(range_container)
        range_layout.setContentsMargins(16, 12, 16, 12)

        self._range_label = QLabel(self._format_range())
        self._range_label.setStyleSheet(f"""
            font-weight: 700;
            color: {c.primary};
            font-size: 16px;
            background: transparent;
        """)
        self._range_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        range_layout.addWidget(self._range_label)

        layout.addWidget(range_container)

        # Sliders
        sliders_layout = QVBoxLayout()
        sliders_layout.setSpacing(8)

        # Min slider with label
        min_row = QHBoxLayout()
        min_label = QLabel("Min:")
        min_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; min-width: 35px;")
        min_row.addWidget(min_label)

        self._min_slider = QSlider(Qt.Orientation.Horizontal)
        self._min_slider.setRange(min_value // step, max_value // step)
        self._min_slider.setValue(min_value // step)
        self._min_slider.setStyleSheet(StyleSheets.get_slider_style())
        self._min_slider.valueChanged.connect(self._on_min_changed)
        min_row.addWidget(self._min_slider)

        self._min_value_label = QLabel(self._format_salary(min_value))
        self._min_value_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; min-width: 60px;")
        self._min_value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        min_row.addWidget(self._min_value_label)

        sliders_layout.addLayout(min_row)

        # Max slider with label
        max_row = QHBoxLayout()
        max_label = QLabel("Max:")
        max_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; min-width: 35px;")
        max_row.addWidget(max_label)

        self._max_slider = QSlider(Qt.Orientation.Horizontal)
        self._max_slider.setRange(min_value // step, max_value // step)
        self._max_slider.setValue(max_value // step)
        self._max_slider.setStyleSheet(StyleSheets.get_slider_style())
        self._max_slider.valueChanged.connect(self._on_max_changed)
        max_row.addWidget(self._max_slider)

        self._max_value_label = QLabel(self._format_salary(max_value))
        self._max_value_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; min-width: 60px;")
        self._max_value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        max_row.addWidget(self._max_value_label)

        sliders_layout.addLayout(max_row)

        layout.addLayout(sliders_layout)

        # Quick presets
        presets_layout = QHBoxLayout()
        presets_layout.setSpacing(8)

        presets = [
            ("Any", min_value, max_value),
            ("$50k+", 50000, max_value),
            ("$100k+", 100000, max_value),
            ("$150k+", 150000, max_value),
        ]

        for text, preset_min, preset_max in presets:
            btn = QPushButton(text)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    padding: 8px 14px;
                    border: 1px solid {c.border_light};
                    border-radius: 8px;
                    background-color: {c.bg_secondary};
                    color: {c.text_secondary};
                    font-size: 12px;
                    font-weight: 500;
                }}
                QPushButton:hover {{
                    background-color: {c.bg_hover};
                    border-color: {c.primary};
                    color: {c.primary};
                }}
            """)
            btn.clicked.connect(
                lambda checked, m=preset_min, x=preset_max: self.set_range(m, x)
            )
            presets_layout.addWidget(btn)

        presets_layout.addStretch()
        layout.addLayout(presets_layout)

    def _format_salary(self, value: int) -> str:
        """Format salary value"""
        if value >= 1000:
            return f"${value // 1000}k"
        return f"${value:,}"

    def _format_range(self) -> str:
        """Format the current range"""
        min_str = self._format_salary(self._current_min)
        max_str = self._format_salary(self._current_max)

        if self._current_max >= self._max_value:
            return f"{min_str}+"
        return f"{min_str} - {max_str}"

    def _on_min_changed(self, value: int):
        """Handle min slider change"""
        new_min = value * self._step
        if new_min > self._current_max:
            self._min_slider.setValue(self._current_max // self._step)
            return

        self._current_min = new_min
        self._min_value_label.setText(self._format_salary(new_min))
        self._range_label.setText(self._format_range())
        self.range_changed.emit(self._current_min, self._current_max)

    def _on_max_changed(self, value: int):
        """Handle max slider change"""
        new_max = value * self._step
        if new_max < self._current_min:
            self._max_slider.setValue(self._current_min // self._step)
            return

        self._current_max = new_max
        self._max_value_label.setText(self._format_salary(new_max))
        self._range_label.setText(self._format_range())
        self.range_changed.emit(self._current_min, self._current_max)

    def set_range(self, min_val: int, max_val: int):
        """Set the salary range"""
        min_val = max(self._min_value, min(min_val, self._max_value))
        max_val = max(self._min_value, min(max_val, self._max_value))

        if min_val > max_val:
            min_val, max_val = max_val, min_val

        self._current_min = min_val
        self._current_max = max_val

        self._min_slider.blockSignals(True)
        self._max_slider.blockSignals(True)

        self._min_slider.setValue(min_val // self._step)
        self._max_slider.setValue(max_val // self._step)

        self._min_slider.blockSignals(False)
        self._max_slider.blockSignals(False)

        self._min_value_label.setText(self._format_salary(min_val))
        self._max_value_label.setText(self._format_salary(max_val))
        self._range_label.setText(self._format_range())
        self.range_changed.emit(self._current_min, self._current_max)

    def get_range(self) -> tuple:
        """Get the current range"""
        return (self._current_min, self._current_max)

    def set_currency(self, currency: str):
        """Set the currency"""
        self._currency = currency


class MatchScoreGauge(QWidget):
    """Modern circular gauge for displaying match scores"""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        value: float = 0,
        size: int = 80
    ):
        super().__init__(parent)

        self._value = value
        self._size = size

        self.setFixedSize(size, size)

    def set_value(self, value: float):
        """Set the gauge value (0-100)"""
        self._value = max(0, min(100, value))
        self.update()

    def _get_color(self) -> QColor:
        """Get color based on value"""
        c = Theme.get_colors()
        if self._value >= 80:
            return QColor(c.success)
        elif self._value >= 60:
            return QColor(c.primary)
        elif self._value >= 40:
            return QColor(c.warning)
        else:
            return QColor(c.error)

    def paintEvent(self, event):
        """Paint the gauge with gradient"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        center = self._size // 2
        radius = (self._size - 12) // 2
        arc_width = 8

        c = Theme.get_colors()

        # Draw background arc
        bg_color = QColor(c.bg_tertiary)
        painter.setPen(QPen(bg_color, arc_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(
            center - radius, center - radius,
            radius * 2, radius * 2,
            -45 * 16, -270 * 16
        )

        # Draw value arc with gradient
        color = self._get_color()
        painter.setPen(QPen(color, arc_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        arc_span = int(-270 * (self._value / 100) * 16)
        painter.drawArc(
            center - radius, center - radius,
            radius * 2, radius * 2,
            -45 * 16, arc_span
        )

        # Draw value text
        painter.setPen(QColor(c.text_primary))
        font = painter.font()
        font.setPointSize(16)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(
            0, 0, self._size, self._size,
            Qt.AlignmentFlag.AlignCenter,
            f"{int(self._value)}%"
        )

    @property
    def value(self) -> float:
        return self._value


class Card(QFrame):
    """Modern card widget with shadow and hover effects"""

    clicked = pyqtSignal()

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        clickable: bool = False,
        shadow: bool = True,
        padding: int = 20
    ):
        super().__init__(parent)

        self._clickable = clickable
        self._padding = padding

        c = Theme.get_colors()
        self.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
            .QFrame:hover {{
                border-color: {c.primary if clickable else c.border_medium};
            }}
        """)

        if shadow:
            shadow_effect = QGraphicsDropShadowEffect()
            shadow_effect.setBlurRadius(20)
            shadow_effect.setColor(QColor(0, 0, 0, 25))
            shadow_effect.setOffset(0, 4)
            self.setGraphicsEffect(shadow_effect)

        # Layout
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(padding, padding, padding, padding)
        self._layout.setSpacing(14)

        if clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def get_layout(self) -> QVBoxLayout:
        """Get the card's layout"""
        return self._layout

    def mousePressEvent(self, event):
        """Handle mouse press"""
        if self._clickable:
            self.clicked.emit()
        super().mousePressEvent(event)


class Badge(QLabel):
    """Modern badge/chip for status or count display"""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        text: str = "",
        variant: str = "primary"
    ):
        super().__init__(text, parent)

        c = Theme.get_colors()

        colors = {
            "primary": (c.primary, c.text_light),
            "secondary": (c.secondary, c.text_light),
            "success": (c.success, c.text_light),
            "warning": (c.warning, c.text_primary),
            "error": (c.error, c.text_light),
            "info": (c.info, c.text_light),
            "outline": (c.bg_secondary, c.text_primary),
        }

        bg_color, text_color = colors.get(variant, colors["primary"])
        border = f"border: 1px solid {c.border_light};" if variant == "outline" else ""

        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                color: {text_color};
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: 600;
                {border}
            }}
        """)

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


class ProgressIndicator(QWidget):
    """Modern step progress indicator for wizards"""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        steps: List[str] = None,
        current: int = 0
    ):
        super().__init__(parent)

        self._steps = steps or []
        self._current = current

        self.setMinimumHeight(80)

    def set_steps(self, steps: List[str]):
        """Set the steps"""
        self._steps = steps
        self.update()

    def set_current(self, index: int):
        """Set the current step"""
        self._current = max(0, min(index, len(self._steps) - 1))
        self.update()

    def paintEvent(self, event):
        """Paint the progress indicator"""
        if not self._steps:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        c = Theme.get_colors()
        width = self.width()
        height = self.height()
        step_count = len(self._steps)

        if step_count == 0:
            return

        # Calculate positions
        margin = 40
        usable_width = width - margin * 2
        step_width = usable_width / max(step_count - 1, 1)
        circle_radius = 16
        line_y = 30

        for i, step in enumerate(self._steps):
            x = margin + step_width * i

            # Draw connecting line
            if i > 0:
                prev_x = margin + step_width * (i - 1)
                if i <= self._current:
                    # Completed line - gradient
                    painter.setPen(QPen(QColor(c.primary), 3))
                else:
                    painter.setPen(QPen(QColor(c.border_light), 3))
                painter.drawLine(
                    int(prev_x + circle_radius), line_y,
                    int(x - circle_radius), line_y
                )

            # Draw circle
            if i < self._current:
                # Completed - filled with primary
                painter.setBrush(QBrush(QColor(c.primary)))
                painter.setPen(Qt.PenStyle.NoPen)
            elif i == self._current:
                # Current - filled with glow
                painter.setBrush(QBrush(QColor(c.primary)))
                painter.setPen(QPen(QColor(c.primary_light), 4))
            else:
                # Future - hollow
                painter.setBrush(QBrush(QColor(c.bg_secondary)))
                painter.setPen(QPen(QColor(c.border_medium), 2))

            painter.drawEllipse(
                int(x - circle_radius), int(line_y - circle_radius),
                circle_radius * 2, circle_radius * 2
            )

            # Draw step number or checkmark
            painter.setPen(QColor(c.text_light) if i <= self._current else QColor(c.text_muted))
            font = painter.font()
            font.setPointSize(11)
            font.setBold(True)
            painter.setFont(font)

            if i < self._current:
                # Checkmark for completed
                painter.drawText(
                    int(x - circle_radius), int(line_y - circle_radius),
                    circle_radius * 2, circle_radius * 2,
                    Qt.AlignmentFlag.AlignCenter, "\u2713"
                )
            else:
                painter.drawText(
                    int(x - circle_radius), int(line_y - circle_radius),
                    circle_radius * 2, circle_radius * 2,
                    Qt.AlignmentFlag.AlignCenter, str(i + 1)
                )

            # Draw step label
            painter.setPen(QColor(c.text_primary) if i == self._current else QColor(c.text_muted))
            font.setPointSize(10)
            font.setBold(i == self._current)
            painter.setFont(font)
            painter.drawText(
                int(x - 50), 52,
                100, 24,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                step
            )
