#!/usr/bin/env python3
"""
Stitch Design System for PyQt6

Provides Tailwind-like spacing, colors, and component styles
that match the Stitch UI/UX designs exactly.
"""

from dataclasses import dataclass
from typing import Dict, Tuple


# =============================================================================
# SPACING SYSTEM (matches Tailwind)
# =============================================================================

class Spacing:
    """Spacing values matching Tailwind/Stitch"""
    _0 = 0
    _0_5 = 2    # 0.5
    _1 = 4      # 1
    _1_5 = 6    # 1.5
    _2 = 8      # 2
    _2_5 = 10   # 2.5
    _3 = 12     # 3
    _3_5 = 14   # 3.5
    _4 = 16     # 4
    _5 = 20     # 5
    _6 = 24     # 6
    _7 = 28     # 7
    _8 = 32     # 8
    _9 = 36     # 9
    _10 = 40    # 10
    _11 = 44    # 11
    _12 = 48    # 12
    _14 = 56    # 14
    _16 = 64    # 16
    _20 = 80    # 20
    _24 = 96    # 24


# =============================================================================
# BORDER RADIUS (matches Tailwind)
# =============================================================================

class Radius:
    """Border radius values"""
    none = 0
    sm = 2
    default = 4     # rounded
    md = 6          # rounded-md
    lg = 8          # rounded-lg
    xl = 12         # rounded-xl
    _2xl = 16       # rounded-2xl
    _3xl = 24       # rounded-3xl
    full = 9999     # rounded-full


# =============================================================================
# STITCH COLORS
# =============================================================================

class Colors:
    """Stitch design system colors"""

    # Primary
    primary = "#6467f2"
    primary_hover = "#5558e0"
    primary_light = "#818cf8"
    primary_dark = "#4245f0"

    # Backgrounds (layered)
    bg_base = "#101122"        # background-dark
    bg_surface = "#1c1c27"     # surface-dark / cards
    bg_elevated = "#1e1e2e"    # surface-dark elevated
    bg_input = "#27273a"       # input-dark / input backgrounds
    bg_hover = "#323246"       # hover states
    bg_active = "#3f3f5a"      # active/pressed states

    # Text
    text = "#ffffff"           # white
    text_secondary = "#9d9db9" # muted-text
    text_muted = "#6b6b80"     # very muted

    # Borders
    border = "#3b3c54"         # border-dark
    border_light = "#4b4c6a"   # lighter border

    # Status colors
    success = "#0bda68"        # green
    success_bg = "rgba(11, 218, 104, 0.1)"
    error = "#ef4444"          # red
    error_bg = "rgba(239, 68, 68, 0.1)"
    warning = "#f59e0b"        # amber
    warning_bg = "rgba(245, 158, 11, 0.1)"
    info = "#3b82f6"           # blue
    info_bg = "rgba(59, 130, 246, 0.1)"

    # Sidebar
    sidebar_bg = "#111118"

    # Overlay
    overlay = "rgba(0, 0, 0, 0.6)"

    @classmethod
    def sync(cls, palette):
        """Point these (legacy Stitch) colour names at the active theme palette."""
        def tint(hex_color, alpha):
            h = hex_color.lstrip("#")
            return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alpha})"
        cls.primary, cls.primary_hover = palette.primary, palette.primary_hover
        cls.primary_light, cls.primary_dark = palette.primary_light, palette.primary_dark
        cls.bg_base, cls.bg_surface = palette.bg_primary, palette.bg_secondary
        cls.bg_elevated, cls.bg_input = palette.bg_secondary, palette.input_bg
        cls.bg_hover, cls.bg_active = palette.bg_hover, palette.bg_active
        cls.text, cls.text_secondary, cls.text_muted = palette.text_primary, palette.text_secondary, palette.text_muted
        cls.border, cls.border_light = palette.border_light, palette.border_medium
        cls.success, cls.error, cls.warning, cls.info = palette.success, palette.error, palette.warning, palette.info
        cls.success_bg, cls.error_bg = tint(palette.success, 0.1), tint(palette.error, 0.1)
        cls.warning_bg, cls.info_bg = tint(palette.warning, 0.1), tint(palette.info, 0.1)
        cls.sidebar_bg, cls.overlay = palette.sidebar_bg, palette.overlay


