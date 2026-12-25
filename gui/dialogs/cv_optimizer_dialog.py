#!/usr/bin/env python3
"""
CV Optimizer Dialog for Job Hunter Bot

Provides AI-powered CV optimization including:
- 3-step workflow (Upload, Processing, Results)
- Match score gauge
- Skills gap analysis
- Improvements checklist
- Export options
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QCheckBox, QSpinBox,
    QGroupBox, QFormLayout, QFileDialog, QListWidget,
    QListWidgetItem, QTabWidget, QSplitter, QFrame,
    QProgressBar, QPlainTextEdit, QStackedWidget, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QTextDocument, QFont, QPainter, QColor, QPen
from typing import Optional, Dict, Any, List
import os
import math

from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import Theme, StyleSheets


class CVOptimizationWorker(QThread):
    """Background worker for CV optimization"""

    progress = pyqtSignal(int, str)
    completed = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, cv_content: str, job_data: Dict, format_type: str, cv_optimizer=None):
        super().__init__()
        self._cv_content = cv_content
        self._job_data = job_data
        self._format_type = format_type
        self._cv_optimizer = cv_optimizer

    def run(self):
        """Run the optimization"""
        try:
            self.progress.emit(10, "Analyzing job requirements...")

            if not self._cv_optimizer:
                raise ValueError("Configure an OpenAI API key in Settings before optimizing a CV.")
            result = self._cv_optimizer.optimize_cv(self._cv_content, self._job_data, self._format_type)
            self.progress.emit(100, "Complete!")
            self.completed.emit(result)

        except Exception as e:
            self.error.emit(str(e))


class CircularProgressGauge(QWidget):
    """Circular progress gauge for match score"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0
        self._label = "Match"
        self.setFixedSize(160, 160)

    def set_value(self, value: int, label: str = "Match"):
        self._value = value
        self._label = label
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        c = Theme.get_colors()
        size = min(self.width(), self.height())
        rect_x = (self.width() - size) // 2
        rect_y = (self.height() - size) // 2

        # Background circle
        painter.setPen(QPen(QColor(c.border_light), 8))
        painter.drawArc(rect_x + 10, rect_y + 10, size - 20, size - 20, 0, 360 * 16)

        # Progress arc
        painter.setPen(QPen(QColor(c.primary), 8))
        span_angle = int((self._value / 100) * 360 * 16)
        painter.drawArc(rect_x + 10, rect_y + 10, size - 20, size - 20, 90 * 16, -span_angle)

        # Value text
        painter.setPen(QColor(c.text_primary))
        font = QFont("Inter", 28)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect_x, rect_y, size, size - 20,
                        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                        f"{self._value}%")

        # Label
        painter.setPen(QColor(c.text_secondary))
        painter.setFont(QFont("Inter", 10))
        painter.drawText(rect_x, rect_y + 30, size, size,
                        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                        self._label.upper())


class StepIndicator(QFrame):
    """Step indicator for workflow"""

    def __init__(self, number: int, label: str, parent=None):
        super().__init__(parent)
        self._number = number
        self._label = label
        self._completed = False
        self._active = False

        c = Theme.get_colors()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Circle
        self._circle = QLabel()
        self._circle.setFixedSize(32, 32)
        self._circle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._circle, 0, Qt.AlignmentFlag.AlignCenter)

        # Label
        self._label_widget = QLabel(label)
        self._label_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label_widget)

        self._update_style()

    def set_completed(self):
        self._completed = True
        self._active = False
        self._update_style()

    def set_active(self):
        self._active = True
        self._completed = False
        self._update_style()

    def set_pending(self):
        self._active = False
        self._completed = False
        self._update_style()

    def _update_style(self):
        c = Theme.get_colors()

        if self._completed:
            self._circle.setText("✓")
            self._circle.setStyleSheet(f"""
                QLabel {{
                    background: {c.primary};
                    color: white;
                    border-radius: 16px;
                    font-size: 14px;
                    font-weight: bold;
                }}
            """)
            self._label_widget.setStyleSheet(f"color: {c.text_primary}; font-size: 12px; font-weight: 500;")
        elif self._active:
            self._circle.setText(str(self._number))
            self._circle.setStyleSheet(f"""
                QLabel {{
                    background: {c.primary};
                    color: white;
                    border-radius: 16px;
                    font-size: 14px;
                    font-weight: bold;
                    border: 4px solid rgba(14, 124, 123, 0.3);
                }}
            """)
            self._label_widget.setStyleSheet(f"color: {c.primary}; font-size: 12px; font-weight: 700;")
        else:
            self._circle.setText(str(self._number))
            self._circle.setStyleSheet(f"""
                QLabel {{
                    background: {c.border_light};
                    color: {c.text_secondary};
                    border-radius: 16px;
                    font-size: 14px;
                    font-weight: bold;
                }}
            """)
            self._label_widget.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; font-weight: 500;")


