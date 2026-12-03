#!/usr/bin/env python3
"""
Modern Theme System for Job Hunter Bot

Provides a sleek, modern glassmorphism design with:
- Vibrant color schemes
- Smooth gradients
- Glass-like transparency effects
- Consistent spacing and typography
"""

from dataclasses import dataclass
from typing import Dict


def _icon(name: str) -> str:
    """Absolute path (forward slashes) of a bundled icon, for use in stylesheets"""
    from pathlib import Path
    return (Path(__file__).resolve().parent.parent / "resources" / "icons" / name).as_posix()



@dataclass
class ColorPalette:
    """Modern color palette with glassmorphism support - Stitch Design System"""
    # Primary colors - Purple/Indigo gradient (Stitch)
    primary: str = "#6467f2"
    primary_hover: str = "#4f52c9"
    primary_light: str = "#818cf8"
    primary_dark: str = "#4245f0"
    primary_gradient: str = "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6467f2, stop:1 #8b5cf6)"

    # Secondary colors - Slate
    secondary: str = "#64748b"
    secondary_hover: str = "#475569"
    secondary_light: str = "#94a3b8"

    # Accent colors - Purple
    accent: str = "#8b5cf6"
    accent_hover: str = "#7c3aed"
    accent_light: str = "#a78bfa"

    # Success/Error/Warning/Info - Modern vibrant colors
    success: str = "#10b981"
    success_hover: str = "#059669"
    success_light: str = "#064e3b"
    success_gradient: str = "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #10b981, stop:1 #34d399)"

    error: str = "#ef4444"
    error_hover: str = "#dc2626"
    error_light: str = "#7f1d1d"
    error_gradient: str = "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ef4444, stop:1 #f87171)"

    warning: str = "#f59e0b"
    warning_hover: str = "#d97706"
    warning_light: str = "#78350f"

    info: str = "#0ea5e9"
    info_hover: str = "#0284c7"
    info_light: str = "#0c4a6e"

    # Backgrounds - Stitch dark theme layered design
    bg_primary: str = "#101122"
    bg_secondary: str = "#1c1c27"
    bg_tertiary: str = "#282839"
    bg_dark: str = "#0c0d19"
    bg_glass: str = "rgba(28, 28, 39, 0.85)"
    bg_glass_dark: str = "rgba(16, 17, 34, 0.9)"
    bg_hover: str = "#323246"
    bg_active: str = "#3b3c54"

    # Text colors - Stitch
    text_primary: str = "#ffffff"
    text_secondary: str = "#9d9db9"
    text_muted: str = "#6b6b80"
    text_light: str = "#ffffff"
    text_inverse: str = "#101122"

    # Borders - Stitch
    border_light: str = "#3b3c54"
    border_medium: str = "#4b4c6a"
    border_dark: str = "#282839"
    border_focus: str = "#6467f2"

    # Shadows - Soft, modern shadows
    shadow_xs: str = "0 1px 2px rgba(0, 0, 0, 0.3)"
    shadow_sm: str = "0 1px 3px rgba(0, 0, 0, 0.4)"
    shadow_md: str = "0 4px 6px rgba(0, 0, 0, 0.4)"
    shadow_lg: str = "0 10px 15px rgba(0, 0, 0, 0.4)"
    shadow_xl: str = "0 20px 25px rgba(0, 0, 0, 0.5)"
    shadow_inner: str = "inset 0 2px 4px rgba(0, 0, 0, 0.3)"
    shadow_glow: str = "0 0 20px rgba(100, 103, 242, 0.4)"
    shadow_primary: str = "0 0 15px rgba(100, 103, 242, 0.25)"

    # Additional UI colors
    overlay: str = "rgba(0, 0, 0, 0.6)"
    divider: str = "#3b3c54"

    # Sidebar specific - Stitch
    sidebar_bg: str = "#111118"
    sidebar_hover: str = "#1e1e2e"
    sidebar_active: str = "#6467f2"
    sidebar_text: str = "#ffffff"
    sidebar_text_muted: str = "#9d9db9"

    # Card and surface colors - Stitch
    card_bg: str = "#1c1c27"
    card_hover: str = "#232330"
    card_border: str = "#3b3c54"

    # Input colors - Stitch
    input_bg: str = "#282839"
    input_border: str = "#3b3c54"
    input_focus: str = "#6467f2"

    # Status colors for Kanban
    status_applied: str = "#3b82f6"  # Blue
    status_reviewing: str = "#8b5cf6"  # Purple
    status_interview: str = "#f59e0b"  # Amber
    status_offer: str = "#10b981"  # Green
    status_rejected: str = "#ef4444"  # Red


# Default theme - Now using Stitch dark colors as default
LIGHT_THEME = ColorPalette(bg_primary="#f8fafc", bg_secondary="#ffffff", text_primary="#111827", text_secondary="#475569")

