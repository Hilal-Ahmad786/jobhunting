#!/usr/bin/env python3
"""
Modern Sidebar Navigation Widget for Job Hunter Bot - Stitch Design System

Provides a sleek, dark sidebar with:
- Stitch design system styling
- Smooth hover transitions
- User profile mini-card with progress
- Navigation buttons with icons
- Quick stats with color indicators
- Scraping status indicator
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSizePolicy, QSpacerItem, QGraphicsDropShadowEffect,
    QProgressBar, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QSize, QVariantAnimation
from PyQt6.QtGui import QFont, QColor
from typing import Optional, Dict, Any

from gui.widgets.base_widgets import StatusIndicator, Badge
from gui.styles.theme import Theme, StyleSheets
from gui.styles.stitch import S, Colors, Spacing, Radius, FontSize, FontWeight
from gui.styles import brand, icons


class NavButton(QPushButton):
    """Modern navigation button with Stitch design"""

    # Heroicons (outline) - the same icon set paksofts.com uses
    ICONS = {
        'dashboard': 'Squares2X2',
        'jobs': 'MagnifyingGlass',
        'inbox': 'InboxArrowDown',
        'applications': 'Briefcase',
        'analytics': 'ChartPie',
        'cv': 'DocumentText',
        'pipeline': 'ArrowPath',
        'interview': 'AcademicCap',
        'followups': 'Envelope',
        'settings': 'Cog6Tooth',
    }

    def __init__(
        self,
        text: str,
        section_id: str = "",
        icon_char: str = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)

        self._text = text
        self._section_id = section_id
        self._active = False

        # Heroicon for this section (the legacy glyph argument is ignored)
        self._icon_name = self.ICONS.get(section_id, 'Squares2X2')
        icon = ""

        self.setCheckable(True)
        self.setFixedHeight(40)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._compact = False
        row = QHBoxLayout(self)
        self._row = row
        row.setContentsMargins(16, 0, 12, 0)
        row.setSpacing(10)
        self._icon_label = QLabel(icon)
        self._icon_label.setFixedSize(22, 22)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text_label = QLabel(text)
        for lbl in (self._icon_label, self._text_label):
            lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self._icon_label)
        row.addWidget(self._text_label, 1)
        self._badge = QLabel("")
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._badge.setStyleSheet(
            f"background: {Theme.get_colors().primary}; color: white; border-radius: 9px; padding: 1px 7px; "
            "font-size: 11px; font-weight: 700;")
        self._badge.setFixedHeight(18)
        self._badge.setVisible(False)
        row.addWidget(self._badge)

        self._update_style()

    def set_badge(self, count: int):
        self._badge_count = count
        self._badge.setText("" if self._compact else (str(count) if count < 100 else "99+"))
        self._badge.setVisible(count > 0)

    def set_compact(self, compact: bool):
        """Icon-only mode for the collapsed sidebar (tooltip carries the name; the count becomes a dot)."""
        self._compact = compact
        self._text_label.setVisible(not compact)
        self._row.setContentsMargins(0, 0, 0, 0) if compact else self._row.setContentsMargins(16, 0, 12, 0)
        self._row.setSpacing(4 if compact else 10)
        self._row.setAlignment(Qt.AlignmentFlag.AlignHCenter if compact else Qt.AlignmentFlag.AlignLeft)
        self.setToolTip(self._text if compact else "")
        if compact:
            self._badge.setFixedSize(9, 9)
            self._badge.setStyleSheet(
                f"background: {Theme.get_colors().primary}; border-radius: 4px; padding: 0; border: none;")
        else:
            self._badge.setFixedHeight(18)
            self._badge.setMinimumWidth(0)
            self._badge.setMaximumWidth(16777215)
            self._badge.setStyleSheet(
                f"background: {Theme.get_colors().primary}; color: white; border-radius: 9px; padding: 1px 7px; "
                "font-size: 11px; font-weight: 700;")
        self.set_badge(getattr(self, "_badge_count", 0))

    def set_active(self, active: bool):
        """Set active state"""
        self._active = active
        self.setChecked(active)
        self._update_style()

    def _update_style(self):
        """Update button style based on state - Stitch design"""
        c = Theme.get_colors()
        active = self._active or self.isChecked()
        hovered = self.underMouse() and not active
        color = c.primary if active else (c.sidebar_text if hovered else c.sidebar_text_muted)
        weight = 600 if active else 500
        self._icon_label.setStyleSheet("background: transparent; border: none; padding: 0;")
        self._icon_label.setPixmap(icons.pixmap(self._icon_name, color, 20, 1.6))
        self._text_label.setStyleSheet(
            f"background: transparent; border: none; padding: 0; color: {color}; "
            f"font-size: 14px; font-weight: {weight};")

        if active:
            self.setStyleSheet(f"""
                QPushButton {{
                    text-align: left;
                    padding: 0;
                    border: none;
                    border-left: 3px solid {c.primary};
                    border-radius: 0 10px 10px 0;
                    background-color: {Theme.tint(c.primary, 0.09)};
                    color: {c.primary};
                    font-size: 14px;
                    font-weight: 600;
                }}
                QPushButton:hover {{
                    background-color: {Theme.tint(c.primary, 0.14)};
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    text-align: left;
                    padding: 0;
                    border: none;
                    border-radius: 10px;
                    background-color: transparent;
                }}
                QPushButton:hover {{
                    background-color: {c.sidebar_hover};
                }}
            """)

    def enterEvent(self, event):
        """Handle mouse enter"""
        super().enterEvent(event)
        if not self._active:
            self._update_style()

    def leaveEvent(self, event):
        """Handle mouse leave"""
        super().leaveEvent(event)
        self._update_style()


class UserMiniCard(QWidget):
    """Modern user profile card with Stitch design - includes profile progress"""

    clicked = pyqtSignal()

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        user_data: Dict[str, Any] = None
    ):
        super().__init__(parent)

        self._user_data = user_data or {}
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()

    def _setup_ui(self):
        """Setup the UI - Stitch style"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        c = Theme.get_colors()

        self.setStyleSheet(f"""
            .QWidget {{
                background-color: {c.sidebar_hover};
                border-radius: 12px;
                border: 1px solid {c.border_dark};
            }}
            .QWidget:hover {{
                border-color: {c.primary}40;
            }}
        """)

        # Top row: Avatar + Info
        top_row = QWidget()
        top_row.setStyleSheet("background: transparent; border: none;")
        top_layout = QHBoxLayout(top_row)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(12)

        # Avatar with gradient background
        self._avatar = QLabel()
        self._avatar.setFixedSize(40, 40)
        self._avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._avatar.setStyleSheet(f"""
            background: {c.text_primary};
            color: {c.text_light};
            border-radius: 20px;
            font-size: 15px;
            font-weight: 600;
        """)
        top_layout.addWidget(self._avatar)

        # Info container
        info_widget = QWidget()
        info_widget.setStyleSheet("background: transparent; border: none;")
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)

        self._name_label = QLabel("Guest User")
        self._name_label.setStyleSheet(f"""
            color: {c.sidebar_text};
            font-weight: 600;
            font-size: 14px;
            background: transparent;
            border: none;
        """)
        info_layout.addWidget(self._name_label)

        self._role_label = QLabel("Setup profile")
        self._role_label.setStyleSheet(f"""
            color: {c.sidebar_text_muted};
            font-size: 12px;
            background: transparent;
            border: none;
        """)
        info_layout.addWidget(self._role_label)

        top_layout.addWidget(info_widget, 1)
        main_layout.addWidget(top_row)

        # Profile completion progress
        progress_section = QWidget()
        progress_section.setStyleSheet("background: transparent; border: none;")
        progress_layout = QVBoxLayout(progress_section)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(6)

        # Progress header
        progress_header = QWidget()
        progress_header.setStyleSheet("background: transparent; border: none;")
        progress_header_layout = QHBoxLayout(progress_header)
        progress_header_layout.setContentsMargins(0, 0, 0, 0)

        self._progress_label = QLabel("Profile Strength")
        self._progress_label.setStyleSheet(f"""
            color: {c.sidebar_text_muted};
            font-size: 11px;
            background: transparent;
            border: none;
        """)
        progress_header_layout.addWidget(self._progress_label)

        progress_header_layout.addStretch()

        self._progress_value = QLabel("0%")
        self._progress_value.setStyleSheet(f"""
            color: {c.primary};
            font-size: 11px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)
        progress_header_layout.addWidget(self._progress_value)

        progress_layout.addWidget(progress_header)

        # Progress bar
        self._progress_bar = QProgressBar()
        self._progress_bar.setFixedHeight(6)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setValue(0)
        self._progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {c.bg_tertiary};
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background: {c.primary_gradient};
                border-radius: 3px;
            }}
        """)
        progress_layout.addWidget(self._progress_bar)

        main_layout.addWidget(progress_section)

        # Update with user data
        self._update_display()

    def _update_display(self):
        """Update display with user data"""
        name = self._user_data.get('name', 'Guest User')
        title = self._user_data.get('current_title', 'Setup profile')
        profile_completion = self._user_data.get('profile_completion', 0)

        self._name_label.setText(name)
        self._role_label.setText(title)
        self._progress_bar.setValue(profile_completion)
        self._progress_value.setText(f"{profile_completion}%")

        # Avatar initial
        initial = name[0].upper() if name else 'G'
        self._avatar.setText(initial)

    def set_user_data(self, user_data: Dict[str, Any]):
        """Set user data"""
        self._user_data = user_data
        self._update_display()

    def set_profile_completion(self, percentage: int):
        """Set profile completion percentage"""
        self._progress_bar.setValue(percentage)
        self._progress_value.setText(f"{percentage}%")

    def mousePressEvent(self, event):
        """Handle click"""
        self.clicked.emit()
        super().mousePressEvent(event)


