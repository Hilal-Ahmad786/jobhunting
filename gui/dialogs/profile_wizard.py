#!/usr/bin/env python3
"""
User Profile Wizard for Job Hunter Bot

Multi-step wizard with Stitch design including:
- Progress bar stepper
- Styled inputs with icons
- Personal info, Experience, Skills, Preferences, CV Upload, Summary
"""

from PyQt6.QtWidgets import (
    QSizePolicy,
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QCheckBox, QSpinBox,
    QFormLayout, QFileDialog, QStackedWidget, QFrame,
    QGridLayout, QScrollArea
)
from PyQt6.QtCore import Qt, QSize, QTimer, pyqtSignal
from typing import Optional, Dict, Any, List
import os

from gui.dialogs.base_dialog import BaseDialog
from gui.styles import icons
from gui.widgets.flow_layout import FlowLayout
from gui.styles.theme import Theme, StyleSheets


class IconInput(QFrame):
    """Styled input with icon"""

    def __init__(self, icon: str, placeholder: str = "", input_type: str = "text", parent=None):
        super().__init__(parent)

        c = Theme.get_colors()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 4, 0)
        layout.setSpacing(12)

        # Icon
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 16px;")
        layout.addWidget(icon_label)

        # Input
        self._input = QLineEdit()
        self._input.setPlaceholderText(placeholder)
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent;
                border: none;
                color: {c.text_primary};
                font-size: 14px;
                padding: 14px 0;
            }}
        """)
        layout.addWidget(self._input, 1)

        self.setStyleSheet(f"""
            IconInput {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
            IconInput:focus-within {{
                border-color: {c.primary};
            }}
        """)

    def text(self) -> str:
        return self._input.text()

    def setText(self, text: str):
        self._input.setText(text)


class StepProgress(QFrame):
    """Step progress indicator with bars"""

    def __init__(self, total_steps: int, current_step: int, step_names: List[str], parent=None):
        super().__init__(parent)
        self._total = total_steps
        self._current = current_step
        self._step_names = step_names

        c = Theme.get_colors()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Step label row
        label_row = QHBoxLayout()
        self._step_label = QLabel(step_names[current_step] if current_step < len(step_names) else "")
        self._step_label.setStyleSheet(f"color: {c.primary}; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 1px;")
        label_row.addWidget(self._step_label)
        label_row.addStretch()
        self._step_count = QLabel(f"Step {current_step + 1} of {total_steps}")
        self._step_count.setStyleSheet(f"color: {c.text_secondary}; font-size: 11px; font-weight: 500;")
        label_row.addWidget(self._step_count)
        layout.addLayout(label_row)

        # Progress bars
        self._bars_layout = QHBoxLayout()
        self._bars_layout.setSpacing(6)
        self._bars = []

        for i in range(total_steps):
            bar = QFrame()
            bar.setFixedHeight(6)
            self._bars.append(bar)
            self._bars_layout.addWidget(bar)

        layout.addLayout(self._bars_layout)
        self._update_bars()

    def set_step(self, step: int):
        self._current = step
        self._step_label.setText(self._step_names[step] if step < len(self._step_names) else "")
        self._step_count.setText(f"Step {step + 1} of {self._total}")
        self._update_bars()

    def _update_bars(self):
        c = Theme.get_colors()
        for i, bar in enumerate(self._bars):
            if i <= self._current:
                bar.setStyleSheet(f"background: {c.primary}; border-radius: 3px;")
            else:
                bar.setStyleSheet(f"background: {c.border_light}; border-radius: 3px;")


class SkillTagInput(QFrame):
    """Tag input: type + Enter / "+", several at once with commas, or click a suggestion chip."""

    def __init__(self, placeholder: str = "", suggestions: Optional[List[str]] = None, parent=None):
        super().__init__(parent)

        c = Theme.get_colors()
        self._tags: List[str] = []
        self._suggestions = list(suggestions or [])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Tags container (wraps onto new lines instead of overflowing)
        self._tags_container = QWidget()
        self._tags_layout = FlowLayout(self._tags_container, 0, 8, 8)
        layout.addWidget(self._tags_container)

        # Input row
        input_row = QHBoxLayout()
        self._input = QLineEdit()
        self._input.setPlaceholderText(placeholder)
        self._input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent;
                border: none;
                color: {c.text_primary};
                font-size: 13px;
                padding: 8px 0;
            }}
        """)
        self._input.returnPressed.connect(self._add_tag)
        input_row.addWidget(self._input, 1)

        self._add_btn = QPushButton()
        self._add_btn.setIcon(icons.icon("Plus", "#ffffff", 16, 2.0))
        self._add_btn.setIconSize(QSize(16, 16))
        self._add_btn.setToolTip("Add (or press Enter). Separate several with commas.")
        self._add_btn.setFixedSize(30, 30)
        self._add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._add_btn.setStyleSheet(f"""
            QPushButton {{ background: {c.primary}; border: none; border-radius: 15px; }}
            QPushButton:hover {{ background: {c.primary_hover}; }}
        """)
        self._add_btn.clicked.connect(self._add_tag)
        input_row.addWidget(self._add_btn)
        layout.addLayout(input_row)

        # One-line feedback (empty box, duplicates...)
        self._hint = QLabel("")
        self._hint.setStyleSheet(f"color: {c.accent}; font-size: 12px; background: transparent;")
        self._hint.setVisible(False)
        layout.addWidget(self._hint)

        # Suggestions (click to add)
        self._suggest_box = QWidget()
        self._suggest_layout = FlowLayout(self._suggest_box, 0, 6, 6)
        self._suggest_caption = QLabel("Suggestions:")
        self._suggest_caption.setStyleSheet(f"color: {c.text_muted}; font-size: 11px; background: transparent;")
        layout.addWidget(self._suggest_caption)
        layout.addWidget(self._suggest_box)

        self.setStyleSheet(f"""
            SkillTagInput {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        self._hint_timer = QTimer(self)
        self._hint_timer.setSingleShot(True)
        self._hint_timer.timeout.connect(lambda: self._hint.setVisible(False))
        self._refresh_suggestions()

    # -------------------------------------------------------------- feedback
    def _flash(self, message: str):
        c = Theme.get_colors()
        self._hint.setText(message)
        self._hint.setVisible(True)
        self.setStyleSheet(f"""
            SkillTagInput {{ background: {c.bg_secondary}; border: 1px solid {c.accent}; border-radius: 12px; }}
        """)
        QTimer.singleShot(900, lambda: self.setStyleSheet(f"""
            SkillTagInput {{ background: {c.bg_secondary}; border: 1px solid {c.border_light}; border-radius: 12px; }}
        """))
        self._hint_timer.start(2800)

    # -------------------------------------------------------------- actions
    def _add_tag(self):
        raw = self._input.text().strip()
        if not raw:
            self._input.setFocus()
            self._flash("Type something first, then press + or Enter.")
            return
        added, duplicates = 0, []
        for part in [p.strip() for p in raw.replace(";", ",").split(",")]:
            if not part:
                continue
            if part.lower() in (t.lower() for t in self._tags):
                duplicates.append(part)
            else:
                self._tags.append(part)
                added += 1
        if added:
            self._refresh_tags()
            self._input.clear()
            self._hint.setVisible(False)
        if duplicates and not added:
            self._flash(f"\u201c{duplicates[0]}\u201d is already added.")
        self._input.setFocus()

    def _add_suggestion(self, text: str):
        if text.lower() not in (t.lower() for t in self._tags):
            self._tags.append(text)
            self._refresh_tags()

    def _remove_tag(self, tag: str):
        if tag in self._tags:
            self._tags.remove(tag)
            self._refresh_tags()

    # -------------------------------------------------------------- rendering
    def _refresh_suggestions(self):
        c = Theme.get_colors()
        self._suggest_layout.clear()
        remaining = [t for t in self._suggestions if t.lower() not in (x.lower() for x in self._tags)]
        for text in remaining[:12]:
            chip = QPushButton(f"+ {text}")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            chip.setStyleSheet(f"""
                QPushButton {{ background: transparent; color: {c.text_secondary}; border: 1px dashed {c.border_medium};
                               border-radius: 13px; padding: 3px 11px; font-size: 12px; }}
                QPushButton:hover {{ color: {c.primary}; border-color: {c.primary}; background: {Theme.tint(c.primary, 0.06)}; }}
            """)
            chip.clicked.connect(lambda _=False, t=text: self._add_suggestion(t))
            self._suggest_layout.addWidget(chip)
        visible = bool(remaining)
        self._suggest_caption.setVisible(visible)
        self._suggest_box.setVisible(visible)

    def _refresh_tags(self):
        c = Theme.get_colors()
        self._tags_layout.clear()
        for tag in self._tags:
            tag_widget = QFrame()
            tag_widget.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            tag_widget.setStyleSheet(f"""
                .QFrame {{
                    background: {Theme.tint(c.primary, 0.1)};
                    border-radius: 15px;
                }}
            """)
            tag_layout = QHBoxLayout(tag_widget)
            tag_layout.setContentsMargins(12, 5, 6, 5)
            tag_layout.setSpacing(4)
            tag_label = QLabel(tag)
            tag_label.setStyleSheet(f"color: {c.primary}; font-size: 12px; font-weight: 500; background: transparent;")
            tag_layout.addWidget(tag_label)
            remove_btn = QPushButton()
            remove_btn.setIcon(icons.icon("XMark", c.primary, 12, 2.0))
            remove_btn.setIconSize(QSize(12, 12))
            remove_btn.setFixedSize(20, 20)
            remove_btn.setToolTip("Remove")
            remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            remove_btn.setStyleSheet(f"""
                QPushButton {{ background: transparent; border: none; border-radius: 10px; }}
                QPushButton:hover {{ background: {Theme.tint(c.error, 0.15)}; }}
            """)
            remove_btn.clicked.connect(lambda checked=False, t=tag: self._remove_tag(t))
            tag_layout.addWidget(remove_btn)
            self._tags_layout.addWidget(tag_widget)
        self._tags_container.setVisible(bool(self._tags))
        self._refresh_suggestions()

    def get_tags(self) -> List[str]:
        return self._tags.copy()

    def set_tags(self, tags: List[str]):
        self._tags = list(tags)
        self._refresh_tags()


class ProfileWizard(BaseDialog):
    """Multi-page wizard for user profile setup with Stitch design"""

    profile_completed = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None, existing_profile: Dict[str, Any] = None):
        super().__init__(
            parent=parent,
            title="Profile Setup",
            width=700,
            height=650
        )

        self._profile = existing_profile or {}
        self._current_page = 0
        self._total_pages = 6

        self._step_names = ["Personal", "Experience", "Skills", "Preferences", "CV Upload", "Review"]

        self._create_ui()

    def _create_ui(self):
        """Create the wizard UI"""
        c = Theme.get_colors()

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header = self._create_header()
        main_layout.addWidget(header)

        # Content stack
        self._stack = QStackedWidget()

        self._create_personal_page()
        self._create_experience_page()
        self._create_skills_page()
        self._create_preferences_page()
        self._create_cv_page()
        self._create_summary_page()

        main_layout.addWidget(self._stack, 1)

        # Footer
        footer = self._create_footer()
        main_layout.addWidget(footer)

        content = QWidget()
        content.setLayout(main_layout)
        self.get_content_layout().addWidget(content)

    def _create_header(self) -> QWidget:
        """Create header with stepper"""
        c = Theme.get_colors()

        header = QFrame()
        header.setStyleSheet(f".QFrame {{ background: {c.bg_secondary}; }}")

        layout = QVBoxLayout(header)
        layout.setContentsMargins(32, 24, 32, 20)
        layout.setSpacing(16)

        # Title row
        title_row = QHBoxLayout()

        title_section = QVBoxLayout()
        self._title = QLabel("Let's get started")
        self._title.setStyleSheet(f"color: {c.text_primary}; font-size: 22px; font-weight: 700;")
        title_section.addWidget(self._title)

        self._subtitle = QLabel("Please fill in your details to create your job profile.")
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
        self._progress = StepProgress(self._total_pages, 0, self._step_names)
        layout.addWidget(self._progress)

        return header

    def _create_personal_page(self):
        """Page 1: Personal Information"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {c.bg_primary}; border: none; }} QScrollArea > QWidget {{ background: {c.bg_primary}; }} QScrollArea > QWidget > QWidget {{ background: {c.bg_primary}; }}")

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        # Form grid
        grid = QGridLayout()
        grid.setSpacing(16)

        # Full Name
        name_section = QVBoxLayout()
        name_label = QLabel("Full Name")
        name_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        name_section.addWidget(name_label)
        self._name_input = IconInput("👤", "Jane Doe")
        self._name_input.setText(self._profile.get('name', ''))
        name_section.addWidget(self._name_input)
        grid.addLayout(name_section, 0, 0)

        # Email
        email_section = QVBoxLayout()
        email_label = QLabel("Email Address")
        email_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        email_section.addWidget(email_label)
        self._email_input = IconInput("📧", "jane.doe@example.com")
        self._email_input.setText(self._profile.get('email', ''))
        email_section.addWidget(self._email_input)
        grid.addLayout(email_section, 0, 1)

        # Phone
        phone_section = QVBoxLayout()
        phone_label = QLabel("Phone Number")
        phone_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        phone_section.addWidget(phone_label)
        self._phone_input = IconInput("📱", "+1 (555) 000-0000")
        self._phone_input.setText(self._profile.get('phone', ''))
        phone_section.addWidget(self._phone_input)
        grid.addLayout(phone_section, 1, 0)

        # LinkedIn
        linkedin_section = QVBoxLayout()
        linkedin_label = QLabel("LinkedIn URL")
        linkedin_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        linkedin_section.addWidget(linkedin_label)
        self._linkedin_input = IconInput("🔗", "linkedin.com/in/janedoe")
        self._linkedin_input.setText(self._profile.get('linkedin_url', ''))
        linkedin_section.addWidget(self._linkedin_input)
        grid.addLayout(linkedin_section, 1, 1)

        # Portfolio (full width)
        portfolio_section = QVBoxLayout()
        portfolio_header = QHBoxLayout()
        portfolio_label = QLabel("Portfolio URL")
        portfolio_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        portfolio_header.addWidget(portfolio_label)
        optional_label = QLabel("(Optional)")
        optional_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        portfolio_header.addWidget(optional_label)
        portfolio_header.addStretch()
        portfolio_section.addLayout(portfolio_header)
        self._portfolio_input = IconInput("🌐", "portfolio.com/janedoe")
        self._portfolio_input.setText(self._profile.get('portfolio_url', ''))
        portfolio_section.addWidget(self._portfolio_input)
        grid.addLayout(portfolio_section, 2, 0, 1, 2)

        layout.addLayout(grid)
        layout.addStretch()

        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_experience_page(self):
        """Page 2: Professional Experience"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {c.bg_primary}; border: none; }} QScrollArea > QWidget {{ background: {c.bg_primary}; }} QScrollArea > QWidget > QWidget {{ background: {c.bg_primary}; }}")

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        grid = QGridLayout()
        grid.setSpacing(16)

        # Current Job Title
        title_section = QVBoxLayout()
        title_label = QLabel("Current Job Title")
        title_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        title_section.addWidget(title_label)
        self._title_input = IconInput("💼", "Software Developer")
        self._title_input.setText(self._profile.get('current_title', ''))
        title_section.addWidget(self._title_input)
        grid.addLayout(title_section, 0, 0)

        # Years of Experience
        exp_section = QVBoxLayout()
        exp_label = QLabel("Years of Experience")
        exp_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        exp_section.addWidget(exp_label)
        self._experience_spin = QSpinBox()
        self._experience_spin.setRange(0, 50)
        self._experience_spin.setValue(self._profile.get('experience_years', 0))
        self._experience_spin.setSuffix(" years")
        self._experience_spin.setStyleSheet(f"""
            QSpinBox {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 14px;
            }}
            QSpinBox:focus {{
                border-color: {c.primary};
            }}
        """)
        exp_section.addWidget(self._experience_spin)
        grid.addLayout(exp_section, 0, 1)

        # Education
        edu_section = QVBoxLayout()
        edu_label = QLabel("Education Level")
        edu_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        edu_section.addWidget(edu_label)
        self._education_combo = QComboBox()
        self._education_combo.addItems([
            "High School", "Associate's Degree", "Bachelor's Degree",
            "Master's Degree", "PhD", "Other"
        ])
        self._education_combo.setStyleSheet(f"""
            QComboBox {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 14px;
            }}
            QComboBox:focus {{
                border-color: {c.primary};
            }}
            QComboBox::drop-down {{
                border: none;
                padding-right: 16px;
            }}
            QComboBox QAbstractItemView {{
                background: {c.bg_secondary};
                color: {c.text_primary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
            }}
        """)
        current_edu = self._profile.get('education_level', "Bachelor's Degree")
        index = self._education_combo.findText(current_edu)
        if index >= 0:
            self._education_combo.setCurrentIndex(index)
        edu_section.addWidget(self._education_combo)
        grid.addLayout(edu_section, 1, 0, 1, 2)

        layout.addLayout(grid)

        # Bio (full width)
        bio_label = QLabel("Professional Summary")
        bio_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        layout.addWidget(bio_label)

        self._bio_input = QTextEdit()
        self._bio_input.setPlaceholderText("Brief summary of your professional background and career goals...")
        self._bio_input.setText(self._profile.get('bio', ''))
        self._bio_input.setStyleSheet(f"""
            QTextEdit {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 14px;
            }}
            QTextEdit:focus {{
                border-color: {c.primary};
            }}
        """)
        self._bio_input.setMinimumHeight(120)
        layout.addWidget(self._bio_input)

        layout.addStretch()

        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_skills_page(self):
        """Page 3: Skills & Certifications"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {c.bg_primary}; border: none; }} QScrollArea > QWidget {{ background: {c.bg_primary}; }} QScrollArea > QWidget > QWidget {{ background: {c.bg_primary}; }}")

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        # Skills section
        skills_section = QVBoxLayout()
        skills_header = QHBoxLayout()
        skills_label = QLabel("Skills")
        skills_label.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600;")
        skills_header.addWidget(skills_label)
        skills_header.addStretch()
        skills_section.addLayout(skills_header)

        skills_desc = QLabel("Add your technical and professional skills")
        skills_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        skills_section.addWidget(skills_desc)

        self._skills_widget = SkillTagInput("Type a skill and press Enter...", ["React", "Next.js", "Node.js", "TypeScript", "Python", "WordPress", "Shopify", "SEO", "Google Ads", "GA4", "AutoCAD", "Revit", "BIM", "Turkish", "English", "Urdu"])
        existing_skills = self._profile.get('skills', [])
        if existing_skills:
            self._skills_widget.set_tags(existing_skills)
        skills_section.addWidget(self._skills_widget)

        layout.addLayout(skills_section)

        # Certifications section
        certs_section = QVBoxLayout()
        certs_header = QHBoxLayout()
        certs_label = QLabel("Certifications")
        certs_label.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600;")
        certs_header.addWidget(certs_label)
        certs_header.addStretch()
        certs_section.addLayout(certs_header)

        certs_desc = QLabel("Add your professional certifications")
        certs_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        certs_section.addWidget(certs_desc)

        self._certs_widget = SkillTagInput("Type a certification and press Enter...", ["PMP", "Google Ads Certification", "Google Analytics 4", "Meta Blueprint", "HubSpot Inbound", "AWS Cloud Practitioner", "AutoCAD Certified User"])
        existing_certs = self._profile.get('certifications', [])
        if existing_certs:
            self._certs_widget.set_tags(existing_certs)
        certs_section.addWidget(self._certs_widget)

        layout.addLayout(certs_section)
        layout.addStretch()

        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_preferences_page(self):
        """Page 4: Job Preferences"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {c.bg_primary}; border: none; }} QScrollArea > QWidget {{ background: {c.bg_primary}; }} QScrollArea > QWidget > QWidget {{ background: {c.bg_primary}; }}")

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        # Job Types
        types_label = QLabel("Preferred Job Types")
        types_label.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600;")
        layout.addWidget(types_label)

        types_grid = QGridLayout()
        types_grid.setSpacing(12)

        self._job_type_checkboxes = {}
        job_types = [
            ('it', 'IT / Programming'),
            ('civil', 'Civil Engineering'),
            ('freelance', 'Freelance / Contract'),
            ('marketing', 'Digital Marketing'),
            ('other', 'Other')
        ]

        selected_types = self._profile.get('preferred_job_types', ['it'])

        for i, (type_id, type_name) in enumerate(job_types):
            cb = QCheckBox(type_name)
            cb.setChecked(type_id in selected_types)
            cb.setStyleSheet(f"""
                QCheckBox {{
                    color: {c.text_primary};
                    font-size: 13px;
                    spacing: 8px;
                }}
                QCheckBox::indicator {{
                    width: 20px;
                    height: 20px;
                    border-radius: 4px;
                    border: 2px solid {c.border_light};
                }}
                QCheckBox::indicator:checked {{
                    background: {c.primary};
                    border-color: {c.primary};
                }}
            """)
            self._job_type_checkboxes[type_id] = cb
            types_grid.addWidget(cb, i // 2, i % 2)

        layout.addLayout(types_grid)

        # Work Location
        location_label = QLabel("Work Location Preference")
        location_label.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600; margin-top: 16px;")
        layout.addWidget(location_label)

        self._remote_combo = QComboBox()
        self._remote_combo.addItems([
            "Remote Only", "Hybrid (Remote + Office)", "On-site Only", "No Preference"
        ])
        self._remote_combo.setStyleSheet(f"""
            QComboBox {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 14px;
            }}
            QComboBox:focus {{
                border-color: {c.primary};
            }}
            QComboBox::drop-down {{
                border: none;
                padding-right: 16px;
            }}
            QComboBox QAbstractItemView {{
                background: {c.bg_secondary};
                color: {c.text_primary};
                border: 1px solid {c.border_light};
            }}
        """)
        remote_pref = self._profile.get('remote_preference', 'no_preference')
        pref_map = {'remote': 0, 'hybrid': 1, 'on_site': 2, 'no_preference': 3}
        self._remote_combo.setCurrentIndex(pref_map.get(remote_pref, 3))
        layout.addWidget(self._remote_combo)

        # Locations
        loc_label = QLabel("Preferred Locations")
        loc_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500; margin-top: 8px;")
        layout.addWidget(loc_label)

        self._locations_widget = SkillTagInput("Add a location...", ["Istanbul", "Ankara", "Izmir", "Turkey", "Remote", "Germany", "Pakistan", "Dubai"])
        existing_locs = self._profile.get('preferred_locations', [])
        if existing_locs:
            self._locations_widget.set_tags(existing_locs)
        layout.addWidget(self._locations_widget)

        # Salary
        salary_label = QLabel("Minimum Salary Expectation")
        salary_label.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600; margin-top: 16px;")
        layout.addWidget(salary_label)

        salary_row = QHBoxLayout()
        self._salary_min_spin = QSpinBox()
        self._salary_min_spin.setRange(0, 500000)
        self._salary_min_spin.setSingleStep(5000)
        self._salary_min_spin.setValue(self._profile.get('salary_min', 50000))
        self._salary_min_spin.setPrefix("$ ")
        self._salary_min_spin.setStyleSheet(f"""
            QSpinBox {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 14px;
            }}
        """)
        salary_row.addWidget(self._salary_min_spin, 1)

        self._salary_currency = QComboBox()
        self._salary_currency.addItems(["USD", "EUR", "GBP", "AUD", "CAD"])
        self._salary_currency.setStyleSheet(f"""
            QComboBox {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 14px;
                min-width: 80px;
            }}
        """)
        salary_row.addWidget(self._salary_currency)
        layout.addLayout(salary_row)

        layout.addStretch()

        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_cv_page(self):
        """Page 5: CV Upload"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {c.bg_primary}; border: none; }} QScrollArea > QWidget {{ background: {c.bg_primary}; }} QScrollArea > QWidget > QWidget {{ background: {c.bg_primary}; }}")

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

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
        upload_layout.setContentsMargins(32, 40, 32, 40)
        upload_layout.setSpacing(16)
        upload_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        upload_icon = QLabel("📄")
        upload_icon.setStyleSheet("font-size: 40px;")
        upload_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(upload_icon)

        upload_text = QLabel("Drop your CV here or click to browse")
        upload_text.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 500;")
        upload_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(upload_text)

        upload_hint = QLabel("Supports PDF, DOCX, TXT")
        upload_hint.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        upload_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(upload_hint)

        browse_btn = QPushButton("Browse Files")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {c.primary};
                border: 1px solid {c.primary};
                border-radius: 8px;
                padding: 10px 24px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(14, 124, 123, 0.1);
            }}
        """)
        browse_btn.clicked.connect(self._browse_cv)
        upload_layout.addWidget(browse_btn, 0, Qt.AlignmentFlag.AlignCenter)

        self._cv_path_label = QLabel("")
        self._cv_path_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        self._cv_path_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(self._cv_path_label)

        layout.addWidget(upload_area)

        # Or divider
        or_label = QLabel("— OR —")
        or_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        or_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; margin: 8px 0;")
        layout.addWidget(or_label)

        # CV Content
        content_label = QLabel("Paste your CV content")
        content_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 500;")
        layout.addWidget(content_label)

        self._cv_content = QTextEdit()
        self._cv_content.setPlaceholderText("Paste or type your CV content here...")
        self._cv_content.setText(self._profile.get('cv_content', ''))
        self._cv_content.setStyleSheet(f"""
            QTextEdit {{
                background: {c.bg_tertiary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 14px 16px;
                color: {c.text_primary};
                font-size: 13px;
            }}
            QTextEdit:focus {{
                border-color: {c.primary};
            }}
        """)
        self._cv_content.setMinimumHeight(180)
        layout.addWidget(self._cv_content)

        layout.addStretch()

        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_summary_page(self):
        """Page 6: Summary"""
        c = Theme.get_colors()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {c.bg_primary}; border: none; }} QScrollArea > QWidget {{ background: {c.bg_primary}; }} QScrollArea > QWidget > QWidget {{ background: {c.bg_primary}; }}")

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        # Summary card
        summary_card = QFrame()
        summary_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        summary_layout = QVBoxLayout(summary_card)
        summary_layout.setContentsMargins(24, 24, 24, 24)

        self._summary_label = QLabel()
        self._summary_label.setWordWrap(True)
        self._summary_label.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; line-height: 1.8;")
        summary_layout.addWidget(self._summary_label)

        layout.addWidget(summary_card)

        # What's next
        next_card = QFrame()
        next_card.setStyleSheet(f"""
            .QFrame {{
                background: rgba(14, 124, 123, 0.1);
                border: 1px solid rgba(14, 124, 123, 0.2);
                border-radius: 12px;
            }}
        """)
        next_layout = QVBoxLayout(next_card)
        next_layout.setContentsMargins(24, 24, 24, 24)
        next_layout.setSpacing(12)

        next_title = QLabel("🚀  What's Next?")
        next_title.setStyleSheet(f"color: {c.primary}; font-size: 15px; font-weight: 600;")
        next_layout.addWidget(next_title)

        next_items = QLabel(
            "1. Configure your API keys in Settings for AI features\n"
            "2. Start searching for jobs matching your preferences\n"
            "3. Use the CV Optimizer to tailor your CV for specific jobs\n"
            "4. Track your applications in the Application Tracker"
        )
        next_items.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; line-height: 1.8;")
        next_layout.addWidget(next_items)

        layout.addWidget(next_card)
        layout.addStretch()

        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_footer(self) -> QWidget:
        """Create footer with navigation buttons"""
        c = Theme.get_colors()

        footer = QFrame()
        footer.setStyleSheet(f"""
            .QFrame {{
                background: #ffffff;
                border-top: 1px solid {c.border_light};
            }}
        """)

        layout = QHBoxLayout(footer)
        layout.setContentsMargins(32, 20, 32, 20)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {c.text_secondary};
                border: none;
                font-size: 13px;
                font-weight: 500;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                color: {c.text_primary};
            }}
        """)
        self._cancel_btn.clicked.connect(self.reject)
        layout.addWidget(self._cancel_btn)

        layout.addStretch()

        self._back_btn = QPushButton("← Back")
        self._back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._back_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {c.text_secondary};
                border: 1px solid {c.border_light};
                border-radius: 10px;
                font-size: 13px;
                font-weight: 500;
                padding: 12px 20px;
            }}
            QPushButton:hover {{
                background: {c.border_light};
            }}
        """)
        self._back_btn.clicked.connect(self._go_back)
        self._back_btn.setVisible(False)
        layout.addWidget(self._back_btn)

        self._next_btn = QPushButton("Next Step →")
        self._next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._next_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary};
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 13px;
                font-weight: 600;
                padding: 12px 24px;
            }}
            QPushButton:hover {{
                background: #5558e0;
            }}
        """)
        self._next_btn.clicked.connect(self._go_next)
        layout.addWidget(self._next_btn)

        return footer

    def _go_next(self):
        """Go to next page"""
        if self._current_page < self._total_pages - 1:
            # Validate current page
            if not self._validate_page():
                return

            self._current_page += 1
            self._stack.setCurrentIndex(self._current_page)
            self._progress.set_step(self._current_page)
            self._update_buttons()

            # Update summary on last page
            if self._current_page == self._total_pages - 1:
                self._update_summary()
        else:
            # Finish
            self._finish()

    def _go_back(self):
        """Go to previous page"""
        if self._current_page > 0:
            self._current_page -= 1
            self._stack.setCurrentIndex(self._current_page)
            self._progress.set_step(self._current_page)
            self._update_buttons()

    def _update_buttons(self):
        """Update button states"""
        self._back_btn.setVisible(self._current_page > 0)

        if self._current_page == self._total_pages - 1:
            self._next_btn.setText("Complete Setup ✓")
        else:
            self._next_btn.setText("Next Step →")

    def _validate_page(self) -> bool:
        """Validate current page"""
        if self._current_page == 0:
            if not self._name_input.text().strip():
                self.show_error("Validation Error", "Please enter your name.")
                return False
            if not self._email_input.text().strip():
                self.show_error("Validation Error", "Please enter your email.")
                return False
        return True

    def _update_summary(self):
        """Update summary page"""
        profile = self._collect_profile()

        summary = f"""
<b>Name:</b> {profile.get('name', 'Not provided')}<br>
<b>Email:</b> {profile.get('email', 'Not provided')}<br>
<b>Phone:</b> {profile.get('phone', 'Not provided')}<br>
<br>
<b>Current Title:</b> {profile.get('current_title', 'Not provided')}<br>
<b>Experience:</b> {profile.get('experience_years', 0)} years<br>
<b>Education:</b> {profile.get('education_level', 'Not provided')}<br>
<br>
<b>Skills:</b> {', '.join(profile.get('skills', [])) or 'None added'}<br>
<b>Certifications:</b> {', '.join(profile.get('certifications', [])) or 'None added'}<br>
<br>
<b>Work Preference:</b> {profile.get('remote_preference', 'No preference')}<br>
<b>Locations:</b> {', '.join(profile.get('preferred_locations', [])) or 'Any'}<br>
"""
        self._summary_label.setText(summary)

    def _browse_cv(self):
        """Browse for CV file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select CV File", "",
            "Documents (*.pdf *.docx *.doc *.txt);;All Files (*)"
        )
        if file_path:
            self._cv_path_label.setText(f"Selected: {os.path.basename(file_path)}")
            if file_path.endswith('.txt'):
                try:
                    with open(file_path, 'r') as f:
                        self._cv_content.setText(f.read())
                except:
                    pass

    def _collect_profile(self) -> Dict[str, Any]:
        """Collect all profile data"""
        selected_types = [
            type_id for type_id, cb in self._job_type_checkboxes.items()
            if cb.isChecked()
        ]

        remote_map = {0: 'remote', 1: 'hybrid', 2: 'on_site', 3: 'no_preference'}
        remote_pref = remote_map.get(self._remote_combo.currentIndex(), 'no_preference')

        return {
            'name': self._name_input.text().strip(),
            'email': self._email_input.text().strip(),
            'phone': self._phone_input.text().strip(),
            'linkedin_url': self._linkedin_input.text().strip(),
            'portfolio_url': self._portfolio_input.text().strip(),
            'current_title': self._title_input.text().strip(),
            'experience_years': self._experience_spin.value(),
            'education_level': self._education_combo.currentText(),
            'bio': self._bio_input.toPlainText().strip(),
            'skills': self._skills_widget.get_tags(),
            'certifications': self._certs_widget.get_tags(),
            'preferred_job_types': selected_types,
            'remote_preference': remote_pref,
            'preferred_locations': self._locations_widget.get_tags(),
            'salary_min': self._salary_min_spin.value(),
            'salary_currency': self._salary_currency.currentText(),
            'cv_content': self._cv_content.toPlainText().strip()
        }

    def _finish(self):
        """Complete the wizard"""
        profile = self._collect_profile()
        self.profile_completed.emit(profile)
        self.accept()

    def get_profile(self) -> Dict[str, Any]:
        """Get the collected profile data"""
        return self._collect_profile()