# Dark theme - Stitch Design System
DARK_THEME = ColorPalette(
    # Primary colors - Purple/Indigo (Stitch)
    primary="#6467f2",
    primary_hover="#5558d9",
    primary_light="#818cf8",
    primary_dark="#4245f0",
    primary_gradient="qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6467f2, stop:1 #8b5cf6)",

    # Secondary colors
    secondary="#9d9db9",
    secondary_hover="#b8b8d0",
    secondary_light="#6b6b80",

    # Accent colors - Purple
    accent="#8b5cf6",
    accent_hover="#a78bfa",
    accent_light="#7c3aed",

    # Status colors
    success="#10b981",
    success_hover="#34d399",
    success_light="#064e3b",
    success_gradient="qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #10b981, stop:1 #34d399)",

    error="#ef4444",
    error_hover="#f87171",
    error_light="#7f1d1d",
    error_gradient="qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ef4444, stop:1 #f87171)",

    warning="#f59e0b",
    warning_hover="#fbbf24",
    warning_light="#78350f",

    info="#0ea5e9",
    info_hover="#38bdf8",
    info_light="#0c4a6e",

    # Backgrounds - Stitch layered design
    bg_primary="#101122",
    bg_secondary="#1c1c27",
    bg_tertiary="#282839",
    bg_dark="#0c0d19",
    bg_glass="rgba(28, 28, 39, 0.85)",
    bg_glass_dark="rgba(16, 17, 34, 0.9)",
    bg_hover="#323246",
    bg_active="#3f3f5a",

    # Text colors - Stitch
    text_primary="#ffffff",
    text_secondary="#9d9db9",
    text_muted="#6b6b80",
    text_light="#ffffff",
    text_inverse="#101122",

    # Borders - Stitch
    border_light="#3b3c54",
    border_medium="#4b4c6a",
    border_dark="#282839",
    border_focus="#6467f2",

    # Shadows
    shadow_xs="0 1px 2px rgba(0, 0, 0, 0.3)",
    shadow_sm="0 1px 3px rgba(0, 0, 0, 0.4)",
    shadow_md="0 4px 6px rgba(0, 0, 0, 0.4)",
    shadow_lg="0 10px 15px rgba(0, 0, 0, 0.4)",
    shadow_xl="0 20px 25px rgba(0, 0, 0, 0.5)",
    shadow_inner="inset 0 2px 4px rgba(0, 0, 0, 0.3)",
    shadow_glow="0 0 20px rgba(100, 103, 242, 0.4)",
    shadow_primary="0 0 15px rgba(100, 103, 242, 0.25)",

    overlay="rgba(0, 0, 0, 0.6)",
    divider="#3b3c54",

    # Sidebar - Stitch
    sidebar_bg="#111118",
    sidebar_hover="#1e1e2e",
    sidebar_active="#6467f2",
    sidebar_text="#ffffff",
    sidebar_text_muted="#9d9db9",

    # Card and surface colors - Stitch
    card_bg="#1c1c27",
    card_hover="#232330",
    card_border="#3b3c54",

    # Input colors - Stitch
    input_bg="#282839",
    input_border="#3b3c54",
    input_focus="#6467f2",

    # Status colors for Kanban
    status_applied="#3b82f6",  # Blue
    status_reviewing="#8b5cf6",  # Purple
    status_interview="#f59e0b",  # Amber
    status_offer="#10b981",  # Green
    status_rejected="#ef4444"  # Red
)


# Paksoft theme - the same design language as paksofts.com ("Modern Heritage" tokens, Swiss-style monochrome base):
# near-black text on white/ivory, hairline #e0e0e0 borders, Iznik turquoise key actions, terracotta highlights,
# lapis for information, saffron for caution.
PAKSOFT_THEME = ColorPalette(
    primary="#0e7c7b", primary_hover="#095d5c", primary_light="#e6f2f2", primary_dark="#095d5c",
    primary_gradient="qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0e7c7b, stop:1 #095d5c)",
    secondary="#666666", secondary_hover="#333333", secondary_light="#999999",
    accent="#c4572e", accent_hover="#a8441f", accent_light="#f9ece5",
    success="#0e7c7b", success_hover="#095d5c", success_light="#e6f2f2",
    success_gradient="qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0e7c7b, stop:1 #14958f)",
    error="#c0392b", error_hover="#a33024", error_light="#fdeaea",
    error_gradient="qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #c0392b, stop:1 #d4574a)",
    warning="#b9770e", warning_hover="#9c640c", warning_light="#fdf3e1",
    info="#1a3a6b", info_hover="#122a4f", info_light="#e8eef7",
    bg_primary="#f8f8f8", bg_secondary="#ffffff", bg_tertiary="#f5f5f3", bg_dark="#1a1a1a",
    bg_glass="rgba(255, 255, 255, 0.85)", bg_glass_dark="rgba(26, 26, 26, 0.9)",
    bg_hover="#f2f2f0", bg_active="#e9e9e6",
    text_primary="#1a1a1a", text_secondary="#555555", text_muted="#8a8a8a", text_light="#ffffff", text_inverse="#ffffff",
    border_light="#e0e0e0", border_medium="#cfcfcf", border_dark="#ebebeb", border_focus="#0e7c7b",
    shadow_xs="0 1px 2px rgba(0, 0, 0, 0.04)", shadow_sm="0 1px 3px rgba(0, 0, 0, 0.04)",
    shadow_md="0 2px 8px rgba(0, 0, 0, 0.06)", shadow_lg="0 4px 16px rgba(0, 0, 0, 0.08)",
    shadow_xl="0 12px 32px rgba(0, 0, 0, 0.10)", shadow_inner="inset 0 1px 2px rgba(0, 0, 0, 0.06)",
    shadow_glow="0 0 20px rgba(14, 124, 123, 0.25)", shadow_primary="0 0 15px rgba(14, 124, 123, 0.18)",
    overlay="rgba(26, 26, 26, 0.45)", divider="#e0e0e0",
    sidebar_bg="#ffffff", sidebar_hover="#f5f5f3", sidebar_active="#0e7c7b", sidebar_text="#1a1a1a",
    sidebar_text_muted="#666666",
    card_bg="#ffffff", card_hover="#fafafa", card_border="#e0e0e0",
    input_bg="#ffffff", input_border="#e0e0e0", input_focus="#0e7c7b",
    status_applied="#1a3a6b", status_reviewing="#c4572e", status_interview="#b9770e", status_offer="#0e7c7b",
    status_rejected="#c0392b",
)