class ImprovementItem(QFrame):
    """Single improvement checklist item"""

    def __init__(self, title: str, description: str, parent=None):
        super().__init__(parent)

        c = Theme.get_colors()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Check icon
        check = QLabel("✓")
        check.setFixedSize(24, 24)
        check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        check.setStyleSheet(f"""
            QLabel {{
                background: rgba(14, 124, 123, 0.2);
                color: {c.primary};
                border-radius: 12px;
                font-size: 12px;
                font-weight: bold;
            }}
        """)
        layout.addWidget(check)

        # Text
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        text_layout.addWidget(title_label)

        desc_label = QLabel(description)
        desc_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        desc_label.setWordWrap(True)
        text_layout.addWidget(desc_label)

        layout.addLayout(text_layout, 1)


from gui.widgets.flow_layout import FlowLayout


class SkillTag(QFrame):
    """Skill tag widget"""

    def __init__(self, skill: str, matched: bool = True, critical: bool = False, parent=None):
        super().__init__(parent)

        c = Theme.get_colors()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(4)

        if matched:
            icon = QLabel("✓")
            bg = "rgba(14, 124, 123, 0.1)"
            text_color = "#0e7c7b"
            border_color = "rgba(14, 124, 123, 0.2)"
        elif critical:
            icon = QLabel("!")
            bg = "rgba(239, 68, 68, 0.1)"
            text_color = "#ef4444"
            border_color = "rgba(239, 68, 68, 0.2)"
        else:
            icon = None
            bg = c.bg_tertiary
            text_color = c.text_secondary
            border_color = c.border_light

        if icon:
            icon.setStyleSheet(f"color: {text_color}; font-size: 12px; font-weight: bold;")
            layout.addWidget(icon)

        label = QLabel(skill)
        label.setStyleSheet(f"color: {text_color}; font-size: 12px; font-weight: 600;")
        layout.addWidget(label)

        self.setStyleSheet(f"""
            SkillTag {{
                background: {bg};
                border: 1px solid {border_color};
                border-radius: 16px;
            }}
        """)