# =============================================================================
# FONT SIZES
# =============================================================================

class FontSize:
    """Font size values matching Tailwind"""
    xs = 10       # text-xs: 0.75rem
    sm = 12       # text-sm: 0.875rem
    base = 14     # text-base: 1rem (14px in our system)
    lg = 16       # text-lg: 1.125rem
    xl = 18       # text-xl: 1.25rem
    _2xl = 20     # text-2xl: 1.5rem
    _3xl = 24     # text-3xl: 1.875rem
    _4xl = 32     # text-4xl: 2.25rem


class FontWeight:
    """Font weight values"""
    normal = "400"
    medium = "500"
    semibold = "600"
    bold = "700"
    extrabold = "800"


# =============================================================================
# STYLESHEET BUILDER
# =============================================================================

class S:
    """Stylesheet builder with Stitch design system"""

    # Shortcuts
    c = Colors
    sp = Spacing
    r = Radius
    fs = FontSize
    fw = FontWeight

    @staticmethod
    def px(value: int) -> str:
        """Convert int to px string"""
        return f"{value}px"

    @classmethod
    def color(cls, name: str, alpha: float = 1.0) -> str:
        """Get color, optionally with alpha"""
        color = getattr(cls.c, name, cls.c.text)
        if alpha < 1.0:
            # Convert hex to rgba
            if color.startswith('#'):
                r = int(color[1:3], 16)
                g = int(color[3:5], 16)
                b = int(color[5:7], 16)
                return f"rgba({r}, {g}, {b}, {alpha})"
        return color

    # =========================================================================
    # BASE COMPONENTS
    # =========================================================================

    @classmethod
    def input(cls, height: int = 48) -> str:
        """Standard input field - matches Stitch exactly"""
        return f"""
            background: {cls.c.bg_input};
            border: 1px solid {cls.c.border};
            border-radius: {cls.r.xl}px;
            padding: 0 {cls.sp._4}px;
            min-height: {height}px;
            color: {cls.c.text};
            font-size: {cls.fs.sm}px;
        """

    @classmethod
    def input_with_icon(cls, height: int = 48) -> str:
        """Input with icon on left"""
        return f"""
            background: {cls.c.bg_input};
            border: 1px solid {cls.c.border};
            border-radius: {cls.r.xl}px;
            padding: 0 {cls.sp._4}px 0 {cls.sp._12}px;
            min-height: {height}px;
            color: {cls.c.text};
            font-size: {cls.fs.sm}px;
        """

    @classmethod
    def button_primary(cls) -> str:
        """Primary button - matches Stitch"""
        return f"""
            QPushButton {{
                background: {cls.c.primary};
                color: white;
                border: none;
                border-radius: {cls.r.xl}px;
                padding: {cls.sp._3}px {cls.sp._5}px;
                font-size: {cls.fs.sm}px;
                font-weight: {cls.fw.semibold};
                min-height: 44px;
            }}
            QPushButton:hover {{
                background: {cls.c.primary_hover};
            }}
            QPushButton:pressed {{
                background: {cls.c.primary_dark};
            }}
        """

    @classmethod
    def button_secondary(cls) -> str:
        """Secondary/outline button"""
        return f"""
            QPushButton {{
                background: transparent;
                color: {cls.c.text};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                padding: {cls.sp._3}px {cls.sp._5}px;
                font-size: {cls.fs.sm}px;
                font-weight: {cls.fw.medium};
                min-height: 44px;
            }}
            QPushButton:hover {{
                background: {cls.c.bg_hover};
            }}
        """

    @classmethod
    def button_ghost(cls) -> str:
        """Ghost/text button"""
        return f"""
            QPushButton {{
                background: transparent;
                color: {cls.c.text_secondary};
                border: none;
                padding: {cls.sp._2}px {cls.sp._4}px;
                font-size: {cls.fs.sm}px;
                font-weight: {cls.fw.medium};
            }}
            QPushButton:hover {{
                color: {cls.c.text};
            }}
        """

    @classmethod
    def card(cls, padding: int = None) -> str:
        """Card/panel style - matches Stitch surface-card"""
        p = padding or cls.sp._6
        return f"""
            background: {cls.c.bg_surface};
            border: 1px solid {cls.c.border};
            border-radius: {cls.r.xl}px;
            padding: {p}px;
        """

    @classmethod
    def card_hover(cls, padding: int = None) -> str:
        """Card with hover effect"""
        p = padding or cls.sp._6
        return f"""
            QFrame {{
                background: {cls.c.bg_surface};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                padding: {p}px;
            }}
            QFrame:hover {{
                border-color: {cls.color('primary', 0.5)};
                background: {cls.c.bg_elevated};
            }}
        """

    @classmethod
    def label(cls, size: int = None, color: str = None, weight: str = None) -> str:
        """Text label style"""
        sz = size or cls.fs.sm
        clr = color or cls.c.text
        wt = weight or cls.fw.normal
        return f"color: {clr}; font-size: {sz}px; font-weight: {wt};"

    @classmethod
    def heading(cls, level: int = 1) -> str:
        """Heading styles (h1-h4)"""
        sizes = {
            1: (cls.fs._3xl, cls.fw.bold, -0.5),   # 24px, bold
            2: (cls.fs._2xl, cls.fw.bold, -0.3),   # 20px, bold
            3: (cls.fs.xl, cls.fw.semibold, 0),    # 18px, semibold
            4: (cls.fs.lg, cls.fw.semibold, 0),    # 16px, semibold
        }
        sz, wt, ls = sizes.get(level, sizes[4])
        return f"color: {cls.c.text}; font-size: {sz}px; font-weight: {wt}; letter-spacing: {ls}px;"

    @classmethod
    def checkbox(cls) -> str:
        """Checkbox style"""
        return f"""
            QCheckBox {{
                color: {cls.c.text};
                font-size: {cls.fs.sm}px;
                spacing: {cls.sp._2}px;
            }}
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
                border-radius: {cls.r.md}px;
                border: 2px solid {cls.c.border};
                background: transparent;
            }}
            QCheckBox::indicator:checked {{
                background: {cls.c.primary};
                border-color: {cls.c.primary};
            }}
            QCheckBox::indicator:hover {{
                border-color: {cls.c.primary};
            }}
        """

    @classmethod
    def combobox(cls) -> str:
        """Combobox/select style"""
        return f"""
            QComboBox {{
                background: {cls.c.bg_input};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                padding: {cls.sp._3}px {cls.sp._4}px;
                min-height: 44px;
                color: {cls.c.text};
                font-size: {cls.fs.sm}px;
            }}
            QComboBox:hover {{
                border-color: {cls.c.border_light};
            }}
            QComboBox:focus {{
                border-color: {cls.c.primary};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 32px;
            }}
            QComboBox QAbstractItemView {{
                background: {cls.c.bg_surface};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.lg}px;
                selection-background-color: {cls.c.primary};
            }}
        """

    @classmethod
    def progress_bar(cls, height: int = 6) -> str:
        """Progress bar style"""
        return f"""
            QProgressBar {{
                background: {cls.c.border};
                border: none;
                border-radius: {height // 2}px;
                height: {height}px;
                text-align: center;
            }}
            QProgressBar::chunk {{
                background: {cls.c.primary};
                border-radius: {height // 2}px;
            }}
        """

    @classmethod
    def scrollbar(cls) -> str:
        """Scrollbar style - minimal"""
        return f"""
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {cls.c.border};
                border-radius: 4px;
                min-height: 40px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {cls.c.border_light};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: none;
            }}
            QScrollBar:horizontal {{
                background: transparent;
                height: 8px;
                margin: 0;
            }}
            QScrollBar::handle:horizontal {{
                background: {cls.c.border};
                border-radius: 4px;
                min-width: 40px;
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                width: 0;
            }}
        """

    @classmethod
    def tag(cls, variant: str = "default") -> str:
        """Tag/chip style"""
        variants = {
            "default": (cls.c.bg_input, cls.c.text_secondary),
            "primary": (cls.color('primary', 0.15), cls.c.primary),
            "success": (cls.c.success_bg, cls.c.success),
            "error": (cls.c.error_bg, cls.c.error),
            "warning": (cls.c.warning_bg, cls.c.warning),
        }
        bg, text = variants.get(variant, variants["default"])
        return f"""
            background: {bg};
            color: {text};
            border-radius: {cls.r.full}px;
            padding: {cls.sp._1_5}px {cls.sp._3}px;
            font-size: {cls.fs.xs}px;
            font-weight: {cls.fw.semibold};
        """

    # =========================================================================
    # LAYOUT HELPERS
    # =========================================================================

    @classmethod
    def dialog_container(cls) -> str:
        """Main dialog/modal container"""
        return f"""
            background: {cls.c.bg_elevated};
            border: 1px solid {cls.c.border};
            border-radius: {cls.r._2xl}px;
        """

    @classmethod
    def dialog_header(cls) -> str:
        """Dialog header section"""
        return f"""
            background: {cls.c.bg_elevated};
            padding: {cls.sp._8}px {cls.sp._8}px {cls.sp._4}px {cls.sp._8}px;
        """

    @classmethod
    def dialog_content(cls) -> str:
        """Dialog content section"""
        return f"""
            background: rgba(16, 17, 34, 0.5);
            padding: {cls.sp._8}px;
        """

    @classmethod
    def dialog_footer(cls) -> str:
        """Dialog footer section"""
        return f"""
            background: #151520;
            border-top: 1px solid {cls.c.border};
            padding: {cls.sp._6}px {cls.sp._8}px;
        """

    @classmethod
    def section_title(cls) -> str:
        """Section title style"""
        return f"""
            color: {cls.c.text};
            font-size: {cls.fs.lg}px;
            font-weight: {cls.fw.bold};
        """

    @classmethod
    def section_subtitle(cls) -> str:
        """Section subtitle/description"""
        return f"""
            color: {cls.c.text_secondary};
            font-size: {cls.fs.sm}px;
        """

    # =========================================================================
    # GLOBAL APPLICATION STYLESHEET
    # =========================================================================

    @classmethod
    def global_stylesheet(cls) -> str:
        """Get the complete global stylesheet for the application"""
        return f"""
            /* Base */
            * {{
                font-family: 'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif;
            }}

            QMainWindow {{
                background: {cls.c.bg_base};
            }}

            QWidget {{
                color: {cls.c.text};
                font-size: {cls.fs.sm}px;
            }}

            QLabel {{
                background: transparent;
            }}

            /* Tooltips */
            QToolTip {{
                background: {cls.c.bg_surface};
                color: {cls.c.text};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.lg}px;
                padding: {cls.sp._2}px {cls.sp._3}px;
                font-size: {cls.fs.xs}px;
            }}

            /* Scroll Areas */
            QScrollArea {{
                border: none;
                background: transparent;
            }}

            {cls.scrollbar()}

            /* Inputs */
            QLineEdit {{
                {cls.input()}
            }}
            QLineEdit:focus {{
                border-color: {cls.c.primary};
            }}
            QLineEdit::placeholder {{
                color: {cls.c.text_muted};
            }}

            QTextEdit, QPlainTextEdit {{
                background: {cls.c.bg_input};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                padding: {cls.sp._3}px {cls.sp._4}px;
                color: {cls.c.text};
                font-size: {cls.fs.sm}px;
            }}
            QTextEdit:focus, QPlainTextEdit:focus {{
                border-color: {cls.c.primary};
            }}

            /* Combobox */
            {cls.combobox()}

            /* Checkbox */
            {cls.checkbox()}

            /* SpinBox */
            QSpinBox, QDoubleSpinBox {{
                background: {cls.c.bg_input};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                padding: {cls.sp._3}px {cls.sp._4}px;
                min-height: 44px;
                color: {cls.c.text};
                font-size: {cls.fs.sm}px;
            }}
            QSpinBox:focus, QDoubleSpinBox:focus {{
                border-color: {cls.c.primary};
            }}
            QSpinBox::up-button, QSpinBox::down-button,
            QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
                background: {cls.c.bg_hover};
                border: none;
                width: 24px;
            }}

            /* Progress Bar */
            {cls.progress_bar()}

            /* List Widget */
            QListWidget {{
                background: {cls.c.bg_surface};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                padding: {cls.sp._2}px;
            }}
            QListWidget::item {{
                padding: {cls.sp._3}px {cls.sp._4}px;
                border-radius: {cls.r.lg}px;
            }}
            QListWidget::item:selected {{
                background: {cls.c.primary};
            }}
            QListWidget::item:hover:!selected {{
                background: {cls.c.bg_hover};
            }}

            /* Tab Widget */
            QTabWidget::pane {{
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                background: {cls.c.bg_surface};
            }}
            QTabBar::tab {{
                background: transparent;
                color: {cls.c.text_secondary};
                padding: {cls.sp._4}px {cls.sp._6}px;
                border-bottom: 3px solid transparent;
                font-weight: {cls.fw.semibold};
                font-size: {cls.fs.sm}px;
            }}
            QTabBar::tab:selected {{
                color: {cls.c.text};
                border-bottom-color: {cls.c.primary};
            }}
            QTabBar::tab:hover:!selected {{
                color: {cls.c.text};
            }}

            /* Dialog */
            QDialog {{
                background: {cls.c.bg_base};
            }}

            /* Group Box */
            QGroupBox {{
                background: {cls.c.bg_surface};
                border: 1px solid {cls.c.border};
                border-radius: {cls.r.xl}px;
                margin-top: {cls.sp._4}px;
                padding: {cls.sp._5}px {cls.sp._4}px {cls.sp._4}px {cls.sp._4}px;
                font-weight: {cls.fw.semibold};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: {cls.sp._4}px;
                padding: 0 {cls.sp._2}px;
                color: {cls.c.text};
            }}

            /* Splitter */
            QSplitter::handle {{
                background: {cls.c.border};
            }}
            QSplitter::handle:horizontal {{
                width: 1px;
            }}
            QSplitter::handle:vertical {{
                height: 1px;
            }}

            /* Frame */
            QFrame {{
                border: none;
            }}

            /* Stacked Widget */
            QStackedWidget {{
                background: {cls.c.bg_base};
            }}
        """


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def get_stitch_stylesheet() -> str:
    """Get the complete Stitch stylesheet for the application"""
    return S.global_stylesheet()


def spacing(size: int) -> int:
    """Get spacing value - size is Tailwind-like (1=4px, 2=8px, etc.)"""
    mapping = {
        0: 0, 1: 4, 2: 8, 3: 12, 4: 16, 5: 20, 6: 24,
        7: 28, 8: 32, 9: 36, 10: 40, 12: 48, 14: 56, 16: 64
    }
    return mapping.get(size, size * 4)


def px(value: int) -> str:
    """Convert to px string"""
    return f"{value}px"