class Theme:
    """Theme manager. Default is the Paksoft theme (paksofts.com look); 'dark' and 'light' remain available."""

    _current_theme: ColorPalette = PAKSOFT_THEME
    _theme_name: str = "paksoft"

    @classmethod
    def set_theme(cls, theme_name: str):
        """Set the current theme ('paksoft' | 'dark' | 'light')"""
        if theme_name == "light":
            cls._current_theme, cls._theme_name = LIGHT_THEME, "light"
        elif theme_name == "dark":
            cls._current_theme, cls._theme_name = DARK_THEME, "dark"
        else:
            cls._current_theme, cls._theme_name = PAKSOFT_THEME, "paksoft"
        try:                                   # keep the Stitch helper colours in step with the palette
            from gui.styles import stitch
            stitch.Colors.sync(cls._current_theme)
        except Exception:   # noqa: BLE001 - styling must never break startup
            pass

    @staticmethod
    def tint(color: str, alpha: float) -> str:
        """rgba() string for a #rrggbb colour, e.g. a soft background behind a coloured label"""
        color = color.lstrip("#")
        r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4))
        return f"rgba({r}, {g}, {b}, {alpha})"

    @classmethod
    def get_colors(cls) -> ColorPalette:
        """Get current color palette"""
        return cls._current_theme

    @classmethod
    def get_theme_name(cls) -> str:
        """Get current theme name"""
        return cls._theme_name

    @classmethod
    def is_dark(cls) -> bool:
        """Check if a dark theme is active"""
        return cls._theme_name == "dark"

    @classmethod
    def get_card_colors(cls) -> dict:
        """Get colors for card components"""
        c = cls._current_theme
        return {
            'bg': getattr(c, 'card_bg', c.bg_secondary),
            'hover': getattr(c, 'card_hover', c.bg_hover),
            'border': getattr(c, 'card_border', c.border_light),
        }

    @classmethod
    def get_input_colors(cls) -> dict:
        """Get colors for input components"""
        c = cls._current_theme
        return {
            'bg': getattr(c, 'input_bg', c.bg_tertiary),
            'border': getattr(c, 'input_border', c.border_light),
            'focus': getattr(c, 'input_focus', c.primary),
        }

    @classmethod
    def get_status_colors(cls) -> dict:
        """Get colors for status indicators (Kanban)"""
        c = cls._current_theme
        return {
            'applied': getattr(c, 'status_applied', '#3b82f6'),
            'reviewing': getattr(c, 'status_reviewing', '#8b5cf6'),
            'interview': getattr(c, 'status_interview', '#f59e0b'),
            'offer': getattr(c, 'status_offer', '#10b981'),
            'rejected': getattr(c, 'status_rejected', '#ef4444'),
        }