class CVOptimizerDialog(BaseDialog):
    """CV Optimizer dialog with step workflow"""

    cv_exported = pyqtSignal(str)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        cv_optimizer=None,
        jobs: List[Dict] = None,
        user_profile: Dict = None
    ):
        super().__init__(
            parent=parent,
            title="CV Optimizer",
            width=900,
            height=700
        )

        self._cv_optimizer = cv_optimizer
        self._jobs = jobs or []
        self._user_profile = user_profile or {}
        self._worker = None
        self._result = None
        self._current_step = 1

        self._create_ui()

    def _create_ui(self):
        """Create the main UI"""
        c = Theme.get_colors()

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header = self._create_header()
        main_layout.addWidget(header)

        # Content stack
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("QStackedWidget { background: #f8f8f8; }")

        # Step 1: Upload
        self._stack.addWidget(self._create_upload_step())

        # Step 2: Processing
        self._stack.addWidget(self._create_processing_step())

        # Step 3: Results
        self._stack.addWidget(self._create_results_step())

        main_layout.addWidget(self._stack, 1)

        # Footer
        footer = self._create_footer()
        main_layout.addWidget(footer)

        # Set the layout
        content = QWidget()
        content.setLayout(main_layout)
        self.get_content_layout().addWidget(content)

    def _create_header(self) -> QWidget:
        """Create header with stepper"""
        c = Theme.get_colors()

        header = QFrame()
        header.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border-bottom: 1px solid {c.border_light};
            }}
        """)

        layout = QVBoxLayout(header)
        layout.setContentsMargins(32, 24, 32, 16)
        layout.setSpacing(16)

        # Title row
        title_row = QHBoxLayout()

        title_section = QVBoxLayout()
        title = QLabel("CV Optimization")
        title.setStyleSheet(f"color: {c.text_primary}; font-size: 20px; font-weight: 700;")
        title_section.addWidget(title)

        self._subtitle = QLabel("Enhance your profile for target roles")
        self._subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        title_section.addWidget(self._subtitle)

        title_row.addLayout(title_section)
        title_row.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {c.text_secondary};
                border: none;
                font-size: 16px;
            }}
            QPushButton:hover {{
                color: {c.text_primary};
            }}
        """)
        close_btn.clicked.connect(self.reject)
        title_row.addWidget(close_btn)

        layout.addLayout(title_row)

        # Stepper
        stepper = QWidget()
        stepper_layout = QHBoxLayout(stepper)
        stepper_layout.setContentsMargins(0, 0, 0, 0)
        stepper_layout.setSpacing(0)

        stepper_layout.addStretch()

        self._step1 = StepIndicator(1, "Upload")
        self._step1.set_active()
        stepper_layout.addWidget(self._step1)

        # Line
        line1 = QFrame()
        line1.setFixedSize(80, 2)
        line1.setStyleSheet(f"background: {c.border_light};")
        stepper_layout.addWidget(line1)

        self._step2 = StepIndicator(2, "Processing")
        stepper_layout.addWidget(self._step2)

        line2 = QFrame()
        line2.setFixedSize(80, 2)
        line2.setStyleSheet(f"background: {c.border_light};")
        stepper_layout.addWidget(line2)

        self._step3 = StepIndicator(3, "Results")
        stepper_layout.addWidget(self._step3)

        stepper_layout.addStretch()

        layout.addWidget(stepper)

        return header

    def _create_upload_step(self) -> QWidget:
        """Create upload step content"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(24)

        # Job Selection Card
        job_card = QFrame()
        job_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        job_layout = QVBoxLayout(job_card)
        job_layout.setContentsMargins(24, 24, 24, 24)
        job_layout.setSpacing(16)

        job_title = QLabel("Target Job")
        job_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        job_layout.addWidget(job_title)

        self._job_list = QListWidget()
        self._job_list.setStyleSheet(f"""
            QListWidget {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 4px;
            }}
            QListWidget::item {{
                color: {c.text_primary};
                padding: 12px;
                border-radius: 6px;
            }}
            QListWidget::item:selected {{
                background: {c.primary};
            }}
            QListWidget::item:hover {{
                background: rgba(14, 124, 123, 0.2);
            }}
        """)
        self._job_list.setMaximumHeight(150)

        for job in self._jobs:
            item = QListWidgetItem(f"{job.get('title', 'Unknown')} - {job.get('company', 'Unknown')}")
            item.setData(Qt.ItemDataRole.UserRole, job)
            self._job_list.addItem(item)

        job_layout.addWidget(self._job_list)

        or_label = QLabel("Or enter job title:")
        or_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        job_layout.addWidget(or_label)

        self._custom_job_title = QLineEdit()
        self._custom_job_title.setPlaceholderText("e.g., Senior Product Designer")
        self._custom_job_title.setStyleSheet(f"""
            QLineEdit {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 12px;
                color: {c.text_primary};
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border-color: {c.primary};
            }}
        """)
        job_layout.addWidget(self._custom_job_title)

        layout.addWidget(job_card)

        # CV Upload Card
        cv_card = QFrame()
        cv_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        cv_layout = QVBoxLayout(cv_card)
        cv_layout.setContentsMargins(24, 24, 24, 24)
        cv_layout.setSpacing(16)

        cv_title = QLabel("Your CV")
        cv_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        cv_layout.addWidget(cv_title)

        # Upload area
        upload_area = QFrame()
        upload_area.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_tertiary};
                border: 2px dashed {c.border_light};
                border-radius: 12px;
            }}
        """)
        upload_layout = QVBoxLayout(upload_area)
        upload_layout.setContentsMargins(24, 32, 24, 32)
        upload_layout.setSpacing(12)
        upload_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        upload_icon = QLabel("📄")
        upload_icon.setStyleSheet("font-size: 32px;")
        upload_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(upload_icon)

        upload_text = QLabel("Drop your CV here or click to browse")
        upload_text.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        upload_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(upload_text)

        browse_btn = QPushButton("Browse Files")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {c.primary};
                border: 1px solid {c.primary};
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(14, 124, 123, 0.1);
            }}
        """)
        browse_btn.clicked.connect(self._browse_cv)
        upload_layout.addWidget(browse_btn, 0, Qt.AlignmentFlag.AlignCenter)

        cv_layout.addWidget(upload_area)

        self._cv_content = QTextEdit()
        self._cv_content.setPlaceholderText("Or paste your CV content here...")
        self._cv_content.setStyleSheet(f"""
            QTextEdit {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 12px;
                color: {c.text_primary};
                font-size: 13px;
            }}
            QTextEdit:focus {{
                border-color: {c.primary};
            }}
        """)
        self._cv_content.setMinimumHeight(150)
        if self._user_profile.get('cv_content'):
            self._cv_content.setText(self._user_profile['cv_content'])
        cv_layout.addWidget(self._cv_content)
        self._library_note = QLabel("")
        self._library_note.setWordWrap(True)
        self._library_note.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        cv_layout.addWidget(self._library_note)
        self._library_text = None
        self._init_library_cv()

        layout.addWidget(cv_card)
        layout.addStretch()

        scroll.setWidget(content)
        return scroll

    def _create_processing_step(self) -> QWidget:
        """Create processing step content"""
        c = Theme.get_colors()

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 64, 32, 64)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Processing animation
        spinner_container = QFrame()
        spinner_container.setFixedSize(200, 200)
        spinner_container.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border-radius: 100px;
            }}
        """)
        spinner_layout = QVBoxLayout(spinner_container)
        spinner_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        spinner_icon = QLabel("⚡")
        spinner_icon.setStyleSheet("font-size: 48px;")
        spinner_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spinner_layout.addWidget(spinner_icon)

        layout.addWidget(spinner_container, 0, Qt.AlignmentFlag.AlignCenter)

        self._processing_label = QLabel("Analyzing your CV...")
        self._processing_label.setStyleSheet(f"color: {c.text_primary}; font-size: 18px; font-weight: 600; margin-top: 24px;")
        self._processing_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._processing_label)

        self._progress_bar = QProgressBar()
        self._progress_bar.setFixedWidth(400)
        self._progress_bar.setFixedHeight(6)
        self._progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background: {c.border_light};
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background: {c.primary};
                border-radius: 3px;
            }}
        """)
        layout.addWidget(self._progress_bar, 0, Qt.AlignmentFlag.AlignCenter)

        return content

    def _create_results_step(self) -> QWidget:
        """Create results step content"""
        c = Theme.get_colors()

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # Tabs
        tabs_frame = QFrame()
        tabs_frame.setStyleSheet(f".QFrame {{ background: {c.bg_secondary}; border-bottom: 1px solid {c.border_light}; }}")
        tabs_layout = QHBoxLayout(tabs_frame)
        tabs_layout.setContentsMargins(32, 0, 32, 0)
        tabs_layout.setSpacing(32)

        self._tab_buttons = []
        tabs = ["Optimized CV", "Cover Letter", "Analysis"]

        for i, tab in enumerate(tabs):
            btn = QPushButton(tab)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("tab_index", i)
            btn.clicked.connect(lambda checked, idx=i: self._switch_result_tab(idx))
            self._tab_buttons.append(btn)
            tabs_layout.addWidget(btn)

        tabs_layout.addStretch()
        container_layout.addWidget(tabs_frame)

        # Tab content
        self._result_stack = QStackedWidget()

        # CV Tab
        cv_scroll = QScrollArea()
        cv_scroll.setWidgetResizable(True)
        cv_scroll.setFrameShape(QFrame.Shape.NoFrame)
        cv_content = QWidget()
        cv_layout = QVBoxLayout(cv_content)
        cv_layout.setContentsMargins(32, 24, 32, 24)

        self._cv_preview = QPlainTextEdit()
        self._cv_preview.setReadOnly(True)
        self._cv_preview.setStyleSheet(f"""
            QPlainTextEdit {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 16px;
                font-family: 'Courier New', monospace;
                font-size: 12px;
                color: {c.text_primary};
            }}
        """)
        self._cv_preview.setMinimumHeight(400)
        cv_layout.addWidget(self._cv_preview)

        cv_scroll.setWidget(cv_content)
        self._result_stack.addWidget(cv_scroll)

        # Cover Letter Tab
        cover_scroll = QScrollArea()
        cover_scroll.setWidgetResizable(True)
        cover_scroll.setFrameShape(QFrame.Shape.NoFrame)
        cover_content = QWidget()
        cover_layout = QVBoxLayout(cover_content)
        cover_layout.setContentsMargins(32, 24, 32, 24)

        self._cover_preview = QPlainTextEdit()
        self._cover_preview.setReadOnly(True)
        self._cover_preview.setStyleSheet(f"""
            QPlainTextEdit {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 16px;
                font-family: 'Courier New', monospace;
                font-size: 12px;
                color: {c.text_primary};
            }}
        """)
        self._cover_preview.setMinimumHeight(400)
        cover_layout.addWidget(self._cover_preview)

        cover_scroll.setWidget(cover_content)
        self._result_stack.addWidget(cover_scroll)

        # Analysis Tab
        analysis_scroll = QScrollArea()
        analysis_scroll.setWidgetResizable(True)
        analysis_scroll.setFrameShape(QFrame.Shape.NoFrame)
        analysis_content = QWidget()
        analysis_layout = QVBoxLayout(analysis_content)
        analysis_layout.setContentsMargins(32, 24, 32, 24)
        analysis_layout.setSpacing(24)

        # Score and improvements row
        top_row = QHBoxLayout()
        top_row.setSpacing(24)

        # Score gauge card
        score_card = QFrame()
        score_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        score_layout = QVBoxLayout(score_card)
        score_layout.setContentsMargins(24, 24, 24, 24)
        score_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._score_gauge = CircularProgressGauge()
        score_layout.addWidget(self._score_gauge, 0, Qt.AlignmentFlag.AlignCenter)

        self._score_title = QLabel("Strong Match")
        self._score_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        self._score_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_layout.addWidget(self._score_title)

        self._score_change = QLabel("No optimization measured yet")
        self._score_change.setStyleSheet("""
            QLabel {
                background: rgba(14, 124, 123, 0.1);
                color: #0e7c7b;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
                font-weight: 500;
            }
        """)
        self._score_change.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_layout.addWidget(self._score_change, 0, Qt.AlignmentFlag.AlignCenter)

        top_row.addWidget(score_card)

        # Improvements card
        improvements_card = QFrame()
        improvements_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        improvements_layout = QVBoxLayout(improvements_card)
        improvements_layout.setContentsMargins(24, 24, 24, 24)
        improvements_layout.setSpacing(8)

        improvements_header = QHBoxLayout()
        improvements_icon = QLabel("✨")
        improvements_icon.setStyleSheet("font-size: 18px;")
        improvements_header.addWidget(improvements_icon)
        improvements_title = QLabel("Improvements Applied")
        improvements_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        improvements_header.addWidget(improvements_title)
        improvements_header.addStretch()
        improvements_layout.addLayout(improvements_header)

        self._improvements_container = QWidget()
        self._improvements_list = QVBoxLayout(self._improvements_container)
        self._improvements_list.setContentsMargins(0, 0, 0, 0)
        self._improvements_list.setSpacing(4)
        improvements_layout.addWidget(self._improvements_container)

        top_row.addWidget(improvements_card, 1)
        analysis_layout.addLayout(top_row)

        # Skills analysis card
        skills_card = QFrame()
        skills_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        skills_layout = QVBoxLayout(skills_card)
        skills_layout.setContentsMargins(24, 24, 24, 24)
        skills_layout.setSpacing(16)

        skills_header = QHBoxLayout()
        skills_icon = QLabel("📊")
        skills_icon.setStyleSheet("font-size: 18px;")
        skills_header.addWidget(skills_icon)
        skills_title = QLabel("Skills Gap Analysis")
        skills_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        skills_header.addWidget(skills_title)
        skills_header.addStretch()
        skills_desc = QLabel("Based on Job Description analysis")
        skills_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        skills_header.addWidget(skills_desc)
        skills_layout.addLayout(skills_header)

        skills_grid = QHBoxLayout()
        skills_grid.setSpacing(32)

        # Matched skills
        matched_section = QVBoxLayout()
        matched_label = QLabel("MATCHED SKILLS")
        matched_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 11px; font-weight: 600;")
        matched_section.addWidget(matched_label)

        self._matched_flow = QWidget()
        self._matched_layout = FlowLayout(self._matched_flow)
        matched_section.addWidget(self._matched_flow)
        skills_grid.addLayout(matched_section, 1)

        # Missing skills
        missing_section = QVBoxLayout()
        missing_header = QHBoxLayout()
        missing_label = QLabel("MISSING / CRITICAL")
        missing_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 11px; font-weight: 600;")
        missing_header.addWidget(missing_label)
        missing_header.addStretch()
        consider_label = QLabel("Consider adding")
        consider_label.setStyleSheet(f"background: {c.border_light}; color: {c.text_secondary}; font-size: 10px; padding: 2px 6px; border-radius: 4px;")
        missing_header.addWidget(consider_label)
        missing_section.addLayout(missing_header)

        self._missing_flow = QWidget()
        self._missing_layout = FlowLayout(self._missing_flow)
        missing_section.addWidget(self._missing_flow)
        skills_grid.addLayout(missing_section, 1)

        skills_layout.addLayout(skills_grid)
        analysis_layout.addWidget(skills_card)
        analysis_layout.addStretch()

        analysis_scroll.setWidget(analysis_content)
        self._result_stack.addWidget(analysis_scroll)

        container_layout.addWidget(self._result_stack, 1)

        self._switch_result_tab(2)  # Default to Analysis

        return container

    def _switch_result_tab(self, index: int):
        """Switch result tab"""
        c = Theme.get_colors()
        self._result_stack.setCurrentIndex(index)

        for i, btn in enumerate(self._tab_buttons):
            if i == index:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        color: {c.text_primary};
                        border: none;
                        border-bottom: 3px solid {c.primary};
                        padding: 16px 0;
                        font-size: 13px;
                        font-weight: 700;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        color: {c.text_secondary};
                        border: none;
                        border-bottom: 3px solid transparent;
                        padding: 16px 0;
                        font-size: 13px;
                        font-weight: 700;
                    }}
                    QPushButton:hover {{
                        color: {c.text_primary};
                    }}
                """)

    def _create_footer(self) -> QWidget:
        """Create footer with actions"""
        c = Theme.get_colors()

        footer = QFrame()
        footer.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border-top: 1px solid {c.border_light};
            }}
        """)

        layout = QHBoxLayout(footer)
        layout.setContentsMargins(24, 16, 24, 16)

        self._footer_info = QLabel("")
        self._footer_info.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        layout.addWidget(self._footer_info)

        layout.addStretch()

        self._secondary_btn = QPushButton("Copy Text")
        self._secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._secondary_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {c.text_primary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 12px 20px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: {c.border_light};
            }}
        """)
        self._secondary_btn.setVisible(False)
        layout.addWidget(self._secondary_btn)

        self._primary_btn = QPushButton("Start Optimization")
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 24px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: #5558e0;
            }}
        """)
        self._primary_btn.clicked.connect(self._on_primary_action)
        layout.addWidget(self._primary_btn)

        return footer

    def _on_primary_action(self):
        """Handle primary button action based on current step"""
        if self._current_step == 1:
            self._start_optimization()
        elif self._current_step == 3:
            self._export_cv()

    def _init_library_cv(self):
        """Fill the CV box from the CV library (best match for the selected job) unless the user typed their own text."""
        from core.utils.cv_library import CVLibrary
        self._lib = CVLibrary()
        if not len(self._lib):
            return
        self._job_list.currentItemChanged.connect(lambda *_: self._apply_library_cv())
        if self._jobs and not self._job_list.currentItem() and self._job_list.count():
            self._job_list.setCurrentRow(0)   # triggers the fill
        else:
            self._apply_library_cv()

    def _apply_library_cv(self):
        item = self._job_list.currentItem()
        job = item.data(Qt.ItemDataRole.UserRole) if item else (self._jobs[0] if len(self._jobs) == 1 else None)
        current = self._cv_content.toPlainText().strip()
        if not job or (current and current != self._library_text):
            return   # the user pasted/edited their own text: never overwrite it
        best = self._lib.best_for(job, top=1)
        if best:
            self._library_text = best[0].cv.text.strip()
            self._cv_content.setPlainText(self._library_text)
            self._library_note.setText(f"Filled from your CV library: {best[0].cv.label} (best match for this job). "
                                       "The AI result is a text draft \u2013 keep using your designed CV file as the final.")

    def _browse_cv(self):
        """Browse for CV file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select CV File", "",
            "Documents (*.pdf *.docx *.txt);;All Files (*)"
        )
        if file_path:
            try:
                from core.utils.documents import read_document
                self._cv_content.setPlainText(read_document(file_path))
            except Exception as e:
                self.show_error("Import Error", str(e))

    def _start_optimization(self):
        """Start CV optimization"""
        cv_content = self._cv_content.toPlainText().strip()
        if not cv_content:
            self.show_error("Error", "Please enter or upload your CV content.")
            return

        # Get job data
        job_title = self._custom_job_title.text().strip()
        if self._job_list.currentItem():
            job_data = self._job_list.currentItem().data(Qt.ItemDataRole.UserRole)
        else:
            job_data = {'title': job_title or 'Software Developer', 'company': 'Company'}

        from PyQt6.QtWidgets import QInputDialog
        language, ok = QInputDialog.getItem(self, "CV language", "Output language", ['Keep original language', 'English', 'Turkish', 'German', 'French', 'Arabic', 'Urdu'], 0, False)
        if not ok:
            return
        job_data = dict(job_data)
        job_data['output_language'] = language
        # Move to processing step
        self._current_step = 2
        self._step1.set_completed()
        self._step2.set_active()
        self._stack.setCurrentIndex(1)
        self._primary_btn.setEnabled(False)

        # Start worker
        self._worker = CVOptimizationWorker(cv_content, job_data, 'us', self._cv_optimizer)
        self._worker.progress.connect(self._on_progress)
        self._worker.completed.connect(self._on_completed)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress(self, value: int, message: str):
        """Handle progress update"""
        self._progress_bar.setValue(value)
        self._processing_label.setText(message)

    def _on_completed(self, result: Dict):
        """Handle optimization completed"""
        self._result = result

        # Move to results step
        self._current_step = 3
        self._step2.set_completed()
        self._step3.set_active()
        self._stack.setCurrentIndex(2)

        # Update previews
        self._cv_preview.setPlainText(result.get('optimized_cv', ''))
        self._cover_preview.setPlainText(result.get('cover_letter', ''))

        # Update score
        score = result.get('match_score', 0)
        self._score_gauge.set_value(score)
        if score >= 80:
            self._score_title.setText("Strong Match")
        elif score >= 60:
            self._score_title.setText("Good Match")
        else:
            self._score_title.setText("Needs Work")

        if 'match_score' not in result:
            self._score_title.setText("Review your tailored CV")
            self._score_change.setText("No validated ATS score available")
        else:
            self._score_change.setText("Estimated match; review before sending")

        # Update improvements
        while self._improvements_list.count():
            item = self._improvements_list.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for imp in result.get('improvements', []):
            item = ImprovementItem(imp['title'], imp['desc'])
            self._improvements_list.addWidget(item)

        # Update skills
        self._matched_layout.clear()

        for skill in result.get('matched_skills', []):
            tag = SkillTag(skill, matched=True)
            self._matched_layout.addWidget(tag)

        self._missing_layout.clear()

        for skill in result.get('missing_skills', []):
            tag = SkillTag(skill, matched=False, critical=True)
            self._missing_layout.addWidget(tag)

        for skill in result.get('suggested_skills', []):
            tag = SkillTag(skill, matched=False, critical=False)
            self._missing_layout.addWidget(tag)

        # Update footer
        self._footer_info.setText("Last optimized: Just now")
        self._secondary_btn.setVisible(True)
        self._primary_btn.setText("⬇  Download PDF Bundle")
        self._primary_btn.setEnabled(True)

    def _on_error(self, error: str):
        """Handle optimization error"""
        self._current_step = 1
        self._step1.set_active()
        self._step2.set_pending()
        self._stack.setCurrentIndex(0)
        self._primary_btn.setEnabled(True)
        self.show_error("Error", f"Optimization failed: {error}")

    def _export_cv(self):
        """Export the optimized CV"""
        if not self._result:
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, "Export CV", "optimized_cv",
            "PDF (*.pdf);;Word Document (*.docx);;Text File (*.txt)"
        )

        if file_path:
            try:
                from pathlib import Path
                from core.utils.documents import write_document
                if not Path(file_path).suffix:
                    file_path += '.pdf' if 'PDF' in selected_filter else '.docx' if 'Word' in selected_filter else '.txt'
                content = self._result.get('optimized_cv', '')
                if self._result.get('cover_letter'):
                    content += "\n\nCOVER LETTER\n\n" + self._result['cover_letter']
                write_document(file_path, content)

                self.cv_exported.emit(file_path)
                self.show_info("Export Complete", f"CV exported to:\n{file_path}")
            except Exception as e:
                self.show_error("Export Error", f"Failed to export: {e}")