class QuickStats(QWidget):
    """Modern quick statistics display - Stitch Design"""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        stats: Dict[str, int] = None
    ):
        super().__init__(parent)

        self._stats = stats or {}
        self._setup_ui()

    def _setup_ui(self):
        """Setup the UI - Stitch style"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        c = Theme.get_colors()

        self.setStyleSheet("background: transparent; border: none;")

        # Title
        title = QLabel("OVERVIEW")
        title.setStyleSheet(f"""
            color: {c.sidebar_text_muted};
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.5px;
            padding-left: 8px;
            background: transparent;
            border: none;
        """)
        layout.addWidget(title)

        # Stats container - Stitch style
        self._stats_container = QWidget()
        self._stats_container.setStyleSheet(f"""
            background-color: {c.sidebar_hover};
            border-radius: 12px;
            border: 1px solid {c.border_dark};
        """)
        self._stats_layout = QVBoxLayout(self._stats_container)
        self._stats_layout.setContentsMargins(12, 12, 12, 12)
        self._stats_layout.setSpacing(8)

        layout.addWidget(self._stats_container)

        self._update_stats()

    def _update_stats(self):
        """Update stats display - Stitch style"""
        # Clear existing
        while self._stats_layout.count():
            item = self._stats_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        c = Theme.get_colors()

        stats_items = [
            ('jobs', 'Jobs Found', self._stats.get('jobs', 0), c.info),
            ('applications', 'Applications', self._stats.get('applications', 0), c.primary),
            ('interviews', 'Interviews', self._stats.get('interviews', 0), c.success),
            ('saved', 'Saved', self._stats.get('bookmarks', 0), c.warning),
        ]

        for stat_id, label, value, color in stats_items:
            row = QWidget()
            row.setStyleSheet("background: transparent; border: none;")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(10)

            # Color dot indicator
            indicator = QFrame()
            indicator.setFixedSize(8, 8)
            indicator.setStyleSheet(f"""
                background-color: {color};
                border-radius: 4px;
            """)
            row_layout.addWidget(indicator)

            label_widget = QLabel(label)
            label_widget.setStyleSheet(f"""
                color: {c.sidebar_text_muted};
                font-size: 12px;
                background: transparent;
                border: none;
            """)
            row_layout.addWidget(label_widget)

            row_layout.addStretch()

            value_widget = QLabel(str(value))
            value_widget.setStyleSheet(f"""
                color: {c.sidebar_text};
                font-weight: 600;
                font-size: 13px;
                background: transparent;
                border: none;
            """)
            row_layout.addWidget(value_widget)

            self._stats_layout.addWidget(row)

    def set_stats(self, stats: Dict[str, int]):
        """Set stats"""
        self._stats = stats
        self._update_stats()


class ScrapingStatus(QWidget):
    """Modern scraping status indicator - Stitch Design"""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._status = 'idle'  # idle, running, error, success
        self._message = "Ready to search"
        self._progress = 0

        self._setup_ui()

    def _setup_ui(self):
        """Setup the UI - Stitch style"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        c = Theme.get_colors()

        self.setStyleSheet(f"""
            ScrapingStatus {{
                background-color: {c.sidebar_hover};
                border-radius: 12px;
                border: 1px solid {c.border_dark};
            }}
        """)

        # Header with indicator
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        self._indicator = StatusIndicator(status=StatusIndicator.Status.IDLE, size=8)
        header_layout.addWidget(self._indicator)

        self._title = QLabel("Scraper")
        self._title.setStyleSheet(f"""
            color: {c.sidebar_text};
            font-weight: 600;
            font-size: 12px;
            background: transparent;
            border: none;
        """)
        header_layout.addWidget(self._title)

        header_layout.addStretch()

        # Status badge
        self._status_badge = QLabel("Ready")
        self._status_badge.setStyleSheet(f"""
            color: {c.success};
            font-size: 11px;
            font-weight: 500;
            background: transparent;
            border: none;
        """)
        header_layout.addWidget(self._status_badge)

        layout.addLayout(header_layout)

        # Message
        self._message_label = QLabel(self._message)
        self._message_label.setStyleSheet(f"""
            color: {c.sidebar_text_muted};
            font-size: 11px;
            background: transparent;
            border: none;
        """)
        self._message_label.setWordWrap(True)
        layout.addWidget(self._message_label)

        # Progress bar
        self._progress_bar = QProgressBar()
        self._progress_bar.setFixedHeight(4)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setValue(0)
        self._progress_bar.setVisible(False)
        self._progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {c.bg_tertiary};
                border: none;
                border-radius: 2px;
            }}
            QProgressBar::chunk {{
                background: {c.primary_gradient};
                border-radius: 2px;
            }}
        """)
        layout.addWidget(self._progress_bar)

    def set_status(self, status: str, message: str = "", progress: int = 0):
        """Set scraping status"""
        self._status = status
        self._message = message
        self._progress = progress

        c = Theme.get_colors()

        # Update indicator
        status_map = {
            'idle': StatusIndicator.Status.IDLE,
            'running': StatusIndicator.Status.ACTIVE,
            'success': StatusIndicator.Status.SUCCESS,
            'error': StatusIndicator.Status.ERROR
        }
        self._indicator.set_status(status_map.get(status, StatusIndicator.Status.IDLE),
                                  pulse=(status == 'running'))

        # Update status badge
        badge_styles = {
            'idle': (c.success, "Ready"),
            'running': (c.primary, "Running"),
            'success': (c.success, "Done"),
            'error': (c.error, "Error")
        }
        color, text = badge_styles.get(status, (c.text_muted, "Unknown"))
        self._status_badge.setText(text)
        self._status_badge.setStyleSheet(f"""
            color: {color};
            font-size: 11px;
            font-weight: 500;
            background: transparent;
            border: none;
        """)

        # Update message
        self._message_label.setText(message or "Ready to search")

        # Update progress bar
        if status == 'running':
            self._progress_bar.setVisible(True)
            self._progress_bar.setValue(progress)
        else:
            self._progress_bar.setVisible(False)


class Sidebar(QWidget):
    """Modern dark sidebar widget - Stitch Design System"""

    navigation_changed = pyqtSignal(str)  # Emits section name
    profile_clicked = pyqtSignal()
    settings_clicked = pyqtSignal()
    logout_clicked = pyqtSignal()
    collapsed_changed = pyqtSignal(bool)

    EXPANDED_WIDTH = 260
    COLLAPSED_WIDTH = 76

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        user_data: Dict[str, Any] = None,
        stats: Dict[str, int] = None
    ):
        super().__init__(parent)

        self._user_data = user_data or {}
        self._stats = stats or {}
        self._current_section = 'dashboard'

        self._collapsed = False
        self.setFixedWidth(self.EXPANDED_WIDTH)
        self.setObjectName("sidebar")
        self._setup_ui()

    def _setup_ui(self):
        """Setup the UI - Stitch style"""
        layout = QVBoxLayout(self)
        self._outer_layout = layout
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(14)

        c = Theme.get_colors()

        self.setStyleSheet(f"""
            QWidget#sidebar {{
                background-color: {c.sidebar_bg};
                border-right: 1px solid {c.border_dark};
            }}
        """)

        # Brand: the PakSoft wordmark with the crescent (same logo file as paksofts.com)
        logo_container = QWidget()
        logo_container.setStyleSheet("background: transparent; border: none;")
        logo_layout = QVBoxLayout(logo_container)
        logo_layout.setContentsMargins(6, 2, 4, 0)
        logo_layout.setSpacing(6)

        self._logo_image = QLabel()
        self._logo_image.setPixmap(brand.logo_pixmap(30))
        self._logo_image.setStyleSheet("background: transparent; border: none;")
        self._logo_image.setToolTip("PakSoft Job Hunter")
        logo_row = QHBoxLayout()
        logo_row.setContentsMargins(0, 0, 0, 0)
        logo_row.addWidget(self._logo_image)
        logo_row.addStretch()
        self._collapse_top = QPushButton()
        self._collapse_top.setIcon(icons.icon("ChevronDoubleLeft", c.sidebar_text_muted, 18, 1.7))
        self._collapse_top.setIconSize(QSize(18, 18))
        self._collapse_top.setFixedSize(30, 30)
        self._collapse_top.setCursor(Qt.CursorShape.PointingHandCursor)
        self._collapse_top.setToolTip("Collapse the sidebar (Ctrl+B)")
        self._collapse_top.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; border-radius: 8px; }}
            QPushButton:hover {{ background: {c.sidebar_hover}; }}
        """)
        self._collapse_top.clicked.connect(self.toggle)
        logo_row.addWidget(self._collapse_top)
        logo_layout.addLayout(logo_row)
        self._logo_container = logo_container

        overline = QWidget()
        self._logo_overline = overline
        overline.setStyleSheet("background: transparent; border: none;")
        overline_layout = QHBoxLayout(overline)
        overline_layout.setContentsMargins(0, 0, 0, 0)
        overline_layout.setSpacing(8)
        rule = QFrame()
        rule.setFixedSize(18, 2)
        rule.setStyleSheet(f"background: {c.text_primary}; border: none;")
        overline_layout.addWidget(rule)
        subtitle = QLabel("JOB HUNTER")
        subtitle.setStyleSheet(f"""
            color: {c.text_muted};
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 1.6px;
            background: transparent;
            border: none;
        """)
        overline_layout.addWidget(subtitle)
        overline_layout.addStretch()
        logo_layout.addWidget(overline)

        layout.addWidget(logo_container)

        # User mini card with profile progress
        self._user_card = UserMiniCard(user_data=self._user_data)
        self._user_card.clicked.connect(lambda: self.profile_clicked.emit())
        body = QWidget()
        body.setStyleSheet("background: transparent; border: none;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(16)
        body_layout.addWidget(self._user_card)

        # Navigation section
        nav_section = QWidget()
        nav_section.setStyleSheet("background: transparent; border: none;")
        nav_layout = QVBoxLayout(nav_section)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(2)

        # Navigation label
        nav_label = QLabel("MENU")
        self._nav_label = nav_label
        nav_label.setStyleSheet(f"""
            color: {c.sidebar_text_muted};
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.5px;
            padding: 8px 8px 8px 8px;
            background: transparent;
            border: none;
        """)
        nav_layout.addWidget(nav_label)

        # Nav buttons
        self._nav_buttons = {}

        nav_items = [
            ('dashboard', 'Dashboard', '◉'),
            ('jobs', 'Job Search', '⌕'),
            ('inbox', 'Review Inbox', '✓'),
            ('applications', 'Applications', '◫'),
            ('analytics', 'Analytics', '◔'),
            ('cv', 'CV Optimizer', '✦'),
            ('pipeline', 'Pipeline', '⟳'),
            ('interview', 'Interview Prep', '▶'),
            ('followups', 'Follow-ups', '✉'),
        ]

        for section_id, section_name, icon in nav_items:
            btn = NavButton(section_name, section_id, icon)
            btn.clicked.connect(lambda checked, s=section_id: self._on_nav_click(s))
            self._nav_buttons[section_id] = btn
            nav_layout.addWidget(btn)

            if section_id == self._current_section:
                btn.set_active(True)

        body_layout.addWidget(nav_section)

        # Quick stats
        self._quick_stats = QuickStats(stats=self._stats)
        body_layout.addWidget(self._quick_stats)

        # Scraping status
        self._scraping_status = ScrapingStatus()
        body_layout.addWidget(self._scraping_status)
        body_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { width: 4px; background: transparent; }"
            "QScrollBar::handle:vertical { background: rgba(255,255,255,0.15); border-radius: 2px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        # Bottom section - Stitch style
        bottom_section = QWidget()
        bottom_section.setStyleSheet("background: transparent; border: none;")
        bottom_layout = QVBoxLayout(bottom_section)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(4)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background-color: {c.border_dark};")
        bottom_layout.addWidget(sep)

        # Settings button
        # Collapse / expand the sidebar
        self._collapse_btn = QPushButton("  Collapse")
        self._collapse_btn.setIcon(icons.icon("ChevronDoubleLeft", c.sidebar_text_muted, 18, 1.7))
        self._collapse_btn.setIconSize(QSize(18, 18))
        self._collapse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._collapse_btn.setFixedHeight(36)
        self._collapse_btn.setToolTip("Collapse the sidebar (Ctrl+B)")
        self._collapse_btn.setStyleSheet(f"""
            QPushButton {{ text-align: left; padding: 0 16px; border: none; border-radius: 10px;
                           background: transparent; color: {c.sidebar_text_muted}; font-size: 13px; font-weight: 500; }}
            QPushButton:hover {{ background: {c.sidebar_hover}; color: {c.sidebar_text}; }}
        """)
        self._collapse_btn.clicked.connect(self.toggle)
        self._collapse_btn.setVisible(False)          # shown only when collapsed (the top toggle is hidden then)
        bottom_layout.addWidget(self._collapse_btn)

        settings_btn = NavButton("Settings", "settings", "⚙")
        self._settings_btn = settings_btn
        settings_btn.setCheckable(False)
        settings_btn.clicked.connect(lambda: self.settings_clicked.emit())
        bottom_layout.addWidget(settings_btn)

        # Logout button
        logout_btn = QPushButton("  Log Out")
        self._logout_btn = logout_btn
        logout_btn.setIcon(icons.icon("ArrowRightOnRectangle", c.sidebar_text_muted, 20, 1.6))
        logout_btn.setIconSize(QSize(20, 20))
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_btn.setFixedHeight(40)
        logout_btn.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding: 0 16px;
                border: none;
                border-radius: 10px;
                background-color: transparent;
                color: {c.sidebar_text_muted};
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {Theme.tint(c.error, 0.09)};
                color: {c.error};
            }}
        """)
        logout_btn.clicked.connect(lambda: self.logout_clicked.emit())
        bottom_layout.addWidget(logout_btn)

        layout.addWidget(bottom_section)

    def _on_nav_click(self, section: str):
        """Handle navigation click"""
        if section == self._current_section:
            return

        # Update button states
        for btn_section, btn in self._nav_buttons.items():
            btn.set_active(btn_section == section)

        self._current_section = section
        self.navigation_changed.emit(section)

    # ------------------------------------------------------------------ collapse
    @property
    def collapsed(self) -> bool:
        return self._collapsed

    def toggle(self):
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool, animate: bool = True):
        if collapsed == self._collapsed and self.width() in (self.EXPANDED_WIDTH, self.COLLAPSED_WIDTH):
            return
        self._collapsed = collapsed
        target = self.COLLAPSED_WIDTH if collapsed else self.EXPANDED_WIDTH
        if collapsed:
            self._apply_compact(True)              # hide text first so nothing is clipped while it shrinks
        if not animate:
            self.setFixedWidth(target)
            self._apply_compact(collapsed)
        else:
            animation = QVariantAnimation(self)
            animation.setStartValue(self.width())
            animation.setEndValue(target)
            animation.setDuration(230)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            animation.valueChanged.connect(lambda v: self.setFixedWidth(int(v)))
            if not collapsed:
                animation.finished.connect(lambda: self._apply_compact(False))   # show text once there is room
            animation.start()
            self._width_animation = animation
        self.collapsed_changed.emit(collapsed)

    def _apply_compact(self, compact: bool):
        c = Theme.get_colors()
        self._outer_layout.setContentsMargins(10 if compact else 16, 20, 10 if compact else 16, 20)
        for widget in (self._user_card, self._quick_stats, self._scraping_status, self._nav_label, self._logo_overline):
            widget.setVisible(not compact)
        if compact:
            self._logo_image.setPixmap(self._mark_pixmap())
            self._logo_image.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        else:
            self._logo_image.setPixmap(brand.logo_pixmap(30))
            self._logo_image.setAlignment(Qt.AlignmentFlag.AlignLeft)
        for btn in self._nav_buttons.values():
            btn.set_compact(compact)
        self._settings_btn.set_compact(compact)
        self._logout_btn.setText("" if compact else "  Log Out")
        self._logout_btn.setToolTip("Log out" if compact else "")
        self._collapse_btn.setVisible(compact)
        self._collapse_top.setVisible(not compact)
        self._collapse_btn.setText("")
        self._collapse_btn.setToolTip("Expand the sidebar (Ctrl+B)")
        self._collapse_btn.setIcon(icons.icon("ChevronDoubleRight", c.sidebar_text_muted, 18, 1.7))

    @staticmethod
    def _mark_pixmap(size: int = 30):
        """Just the crescent from the logo, for the collapsed sidebar."""
        from PyQt6.QtGui import QColor, QPainter, QPixmap
        from gui.widgets.brand_widgets import crescent_path
        dpr = 2
        px = QPixmap(size * dpr, size * dpr)
        px.setDevicePixelRatio(dpr)
        px.fill(Qt.GlobalColor.transparent)
        painter = QPainter(px)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillPath(crescent_path(size / 2 - 2, size / 2, size * 0.46, bite=0.80, shift=0.44), QColor(Theme.get_colors().text_primary))
        painter.end()
        return px

    def set_current_section(self, section: str):
        """Set current section"""
        if section in self._nav_buttons:
            # Update button states
            for btn_section, btn in self._nav_buttons.items():
                btn.set_active(btn_section == section)
            self._current_section = section

    def get_current_section(self) -> str:
        """Get current section"""
        return self._current_section

    def set_user_data(self, user_data: Dict[str, Any]):
        """Set user data"""
        self._user_data = user_data
        self._user_card.set_user_data(user_data)

    def set_stats(self, stats: Dict[str, int]):
        """Set quick stats"""
        self._stats = stats
        self._quick_stats.set_stats(stats)

    def set_scraping_status(self, status: str, message: str = "", progress: int = 0):
        """Set scraping status"""
        self._scraping_status.set_status(status, message, progress)

    def update_badge(self, section: str, count: int):
        """Update badge count for a section"""
        button = self._nav_buttons.get(section)
        if button is not None:
            button.set_badge(count)