class StyleSheets:
    """Generate modern stylesheets for various widget types"""

    @staticmethod
    def get_application_style() -> str:
        """Get main application stylesheet with Stitch design"""
        c = Theme.get_colors()
        card_colors = Theme.get_card_colors()
        input_colors = Theme.get_input_colors()
        return f"""
            * {{
                font-family: 'Inter', 'SF Pro Display', 'Segoe UI', 'Roboto', -apple-system, BlinkMacSystemFont, sans-serif;
            }}

            QMainWindow {{
                background-color: {c.bg_primary};
            }}

            QWidget {{
                font-size: 13px;
                color: {c.text_primary};
                background-color: transparent;
            }}

            QLabel {{
                background: transparent;
                border: none;
            }}

            QToolTip {{
                background-color: {c.bg_tertiary};
                color: {c.text_light};
                border: 1px solid {c.border_light};
                padding: 8px 12px;
                border-radius: 8px;
                font-size: 12px;
            }}

            QTabWidget::pane {{
                border: 1px solid {c.border_light};
                background-color: {c.bg_secondary};
                border-radius: 12px;
                padding: 4px;
            }}

            QTabBar::tab {{
                background-color: transparent;
                border: none;
                padding: 12px 24px;
                margin-right: 4px;
                border-bottom: 3px solid transparent;
                color: {c.text_secondary};
                font-weight: 600;
                font-size: 14px;
            }}

            QTabBar::tab:selected {{
                color: {c.text_primary};
                border-bottom-color: {c.primary};
            }}

            QTabBar::tab:hover:!selected {{
                color: {c.text_primary};
            }}

            QMenuBar {{
                background-color: {c.sidebar_bg};
                border-bottom: 1px solid {c.border_light};
                padding: 4px 8px;
            }}

            QMenuBar::item {{
                background-color: transparent;
                padding: 8px 16px;
                border-radius: 8px;
                color: {c.text_secondary};
            }}

            QMenuBar::item:selected {{
                background-color: {c.bg_hover};
                color: {c.text_primary};
            }}

            QMenu {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 8px;
            }}

            QMenu::item {{
                padding: 10px 24px 10px 16px;
                border-radius: 8px;
                color: {c.text_primary};
            }}

            QMenu::item:selected {{
                background-color: {c.bg_hover};
            }}

            QMenu::separator {{
                height: 1px;
                background-color: {c.border_light};
                margin: 6px 12px;
            }}

            QToolBar {{
                background-color: {c.bg_secondary};
                border: none;
                border-bottom: 1px solid {c.border_light};
                padding: 8px 16px;
                spacing: 8px;
            }}

            QToolBar::separator {{
                width: 1px;
                background-color: {c.border_light};
                margin: 0 8px;
            }}

            QToolButton {{
                background-color: transparent;
                border: none;
                border-radius: 10px;
                padding: 10px 16px;
                color: {c.text_secondary};
                font-weight: 500;
            }}

            QToolButton:hover {{
                background-color: {c.bg_hover};
                color: {c.text_primary};
            }}

            QToolButton:pressed {{
                background-color: {c.bg_active};
            }}

            QSplitter::handle {{
                background-color: {c.border_light};
            }}

            QSplitter::handle:horizontal {{
                width: 1px;
            }}

            QSplitter::handle:vertical {{
                height: 1px;
            }}

            QFrame {{
                border: none;
            }}

            QScrollArea {{
                border: none;
                background-color: transparent;
            }}

            QScrollArea > QWidget > QWidget {{
                background-color: transparent;
            }}

            QStackedWidget {{
                background-color: {c.bg_primary};
            }}
        """

    @staticmethod
    def get_button_style(button_type: str = "primary") -> str:
        """Get modern button stylesheet with gradients and smooth transitions"""
        c = Theme.get_colors()

        styles = {
            "primary": f"""
                QPushButton {{
                    padding: 10px 20px;
                    font-size: 13px;
                    font-weight: 600;
                    border: none;
                    border-radius: 10px;
                    background: {c.primary_gradient};
                    color: {c.text_light};
                    min-width: 80px;
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background: {c.primary_hover};
                }}
                QPushButton:pressed {{
                    background: {c.primary_dark};
                    padding: 11px 20px 9px 20px;
                }}
                QPushButton:disabled {{
                    background: {c.bg_tertiary};
                    color: {c.text_muted};
                }}
            """,
            "secondary": f"""
                QPushButton {{
                    padding: 10px 20px;
                    font-size: 13px;
                    font-weight: 600;
                    border: 1px solid {c.border_medium};
                    border-radius: 10px;
                    background-color: {c.bg_secondary};
                    color: {c.text_primary};
                    min-width: 80px;
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background-color: {c.bg_hover};
                    border-color: {c.border_dark};
                }}
                QPushButton:pressed {{
                    background-color: {c.bg_active};
                    padding: 11px 20px 9px 20px;
                }}
                QPushButton:disabled {{
                    background-color: {c.bg_tertiary};
                    color: {c.text_muted};
                    border-color: {c.border_light};
                }}
            """,
            "success": f"""
                QPushButton {{
                    padding: 10px 20px;
                    font-size: 13px;
                    font-weight: 600;
                    border: none;
                    border-radius: 10px;
                    background: {c.success_gradient};
                    color: {c.text_light};
                    min-width: 80px;
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background: {c.success_hover};
                }}
                QPushButton:pressed {{
                    padding: 11px 20px 9px 20px;
                }}
                QPushButton:disabled {{
                    background: {c.bg_tertiary};
                    color: {c.text_muted};
                }}
            """,
            "danger": f"""
                QPushButton {{
                    padding: 10px 20px;
                    font-size: 13px;
                    font-weight: 600;
                    border: none;
                    border-radius: 10px;
                    background: {c.error_gradient};
                    color: {c.text_light};
                    min-width: 80px;
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background: {c.error_hover};
                }}
                QPushButton:pressed {{
                    padding: 11px 20px 9px 20px;
                }}
                QPushButton:disabled {{
                    background: {c.bg_tertiary};
                    color: {c.text_muted};
                }}
            """,
            "ghost": f"""
                QPushButton {{
                    padding: 10px 20px;
                    font-size: 13px;
                    font-weight: 500;
                    border: none;
                    border-radius: 10px;
                    background-color: transparent;
                    color: {c.text_secondary};
                    min-height: 20px;
                }}
                QPushButton:hover {{
                    background-color: {c.bg_hover};
                    color: {c.text_primary};
                }}
                QPushButton:pressed {{
                    background-color: {c.bg_active};
                }}
            """,
            "link": f"""
                QPushButton {{
                    padding: 6px 12px;
                    font-size: 13px;
                    font-weight: 500;
                    border: none;
                    background-color: transparent;
                    color: {c.primary};
                }}
                QPushButton:hover {{
                    color: {c.primary_hover};
                    text-decoration: underline;
                }}
            """,
            "icon": f"""
                QPushButton {{
                    padding: 8px;
                    border: none;
                    border-radius: 8px;
                    background-color: transparent;
                    color: {c.text_secondary};
                }}
                QPushButton:hover {{
                    background-color: {c.bg_hover};
                    color: {c.text_primary};
                }}
                QPushButton:pressed {{
                    background-color: {c.bg_active};
                }}
            """
        }
        return styles.get(button_type, styles["primary"])

    @staticmethod
    def get_input_style() -> str:
        """Get Stitch-style input field stylesheet"""
        c = Theme.get_colors()
        input_colors = Theme.get_input_colors()
        return f"""
            QLineEdit, QTextEdit, QPlainTextEdit {{
                padding: 12px 16px;
                border: 1px solid {input_colors['border']};
                border-radius: 12px;
                background-color: {input_colors['bg']};
                color: {c.text_primary};
                font-size: 14px;
                selection-background-color: {c.primary};
                selection-color: {c.text_light};
            }}
            QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover {{
                border-color: {c.border_medium};
            }}
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
                border-color: {input_colors['focus']};
                border-width: 2px;
                padding: 11px 15px;
            }}
            QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {{
                background-color: {c.bg_dark};
                color: {c.text_muted};
                border-color: {c.border_dark};
            }}
            QLineEdit::placeholder {{
                color: {c.text_muted};
            }}
        """

    @staticmethod
    def get_combobox_style() -> str:
        """Get modern combobox stylesheet"""
        c = Theme.get_colors()
        return f"""
            QComboBox {{
                padding: 10px 16px;
                padding-right: 40px;
                border: 1px solid {c.border_light};
                border-radius: 10px;
                background-color: {c.bg_secondary};
                color: {c.text_primary};
                font-size: 13px;
                min-width: 120px;
                combobox-popup: 0;
            }}
            QComboBox:hover {{
                border-color: {c.border_medium};
            }}
            QComboBox:focus {{
                border-color: {c.primary};
                border-width: 2px;
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 32px;
                border: none;
                border-left: 1px solid {c.border_light};
                border-top-right-radius: 10px;
                border-bottom-right-radius: 10px;
                background-color: transparent;
            }}
            QComboBox::down-arrow {{
                image: url({_icon('chevron-down.svg')});
                width: 14px;
                height: 14px;
            }}
            QComboBox QAbstractItemView {{
                color: {c.text_primary};
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 10px;
                padding: 6px;
                selection-background-color: {c.primary};
                selection-color: {c.text_light};
                outline: none;
            }}
            QComboBox QAbstractItemView::item {{
                padding: 8px 12px;
                border-radius: 6px;
                min-height: 24px;
            }}
            QComboBox QAbstractItemView::item:hover {{
                background-color: {c.bg_hover};
            }}
        """

    @staticmethod
    def get_checkbox_style() -> str:
        """Get modern checkbox stylesheet"""
        c = Theme.get_colors()
        return f"""
            QCheckBox, QRadioButton {{
                spacing: 10px;
                font-size: 13px;
                color: {c.text_primary};
                padding: 4px 0;
            }}
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
                border: 2px solid {c.border_medium};
                border-radius: 6px;
                background-color: {c.bg_secondary};
            }}
            QCheckBox::indicator:hover {{
                border-color: {c.primary};
            }}
            QCheckBox::indicator:checked {{
                background-color: {c.primary};
                border-color: {c.primary};
                image: url({_icon('check-white.svg')});
            }}
            QRadioButton::indicator {{
                width: 20px;
                height: 20px;
                border: 2px solid {c.border_medium};
                border-radius: 10px;
                background-color: {c.bg_secondary};
            }}
            QRadioButton::indicator:hover {{
                border-color: {c.primary};
            }}
            QRadioButton::indicator:checked {{
                background-color: {c.bg_secondary};
                border-color: {c.primary};
                border-width: 6px;
            }}
        """

    @staticmethod
    def get_table_style() -> str:
        """Get modern table stylesheet"""
        c = Theme.get_colors()
        return f"""
            QTableWidget, QTableView {{
                gridline-color: {c.border_light};
                background-color: {c.bg_secondary};
                alternate-background-color: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                selection-background-color: {c.primary_light};
                selection-color: {c.text_primary};
            }}
            QTableWidget::item, QTableView::item {{
                padding: 12px 16px;
                border-bottom: 1px solid {c.border_light};
            }}
            QTableWidget::item:selected, QTableView::item:selected {{
                background-color: {c.primary};
                color: {c.text_light};
            }}
            QTableWidget::item:hover, QTableView::item:hover {{
                background-color: {c.bg_hover};
            }}
            QHeaderView {{
                background-color: transparent;
            }}
            QHeaderView::section {{
                background-color: {c.bg_tertiary};
                color: {c.text_secondary};
                padding: 14px 16px;
                border: none;
                border-bottom: 2px solid {c.border_light};
                font-weight: 600;
                font-size: 12px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            QHeaderView::section:first {{
                border-top-left-radius: 12px;
            }}
            QHeaderView::section:last {{
                border-top-right-radius: 12px;
            }}
            QTableCornerButton::section {{
                background-color: {c.bg_tertiary};
                border: none;
            }}
        """

    @staticmethod
    def get_scrollbar_style() -> str:
        """Get modern, sleek scrollbar stylesheet"""
        c = Theme.get_colors()
        return f"""
            QScrollBar:vertical {{
                border: none;
                background-color: transparent;
                width: 12px;
                margin: 4px 2px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {c.border_medium};
                min-height: 40px;
                border-radius: 4px;
                margin: 0 2px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {c.secondary};
            }}
            QScrollBar::handle:vertical:pressed {{
                background-color: {c.secondary_hover};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
                background: none;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: none;
            }}

            QScrollBar:horizontal {{
                border: none;
                background-color: transparent;
                height: 12px;
                margin: 2px 4px;
            }}
            QScrollBar::handle:horizontal {{
                background-color: {c.border_medium};
                min-width: 40px;
                border-radius: 4px;
                margin: 2px 0;
            }}
            QScrollBar::handle:horizontal:hover {{
                background-color: {c.secondary};
            }}
            QScrollBar::handle:horizontal:pressed {{
                background-color: {c.secondary_hover};
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                width: 0;
                background: none;
            }}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
                background: none;
            }}
        """

    @staticmethod
    def get_dialog_style() -> str:
        """Get modern dialog stylesheet"""
        c = Theme.get_colors()
        return f"""
            QDialog {{
                background-color: {c.bg_primary};
            }}

            QDialog QLabel {{
                color: {c.text_primary};
            }}

            QDialog QGroupBox {{
                font-weight: 600;
                font-size: 13px;
                border: 1px solid {c.border_light};
                border-radius: 12px;
                margin-top: 16px;
                padding: 20px 16px 16px 16px;
                background-color: {c.bg_secondary};
            }}

            QDialog QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 16px;
                top: 8px;
                padding: 0 8px;
                background-color: {c.bg_secondary};
                color: {c.text_primary};
            }}
        """

    @staticmethod
    def get_card_style(elevated: bool = True) -> str:
        """Get Stitch-style card/panel stylesheet"""
        c = Theme.get_colors()
        card_colors = Theme.get_card_colors()
        border = f"border: 1px solid {card_colors['border']};" if not elevated else f"border: 1px solid {c.border_dark};"
        return f"""
            QFrame {{
                background-color: {card_colors['bg']};
                {border}
                border-radius: 12px;
                padding: 20px;
            }}
            QFrame:hover {{
                background-color: {card_colors['hover']};
                border-color: {c.primary}40;
            }}
        """

    @staticmethod
    def get_card_style_no_hover() -> str:
        """Get Stitch-style card without hover effect"""
        c = Theme.get_colors()
        card_colors = Theme.get_card_colors()
        return f"""
            QFrame {{
                background-color: {card_colors['bg']};
                border: 1px solid {card_colors['border']};
                border-radius: 12px;
                padding: 20px;
            }}
        """

    @staticmethod
    def get_progress_bar_style() -> str:
        """Get modern progress bar stylesheet"""
        c = Theme.get_colors()
        return f"""
            QProgressBar {{
                border: none;
                border-radius: 6px;
                background-color: {c.bg_tertiary};
                text-align: center;
                color: {c.text_primary};
                font-size: 11px;
                font-weight: 600;
                height: 12px;
            }}
            QProgressBar::chunk {{
                background: {c.primary_gradient};
                border-radius: 6px;
            }}
        """

    @staticmethod
    def get_slider_style() -> str:
        """Get modern slider stylesheet"""
        c = Theme.get_colors()
        return f"""
            QSlider::groove:horizontal {{
                border: none;
                background-color: {c.bg_tertiary};
                height: 8px;
                border-radius: 4px;
            }}
            QSlider::handle:horizontal {{
                background: {c.primary_gradient};
                width: 20px;
                height: 20px;
                margin: -6px 0;
                border-radius: 10px;
                border: 2px solid {c.bg_secondary};
            }}
            QSlider::handle:horizontal:hover {{
                background: {c.primary_hover};
                width: 22px;
                height: 22px;
                margin: -7px 0;
                border-radius: 11px;
            }}
            QSlider::sub-page:horizontal {{
                background: {c.primary_gradient};
                border-radius: 4px;
            }}
        """

    @staticmethod
    def get_label_style(label_type: str = "default") -> str:
        """Get label stylesheet"""
        c = Theme.get_colors()

        styles = {
            "default": f"color: {c.text_primary}; font-size: 13px;",
            "heading": f"color: {c.text_primary}; font-size: 28px; font-weight: 700; letter-spacing: -0.5px;",
            "subheading": f"color: {c.text_primary}; font-size: 18px; font-weight: 600;",
            "title": f"color: {c.text_primary}; font-size: 15px; font-weight: 600;",
            "body": f"color: {c.text_secondary}; font-size: 13px; line-height: 1.5;",
            "caption": f"color: {c.text_muted}; font-size: 12px;",
            "muted": f"color: {c.text_muted}; font-size: 12px;",
            "success": f"color: {c.success}; font-size: 13px; font-weight: 500;",
            "error": f"color: {c.error}; font-size: 13px; font-weight: 500;",
            "warning": f"color: {c.warning}; font-size: 13px; font-weight: 500;",
            "info": f"color: {c.info}; font-size: 13px; font-weight: 500;",
            "overline": f"color: {c.text_muted}; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; font-weight: 600;"
        }
        return f"QLabel {{ {styles.get(label_type, styles['default'])} }}"

    @staticmethod
    def get_spinbox_style() -> str:
        """Get modern spinbox stylesheet"""
        c = Theme.get_colors()
        return f"""
            QSpinBox, QDoubleSpinBox {{
                padding: 10px 16px;
                border: 1px solid {c.border_light};
                border-radius: 10px;
                background-color: {c.bg_secondary};
                color: {c.text_primary};
                font-size: 13px;
            }}
            QSpinBox:hover, QDoubleSpinBox:hover {{
                border-color: {c.border_medium};
            }}
            QSpinBox:focus, QDoubleSpinBox:focus {{
                border-color: {c.primary};
                border-width: 2px;
            }}
            QSpinBox::up-button, QDoubleSpinBox::up-button {{
                subcontrol-origin: border;
                subcontrol-position: top right;
                width: 28px;
                border: none;
                border-left: 1px solid {c.border_light};
                border-top-right-radius: 10px;
                background-color: {c.bg_tertiary};
            }}
            QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover {{
                background-color: {c.bg_hover};
            }}
            QSpinBox::down-button, QDoubleSpinBox::down-button {{
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                width: 28px;
                border: none;
                border-left: 1px solid {c.border_light};
                border-bottom-right-radius: 10px;
                background-color: {c.bg_tertiary};
            }}
            QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
                background-color: {c.bg_hover};
            }}
        """

    @staticmethod
    def get_list_style() -> str:
        """Get modern list widget stylesheet"""
        c = Theme.get_colors()
        return f"""
            QListWidget, QListView {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 8px;
                outline: none;
            }}
            QListWidget::item, QListView::item {{
                padding: 12px 16px;
                border-radius: 8px;
                color: {c.text_primary};
                margin: 2px 0;
            }}
            QListWidget::item:selected, QListView::item:selected {{
                background-color: {c.primary};
                color: {c.text_light};
            }}
            QListWidget::item:hover:!selected, QListView::item:hover:!selected {{
                background-color: {c.bg_hover};
            }}
        """

    @staticmethod
    def get_sidebar_style() -> str:
        """Get Stitch-style sidebar stylesheet"""
        c = Theme.get_colors()
        return f"""
            QWidget#sidebar {{
                background-color: {c.sidebar_bg};
                border: none;
                border-right: 1px solid {c.border_dark};
            }}

            QWidget#sidebar QLabel {{
                color: {c.sidebar_text};
            }}

            QWidget#sidebar QLabel#section_label {{
                color: {c.sidebar_text_muted};
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1px;
            }}

            QWidget#sidebar QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: 10px;
                padding: 12px 16px;
                text-align: left;
                color: {c.sidebar_text_muted};
                font-size: 14px;
                font-weight: 500;
            }}

            QWidget#sidebar QPushButton:hover {{
                background-color: {c.sidebar_hover};
                color: {c.sidebar_text};
            }}

            QWidget#sidebar QPushButton:checked,
            QWidget#sidebar QPushButton[active="true"] {{
                background-color: {Theme.tint(c.primary, 0.12)};
                color: {c.primary};
                font-weight: 600;
            }}

            QWidget#sidebar QPushButton:pressed {{
                background-color: {c.bg_active};
            }}
        """

    @staticmethod
    def get_nav_button_style(active: bool = False) -> str:
        """Get navigation button style for sidebar"""
        c = Theme.get_colors()
        if active:
            return f"""
                QPushButton {{
                    background-color: {Theme.tint(c.primary, 0.12)};
                    border: none;
                    border-radius: 10px;
                    padding: 12px 16px;
                    text-align: left;
                    color: {c.primary};
                    font-size: 14px;
                    font-weight: 600;
                }}
            """
        return f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: 10px;
                padding: 12px 16px;
                text-align: left;
                color: {c.sidebar_text_muted};
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {c.sidebar_hover};
                color: {c.sidebar_text};
            }}
        """

    @staticmethod
    def get_status_bar_style() -> str:
        """Get Stitch-style status bar stylesheet"""
        c = Theme.get_colors()
        return f"""
            QStatusBar {{
                background-color: {c.bg_secondary};
                border-top: 1px solid {c.border_light};
                padding: 8px 16px;
                color: {c.text_secondary};
                font-size: 12px;
            }}
            QStatusBar::item {{
                border: none;
            }}
        """

    @staticmethod
    def get_toggle_style() -> str:
        """Get Stitch-style toggle switch stylesheet"""
        c = Theme.get_colors()
        return f"""
            QCheckBox::indicator {{
                width: 44px;
                height: 24px;
                border-radius: 12px;
                background-color: {c.bg_tertiary};
                border: none;
            }}
            QCheckBox::indicator:checked {{
                background-color: {c.primary};
            }}
            QCheckBox::indicator:hover {{
                background-color: {c.bg_hover};
            }}
            QCheckBox::indicator:checked:hover {{
                background-color: {c.primary_hover};
            }}
        """

    @staticmethod
    def get_tag_style(variant: str = "default") -> str:
        """Get Stitch-style tag/chip stylesheet"""
        c = Theme.get_colors()
        variants = {
            "default": (c.bg_tertiary, c.text_secondary, c.border_light),
            "primary": (Theme.tint(c.primary, 0.12), c.primary, c.primary),
            "success": (f"rgba(16, 185, 129, 0.15)", c.success, c.success),
            "warning": (f"rgba(245, 158, 11, 0.15)", c.warning, c.warning),
            "error": (f"rgba(239, 68, 68, 0.15)", c.error, c.error),
            "info": (f"rgba(14, 165, 233, 0.15)", c.info, c.info),
        }
        bg, text, border = variants.get(variant, variants["default"])
        return f"""
            QLabel {{
                background-color: {bg};
                color: {text};
                border: 1px solid {border}40;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 500;
            }}
        """

    @staticmethod
    def get_stat_card_style() -> str:
        """Get Stitch-style stat card stylesheet"""
        c = Theme.get_colors()
        card_colors = Theme.get_card_colors()
        return f"""
            QFrame#stat_card {{
                background-color: {card_colors['bg']};
                border: 1px solid {card_colors['border']};
                border-radius: 16px;
                padding: 24px;
            }}
            QFrame#stat_card QLabel#stat_value {{
                color: {c.text_primary};
                font-size: 32px;
                font-weight: 700;
            }}
            QFrame#stat_card QLabel#stat_label {{
                color: {c.text_secondary};
                font-size: 14px;
                font-weight: 500;
            }}
            QFrame#stat_card QLabel#stat_change {{
                font-size: 12px;
                font-weight: 600;
            }}
        """

    @staticmethod
    def get_quick_action_card_style() -> str:
        """Get Stitch-style quick action card stylesheet"""
        c = Theme.get_colors()
        return f"""
            QFrame#action_card {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
                padding: 20px;
            }}
            QFrame#action_card:hover {{
                border-color: {c.primary}60;
                background-color: {c.bg_hover};
            }}
            QFrame#action_card QLabel#action_title {{
                color: {c.text_primary};
                font-size: 16px;
                font-weight: 600;
            }}
            QFrame#action_card QLabel#action_desc {{
                color: {c.text_secondary};
                font-size: 13px;
            }}
        """

    @staticmethod
    def get_job_card_style(selected: bool = False) -> str:
        """Get Stitch-style job card stylesheet"""
        c = Theme.get_colors()
        card_colors = Theme.get_card_colors()
        if selected:
            return f"""
                QFrame {{
                    background-color: {Theme.tint(c.primary, 0.1)};
                    border: 2px solid {c.primary};
                    border-radius: 12px;
                    padding: 16px;
                }}
            """
        return f"""
            QFrame {{
                background-color: {card_colors['bg']};
                border: 1px solid {card_colors['border']};
                border-radius: 12px;
                padding: 16px;
            }}
            QFrame:hover {{
                background-color: {card_colors['hover']};
                border-color: {c.primary}40;
            }}
        """

    @staticmethod
    def get_kanban_column_style(status: str = "default") -> str:
        """Get Stitch-style Kanban column stylesheet"""
        c = Theme.get_colors()
        status_colors = Theme.get_status_colors()
        color = status_colors.get(status, c.text_secondary)
        return f"""
            QFrame#kanban_column {{
                background-color: {c.bg_primary};
                border-radius: 12px;
                padding: 16px;
            }}
            QFrame#kanban_column QLabel#column_title {{
                color: {c.text_primary};
                font-size: 14px;
                font-weight: 600;
            }}
            QFrame#kanban_column QLabel#column_count {{
                background-color: {color}20;
                color: {color};
                border-radius: 10px;
                padding: 2px 8px;
                font-size: 12px;
                font-weight: 600;
            }}
        """

    @staticmethod
    def get_dialog_header_style() -> str:
        """Get Stitch-style dialog header stylesheet"""
        c = Theme.get_colors()
        return f"""
            QFrame#dialog_header {{
                background-color: transparent;
                border-bottom: 1px solid {c.border_light};
                padding: 24px;
            }}
            QFrame#dialog_header QLabel#dialog_title {{
                color: {c.text_primary};
                font-size: 24px;
                font-weight: 700;
            }}
            QFrame#dialog_header QLabel#dialog_subtitle {{
                color: {c.text_secondary};
                font-size: 14px;
            }}
        """

    @staticmethod
    def get_step_indicator_style(active: bool = False, completed: bool = False) -> str:
        """Get Stitch-style step indicator stylesheet"""
        c = Theme.get_colors()
        if completed:
            return f"""
                QFrame {{
                    background-color: {c.primary};
                    border-radius: 50%;
                    min-width: 32px;
                    max-width: 32px;
                    min-height: 32px;
                    max-height: 32px;
                }}
            """
        elif active:
            return f"""
                QFrame {{
                    background-color: {c.primary};
                    border-radius: 50%;
                    min-width: 32px;
                    max-width: 32px;
                    min-height: 32px;
                    max-height: 32px;
                }}
            """
        return f"""
            QFrame {{
                background-color: {c.bg_tertiary};
                border: 2px solid {c.border_light};
                border-radius: 50%;
                min-width: 32px;
                max-width: 32px;
                min-height: 32px;
                max-height: 32px;
            }}
        """

    @staticmethod
    def get_footer_style() -> str:
        """Get Stitch-style footer/action bar stylesheet"""
        c = Theme.get_colors()
        return f"""
            QFrame#footer {{
                background-color: {c.bg_secondary};
                border-top: 1px solid {c.border_light};
                padding: 16px 24px;
            }}
        """


def get_full_stylesheet() -> str:
    """Get combined stylesheet for the entire application - Stitch Design System"""
    return "\n".join([
        StyleSheets.get_application_style(),
        StyleSheets.get_input_style(),
        StyleSheets.get_combobox_style(),
        StyleSheets.get_checkbox_style(),
        StyleSheets.get_table_style(),
        StyleSheets.get_scrollbar_style(),
        StyleSheets.get_dialog_style(),
        StyleSheets.get_progress_bar_style(),
        StyleSheets.get_slider_style(),
        StyleSheets.get_spinbox_style(),
        StyleSheets.get_list_style(),
        StyleSheets.get_status_bar_style(),
        StyleSheets.get_sidebar_style(),
        StyleSheets.get_stat_card_style(),
        StyleSheets.get_footer_style(),
    ])


def get_stitch_colors() -> dict:
    """Get the Stitch design system colors as a dictionary for easy access"""
    c = Theme.get_colors()
    return {
        'primary': c.primary,
        'primary_hover': c.primary_hover,
        'primary_light': c.primary_light,
        'primary_dark': c.primary_dark,
        'bg_primary': c.bg_primary,
        'bg_secondary': c.bg_secondary,
        'bg_tertiary': c.bg_tertiary,
        'bg_hover': c.bg_hover,
        'text_primary': c.text_primary,
        'text_secondary': c.text_secondary,
        'text_muted': c.text_muted,
        'border_light': c.border_light,
        'border_medium': c.border_medium,
        'success': c.success,
        'error': c.error,
        'warning': c.warning,
        'info': c.info,
        'sidebar_bg': c.sidebar_bg,
        'sidebar_text': c.sidebar_text,
        'sidebar_text_muted': c.sidebar_text_muted,
    }
