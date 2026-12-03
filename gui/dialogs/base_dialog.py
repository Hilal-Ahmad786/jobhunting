#!/usr/bin/env python3
"""
Base Dialog Class for Job Hunter Bot - Stitch Design System

Provides common functionality for all application dialogs including:
- Stitch-styled header, content, and footer sections
- Centering on parent/screen
- Standard button layouts
- State persistence
- Consistent styling matching Stitch designs
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel, QFrame, QSizePolicy,
    QDialogButtonBox, QMessageBox, QApplication,
    QScrollArea
)
from PyQt6.QtCore import Qt, QSettings, QSize, QPoint
from PyQt6.QtGui import QKeyEvent
from typing import Optional, Dict, Any

from gui.styles.stitch import S, Colors, Spacing, Radius, FontSize, FontWeight


class BaseDialog(QDialog):
    """
    Base class for all application dialogs with Stitch design system.

    Layout structure:
    - Header (optional): title, subtitle, close button
    - Content: scrollable area for dialog content
    - Footer (optional): action buttons

    Provides:
    - Automatic centering on parent window or screen
    - Standard button layouts (OK/Cancel, Apply/Close, etc.)
    - State persistence (size, position)
    - Consistent Stitch styling
    """

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        title: str = "Dialog",
        width: int = 600,
        height: int = 500,
        resizable: bool = True,
        modal: bool = True,
        persist_state: bool = True
    ):
        super().__init__(parent)

        self._dialog_id = self.__class__.__name__
        self._persist_state = persist_state
        self._default_size = QSize(width, height)
        self._header_widget = None
        self._footer_widget = None

        # Basic setup
        self.setWindowTitle(title)
        self.setModal(modal)

        if not resizable:
            self.setFixedSize(width, height)
        else:
            self.setMinimumSize(400, 300)
            self.resize(width, height)

        # Apply base styling
        self._apply_styles()

        # Main layout - no margins, handled by sections
        self._main_layout = QVBoxLayout(self)
        self._main_layout.setContentsMargins(0, 0, 0, 0)
        self._main_layout.setSpacing(0)

        # Content area (to be populated by subclasses)
        self._content_widget = QWidget()
        self._content_widget.setObjectName("dialog_content")
        self._content_layout = QVBoxLayout(self._content_widget)
        self._content_layout.setContentsMargins(
            Spacing._8, Spacing._6, Spacing._8, Spacing._6
        )
        self._content_layout.setSpacing(Spacing._6)

        # Scrollable so content is never squashed/overlapped in a small dialog
        self._content_scroll = QScrollArea()
        self._content_scroll.setWidgetResizable(True)
        self._content_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._content_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._content_scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }")
        self._content_scroll.setWidget(self._content_widget)
        self._main_layout.addWidget(self._content_scroll, 1)

        # Restore state if enabled
        if persist_state:
            self._restore_state()

    def _apply_styles(self):
        """Apply Stitch dialog styles"""
        self.setStyleSheet(f"""
            QDialog {{
                background: {Colors.bg_elevated};
                border: 1px solid {Colors.border};
                border-radius: {Radius._2xl}px;
            }}

            QLabel {{
                background: transparent;
                color: {Colors.text};
            }}

            QWidget#dialog_content {{
                background: rgba(16, 17, 34, 0.5);
            }}

            QWidget#dialog_header {{
                background: {Colors.bg_elevated};
            }}

            QWidget#dialog_footer {{
                background: #151520;
                border-top: 1px solid {Colors.border};
            }}

            {S.scrollbar()}

            QScrollArea {{
                border: none;
                background: transparent;
            }}

            QGroupBox {{
                background: {Colors.bg_surface};
                border: 1px solid {Colors.border};
                border-radius: {Radius.xl}px;
                margin-top: {Spacing._4}px;
                padding: {Spacing._5}px {Spacing._4}px {Spacing._4}px {Spacing._4}px;
                font-weight: {FontWeight.semibold};
                font-size: {FontSize.sm}px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: {Spacing._4}px;
                padding: 0 {Spacing._2}px;
                color: {Colors.text};
                background: {Colors.bg_surface};
            }}
        """)

    def get_content_layout(self) -> QVBoxLayout:
        """Get the content layout for adding widgets"""
        return self._content_layout

    def add_header(self, title: str, subtitle: str = "", show_close: bool = True) -> QWidget:
        """
        Add a Stitch-styled header section to the dialog.

        Args:
            title: Main title text
            subtitle: Optional subtitle/description
            show_close: Whether to show close button

        Returns:
            The header widget
        """
        self._header_widget = QWidget()
        self._header_widget.setObjectName("dialog_header")

        header_layout = QVBoxLayout(self._header_widget)
        header_layout.setContentsMargins(
            Spacing._8, Spacing._8, Spacing._8, Spacing._4
        )
        header_layout.setSpacing(Spacing._6)

        # Top row: title and close button
        top_row = QHBoxLayout()
        top_row.setSpacing(Spacing._4)

        # Title section
        title_section = QVBoxLayout()
        title_section.setSpacing(Spacing._1)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            font-size: {FontSize._2xl}px;
            font-weight: {FontWeight.bold};
            color: {Colors.text};
            letter-spacing: -0.3px;
        """)
        title_section.addWidget(title_label)

        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setStyleSheet(f"""
                font-size: {FontSize.sm}px;
                color: {Colors.text_secondary};
            """)
            subtitle_label.setWordWrap(True)
            title_section.addWidget(subtitle_label)

        top_row.addLayout(title_section, 1)

        # Close button
        if show_close:
            close_btn = QPushButton("×")
            close_btn.setFixedSize(32, 32)
            close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            close_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {Colors.text_secondary};
                    border: none;
                    font-size: 20px;
                    font-weight: normal;
                }}
                QPushButton:hover {{
                    color: {Colors.text};
                }}
            """)
            close_btn.clicked.connect(self.reject)
            top_row.addWidget(close_btn)

        header_layout.addLayout(top_row)

        # Insert at top of main layout
        self._main_layout.insertWidget(0, self._header_widget)
        return self._header_widget

    def add_footer(self) -> QWidget:
        """
        Add a Stitch-styled footer section for action buttons.

        Returns:
            The footer widget with its layout
        """
        self._footer_widget = QWidget()
        self._footer_widget.setObjectName("dialog_footer")

        self._footer_layout = QHBoxLayout(self._footer_widget)
        self._footer_layout.setContentsMargins(
            Spacing._8, Spacing._4, Spacing._8, Spacing._6
        )
        self._footer_layout.setSpacing(Spacing._3)

        self._main_layout.addWidget(self._footer_widget)
        return self._footer_widget

    def add_separator(self) -> QFrame:
        """Add a horizontal separator line"""
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet(f"background: {Colors.border};")
        separator.setFixedHeight(1)
        self._content_layout.addWidget(separator)
        return separator

    def _create_button(self, text: str, style: str = "primary") -> QPushButton:
        """Create a styled button"""
        btn = QPushButton(text)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(44)

        if style == "primary":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {Colors.primary};
                    color: white;
                    border: none;
                    border-radius: {Radius.xl}px;
                    padding: {Spacing._3}px {Spacing._5}px;
                    font-size: {FontSize.sm}px;
                    font-weight: {FontWeight.semibold};
                }}
                QPushButton:hover {{
                    background: {Colors.primary_hover};
                }}
            """)
        elif style == "secondary":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {Colors.text};
                    border: 1px solid {Colors.border};
                    border-radius: {Radius.xl}px;
                    padding: {Spacing._3}px {Spacing._5}px;
                    font-size: {FontSize.sm}px;
                    font-weight: {FontWeight.medium};
                }}
                QPushButton:hover {{
                    background: {Colors.bg_hover};
                }}
            """)
        elif style == "ghost":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {Colors.text_secondary};
                    border: none;
                    padding: {Spacing._2}px {Spacing._4}px;
                    font-size: {FontSize.sm}px;
                    font-weight: {FontWeight.medium};
                }}
                QPushButton:hover {{
                    color: {Colors.text};
                }}
            """)
        elif style == "success":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {Colors.success};
                    color: white;
                    border: none;
                    border-radius: {Radius.xl}px;
                    padding: {Spacing._3}px {Spacing._5}px;
                    font-size: {FontSize.sm}px;
                    font-weight: {FontWeight.semibold};
                }}
                QPushButton:hover {{
                    background: #09c45d;
                }}
            """)
        elif style == "danger":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {Colors.error};
                    color: white;
                    border: none;
                    border-radius: {Radius.xl}px;
                    padding: {Spacing._3}px {Spacing._5}px;
                    font-size: {FontSize.sm}px;
                    font-weight: {FontWeight.semibold};
                }}
                QPushButton:hover {{
                    background: #dc2626;
                }}
            """)

        return btn

    def setup_ok_cancel_buttons(
        self,
        ok_text: str = "OK",
        cancel_text: str = "Cancel",
        ok_callback=None,
        cancel_callback=None
    ) -> tuple:
        """Setup standard OK/Cancel button layout in footer"""
        if not self._footer_widget:
            self.add_footer()

        self._footer_layout.addStretch()

        # Cancel button
        cancel_btn = self._create_button(cancel_text, "secondary")
        cancel_btn.clicked.connect(cancel_callback or self.reject)
        self._footer_layout.addWidget(cancel_btn)

        # OK button
        ok_btn = self._create_button(ok_text, "primary")
        ok_btn.clicked.connect(ok_callback or self.accept)
        ok_btn.setDefault(True)
        self._footer_layout.addWidget(ok_btn)

        return ok_btn, cancel_btn

    def setup_save_cancel_buttons(
        self,
        save_text: str = "Save",
        cancel_text: str = "Cancel",
        save_callback=None,
        cancel_callback=None
    ) -> tuple:
        """Setup Save/Cancel button layout in footer"""
        if not self._footer_widget:
            self.add_footer()

        self._footer_layout.addStretch()

        cancel_btn = self._create_button(cancel_text, "secondary")
        cancel_btn.clicked.connect(cancel_callback or self.reject)
        self._footer_layout.addWidget(cancel_btn)

        save_btn = self._create_button(save_text, "success")
        save_btn.clicked.connect(save_callback or self.accept)
        save_btn.setDefault(True)
        self._footer_layout.addWidget(save_btn)

        return save_btn, cancel_btn

    def setup_wizard_buttons(
        self,
        back_callback=None,
        next_callback=None,
        cancel_callback=None,
        show_back: bool = True
    ) -> Dict[str, QPushButton]:
        """Setup wizard-style navigation buttons"""
        if not self._footer_widget:
            self.add_footer()

        buttons = {}

        # Cancel button (left side)
        cancel_btn = self._create_button("Cancel", "ghost")
        cancel_btn.clicked.connect(cancel_callback or self.reject)
        self._footer_layout.addWidget(cancel_btn)
        buttons["cancel"] = cancel_btn

        self._footer_layout.addStretch()

        # Back button
        if show_back:
            back_btn = self._create_button("← Back", "secondary")
            back_btn.clicked.connect(back_callback)
            self._footer_layout.addWidget(back_btn)
            buttons["back"] = back_btn

        # Next button
        next_btn = self._create_button("Next Step →", "primary")
        next_btn.clicked.connect(next_callback)
        next_btn.setDefault(True)
        self._footer_layout.addWidget(next_btn)
        buttons["next"] = next_btn

        return buttons

    def setup_apply_close_buttons(self, apply_text="Apply", apply_callback=None, close_callback=None):
        self.add_custom_button(apply_text, callback=apply_callback)
        self.add_custom_button("Close", style="secondary", callback=close_callback or self.close)

    def add_custom_button(
        self,
        text: str,
        style: str = "primary",
        callback=None,
        position: str = "right"
    ) -> QPushButton:
        """Add a custom button to the footer"""
        if not self._footer_widget:
            self.add_footer()

        btn = self._create_button(text, style)
        if callback:
            btn.clicked.connect(callback)

        if position == "left":
            self._footer_layout.insertWidget(0, btn)
        else:
            self._footer_layout.addWidget(btn)

        return btn

    def center_on_parent(self):
        """Center the dialog on its parent window or screen"""
        if self.parent():
            parent_geo = self.parent().geometry()
            x = parent_geo.x() + (parent_geo.width() - self.width()) // 2
            y = parent_geo.y() + (parent_geo.height() - self.height()) // 2
            self.move(x, y)
        else:
            screen = QApplication.primaryScreen()
            if screen:
                screen_geo = screen.availableGeometry()
                x = (screen_geo.width() - self.width()) // 2
                y = (screen_geo.height() - self.height()) // 2
                self.move(x, y)

    def show_info(self, title: str, message: str):
        """Show an information message box"""
        QMessageBox.information(self, title, message)

    def show_warning(self, title: str, message: str):
        """Show a warning message box"""
        QMessageBox.warning(self, title, message)

    def show_error(self, title: str, message: str):
        """Show an error message box"""
        QMessageBox.critical(self, title, message)

    def confirm(self, title: str, message: str) -> bool:
        """Show a confirmation dialog"""
        reply = QMessageBox.question(
            self, title, message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        return reply == QMessageBox.StandardButton.Yes

    def _save_state(self):
        """Save dialog state (size, position)"""
        if not self._persist_state:
            return

        settings = QSettings("JobHunterBot", "Dialogs")
        settings.beginGroup(self._dialog_id)
        settings.setValue("size", self.size())
        settings.setValue("pos", self.pos())
        settings.endGroup()

    def _restore_state(self):
        """Restore dialog state"""
        if not self._persist_state:
            return

        settings = QSettings("JobHunterBot", "Dialogs")
        settings.beginGroup(self._dialog_id)

        size = settings.value("size")
        if size and isinstance(size, QSize):
            self.resize(size)

        pos = settings.value("pos")
        if pos and isinstance(pos, QPoint):
            screen = QApplication.primaryScreen()
            if screen:
                screen_geo = screen.availableGeometry()
                if screen_geo.contains(pos):
                    self.move(pos)
                else:
                    self.center_on_parent()
        else:
            self.center_on_parent()

        settings.endGroup()

    def keyPressEvent(self, event: QKeyEvent):
        """Handle keyboard shortcuts"""
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            # Find and click the default button
            if self._footer_widget:
                for btn in self._footer_widget.findChildren(QPushButton):
                    if btn.isDefault():
                        btn.click()
                        return
        super().keyPressEvent(event)

    def showEvent(self, event):
        """Handle show event"""
        super().showEvent(event)
        if not self._persist_state:
            self.center_on_parent()

    def reject(self):
        worker = getattr(self, '_worker', None)
        if worker and worker.isRunning():
            return
        super().reject()

    def closeEvent(self, event):
        """Handle close event"""
        worker = getattr(self, '_worker', None)
        if worker and worker.isRunning():
            event.ignore()
            return
        self._save_state()
        super().closeEvent(event)
