#!/usr/bin/env python3
"""
Modern Job Details Panel for Job Hunter Bot

Comprehensive job details display with modern design:
- Header with title, company, gradient avatar
- Quick action buttons with smooth hover effects
- Job info cards with icons
- Match score gauge with color coding
- Full description with clean typography
- Requirements with skill match indicators
- Similar jobs section
"""

from core.utils.links import is_jooble, posting_url
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QSizePolicy, QTextBrowser, QGridLayout,
    QGraphicsDropShadowEffect
)
from PyQt6.QtCore import QSize, Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QDesktopServices, QPixmap, QColor
from typing import Optional, Dict, Any, List

from gui.widgets.base_widgets import MatchScoreGauge, Badge, Card, TagWidget
from gui.styles import icons
from core.ingest.external_jobs import clean_title
from gui.widgets.flow_layout import FlowLayout
from gui.styles.theme import Theme, StyleSheets


class JobDetailsPanel(QWidget):
    """Modern panel for displaying detailed job information"""

    apply_clicked = pyqtSignal(dict)
    bookmark_clicked = pyqtSignal(dict)
    hide_clicked = pyqtSignal(dict)
    optimize_cv_clicked = pyqtSignal(dict)
    cover_letter_clicked = pyqtSignal(dict)
    similar_job_clicked = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._job = None
        self._user_skills = []

        self._setup_ui()

    def _setup_ui(self):
        """Setup the UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        c = Theme.get_colors()

        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {c.bg_primary};
                border: none;
            }}
            {StyleSheets.get_scrollbar_style()}
        """)

        content = QWidget()
        content.setStyleSheet(f".QWidget {{ background-color: {c.bg_primary}; }}")
        self._content_layout = QVBoxLayout(content)
        self._content_layout.setContentsMargins(24, 24, 24, 24)
        self._content_layout.setSpacing(20)

        # No job selected message
        self._no_job_label = QLabel("Select a job to view details")
        self._no_job_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._no_job_label.setStyleSheet(f"""
            color: {c.text_muted};
            font-size: 16px;
            padding: 80px 40px;
            background-color: {c.bg_secondary};
            border-radius: 16px;
            border: 2px dashed {c.border_light};
        """)
        self._content_layout.addWidget(self._no_job_label)

        # Job details container (hidden initially)
        self._details_container = QWidget()
        self._details_container.setVisible(False)
        self._details_container.setStyleSheet("background: transparent;")
        details_layout = QVBoxLayout(self._details_container)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.setSpacing(20)

        # Header section
        header = self._create_header_section()
        details_layout.addWidget(header)

        # Quick actions
        actions = self._create_actions_section()
        details_layout.addWidget(actions)

        # Job info grid
        info = self._create_info_section()
        details_layout.addWidget(info)

        # Description
        desc = self._create_description_section()
        details_layout.addWidget(desc)

        # Requirements
        reqs = self._create_requirements_section()
        details_layout.addWidget(reqs)

        # Similar jobs
        similar = self._create_similar_section()
        details_layout.addWidget(similar)

        details_layout.addStretch()

        self._content_layout.addWidget(self._details_container)

        scroll.setWidget(content)
        layout.addWidget(scroll)

    def _create_header_section(self) -> QWidget:
        """Create modern header section"""
        c = Theme.get_colors()

        section = QFrame()
        section.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)

        # Add shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 20))
        shadow.setOffset(0, 2)
        section.setGraphicsEffect(shadow)

        layout = QHBoxLayout(section)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Company logo placeholder with gradient
        self._logo_label = QLabel()
        self._logo_label.setFixedSize(52, 52)
        self._logo_label.setStyleSheet(f"""
            background: {c.primary_gradient};
            border-radius: 14px;
            color: {c.text_light};
            font-size: 22px;
            font-weight: 700;
        """)
        self._logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._logo_label, 0, Qt.AlignmentFlag.AlignTop)

        # Title and company
        title_widget = QWidget()
        title_widget.setStyleSheet("background: transparent;")
        title_layout = QVBoxLayout(title_widget)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(8)

        self._title_label = QLabel()
        self._title_label.setStyleSheet(f"""
            font-size: 19px;
            font-weight: 700;
            color: {c.text_primary};
            letter-spacing: -0.3px;
        """)
        self._title_label.setWordWrap(True)
        self._title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._title_label.setMinimumWidth(0)
        title_layout.addWidget(self._title_label)

        self._company_label = QLabel()
        self._company_label.setStyleSheet(f"""
            font-size: 15px;
            color: {c.text_secondary};
            font-weight: 500;
        """)
        title_layout.addWidget(self._company_label)

        # Source badge
        self._source_badge = Badge(variant="outline")
        self._badge_row = QHBoxLayout()
        self._badge_row.setContentsMargins(0, 0, 0, 0)
        self._badge_row.addWidget(self._source_badge, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._badge_row.addStretch()
        title_layout.addLayout(self._badge_row)

        title_widget.setMinimumWidth(0)
        title_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(title_widget, 1)

        # Match score gauge
        gauge_container = QWidget()
        gauge_container.setStyleSheet("background: transparent;")
        gauge_layout = QVBoxLayout(gauge_container)
        gauge_layout.setContentsMargins(0, 0, 0, 0)
        gauge_layout.setSpacing(4)
        gauge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        match_label = QLabel("Match")
        match_label.setStyleSheet(f"color: {c.text_muted}; font-size: 11px; font-weight: 600;")
        match_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gauge_layout.addWidget(match_label)

        self._score_gauge = MatchScoreGauge(size=64)
        gauge_layout.addWidget(self._score_gauge)

        self._badge_row.addWidget(gauge_container, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        return section

    def _create_actions_section(self) -> QWidget:
        """Create modern quick actions section"""
        c = Theme.get_colors()

        section = QWidget()
        section.setStyleSheet("background: transparent;")
        layout = FlowLayout(section, 0, 10, 10)

        # Apply button - prominent
        self._apply_btn = QPushButton("  Apply")
        self._apply_btn.setIcon(icons.icon("Check", "#ffffff", 18, 1.9))
        self._apply_btn.setIconSize(QSize(18, 18))
        self._apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_btn.setStyleSheet(StyleSheets.get_button_style("success") + "QPushButton { padding: 0 20px; min-width: 0; min-height: 44px; max-height: 44px; }")
        self._apply_btn.setFixedHeight(44)
        self._apply_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._apply_btn.clicked.connect(lambda: self.apply_clicked.emit(self._job) if self._job else None)
        layout.addWidget(self._apply_btn)

        # Bookmark button
        self._bookmark_btn = QPushButton("  Bookmark")
        self._bookmark_btn.setIcon(icons.icon("Bookmark", Theme.get_colors().text_primary, 18, 1.7))
        self._bookmark_btn.setIconSize(QSize(18, 18))
        self._bookmark_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._bookmark_btn.setStyleSheet(StyleSheets.get_button_style("secondary") + "QPushButton { padding: 0 20px; min-width: 0; min-height: 44px; max-height: 44px; }")
        self._bookmark_btn.setFixedHeight(44)
        self._bookmark_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._bookmark_btn.setCheckable(True)
        self._bookmark_btn.clicked.connect(self._on_bookmark_clicked)
        layout.addWidget(self._bookmark_btn)

        # Optimize CV button
        self._optimize_btn = QPushButton("  Optimize CV")
        self._optimize_btn.setIcon(icons.icon("Sparkles", "#ffffff", 18, 1.7))
        self._optimize_btn.setIconSize(QSize(18, 18))
        self._optimize_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._optimize_btn.setStyleSheet(StyleSheets.get_button_style("primary") + "QPushButton { padding: 0 20px; min-width: 0; min-height: 44px; max-height: 44px; }")
        self._optimize_btn.setFixedHeight(44)
        self._optimize_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._optimize_btn.clicked.connect(lambda: self.optimize_cv_clicked.emit(self._job) if self._job else None)
        layout.addWidget(self._optimize_btn)

        # Cover letter / application kit
        self._letter_btn = QPushButton("  Cover Letter")
        self._letter_btn.setIcon(icons.icon("DocumentText", Theme.get_colors().text_primary, 18, 1.7))
        self._letter_btn.setIconSize(QSize(18, 18))
        self._letter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._letter_btn.setStyleSheet(StyleSheets.get_button_style("secondary") + "QPushButton { padding: 0 20px; min-width: 0; min-height: 44px; max-height: 44px; }")
        self._letter_btn.setFixedHeight(44)
        self._letter_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._letter_btn.setToolTip("Draft a cover letter and see keyword gaps (works offline)")
        self._letter_btn.clicked.connect(lambda: self.cover_letter_clicked.emit(self._job) if self._job else None)
        layout.addWidget(self._letter_btn)

        # Hide button
        self._hide_btn = QPushButton("Hide")
        self._hide_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hide_btn.setStyleSheet(StyleSheets.get_button_style("ghost") + "QPushButton { padding: 0 16px; min-height: 44px; max-height: 44px; }")
        self._hide_btn.setFixedHeight(44)
        self._hide_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._hide_btn.clicked.connect(lambda: self.hide_clicked.emit(self._job) if self._job else None)
        layout.addWidget(self._hide_btn)

        return section

    def _create_info_section(self) -> QWidget:
        """Create modern job info grid section"""
        c = Theme.get_colors()

        section = QFrame()
        section.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)

        layout = QGridLayout(section)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Info items with icons
        self._info_labels = {}

        info_items = [
            ('location', 'MapPin', 'Location', 0, 0),
            ('salary', 'Banknotes', 'Salary', 0, 1),
            ('type', 'Briefcase', 'Job Type', 1, 0),
            ('employment', 'Clock', 'Employment', 1, 1),
            ('posted', 'CalendarDays', 'Posted', 2, 0),
            ('deadline', 'Flag', 'Deadline', 2, 1),
        ]

        for key, icon, label, row, col in info_items:
            item_widget = QWidget()
            item_widget.setStyleSheet("background: transparent;")
            item_layout = QHBoxLayout(item_widget)
            item_layout.setContentsMargins(0, 0, 0, 0)
            item_layout.setSpacing(12)

            # Icon
            icon_label = QLabel()
            icon_label.setPixmap(icons.pixmap(icon, c.primary, 20, 1.6))
            icon_label.setFixedSize(40, 40)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_label.setStyleSheet(f"""
                background-color: {c.bg_tertiary};
                border-radius: 10px;
                font-size: 18px;
                color: {c.primary};
            """)
            item_layout.addWidget(icon_label)

            # Text container
            text_widget = QWidget()
            text_widget.setStyleSheet("background: transparent;")
            text_layout = QVBoxLayout(text_widget)
            text_layout.setContentsMargins(0, 0, 0, 0)
            text_layout.setSpacing(2)

            title = QLabel(label)
            title.setStyleSheet(f"color: {c.text_muted}; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;")
            text_layout.addWidget(title)

            value = QLabel("--")
            value.setStyleSheet(f"color: {c.text_primary}; font-size: 14px; font-weight: 600;")
            value.setWordWrap(True)
            text_layout.addWidget(value)

            item_layout.addWidget(text_widget, 1)

            self._info_labels[key] = value
            layout.addWidget(item_widget, row, col)

        return section

    def _create_description_section(self) -> QWidget:
        """Create modern description section"""
        c = Theme.get_colors()

        section = QWidget()
        section.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Title
        title = QLabel("Job Description")
        title.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {c.text_primary};")
        layout.addWidget(title)

        # Description browser
        self._description_browser = QTextBrowser()
        self._description_browser.setOpenExternalLinks(True)
        self._description_browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                padding: 20px;
                color: {c.text_primary};
                font-size: 14px;
                line-height: 1.6;
            }}
        """)
        self._description_browser.setMinimumHeight(250)
        layout.addWidget(self._description_browser)

        # View original button
        view_btn = QPushButton("  View Original Posting")
        self._view_btn = view_btn
        view_btn.setIcon(icons.icon("ArrowTopRightOnSquare", Theme.get_colors().primary, 18, 1.7))
        view_btn.setIconSize(QSize(18, 18))
        view_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        view_btn.setStyleSheet(StyleSheets.get_button_style("link"))
        view_btn.clicked.connect(self._open_job_url)
        layout.addWidget(view_btn, 0, Qt.AlignmentFlag.AlignLeft)

        return section

    def _create_requirements_section(self) -> QWidget:
        """Create modern requirements section"""
        c = Theme.get_colors()

        section = QFrame()
        section.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)

        layout = QVBoxLayout(section)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("Requirements")
        title.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {c.text_primary};")
        layout.addWidget(title)

        # Experience
        exp_container = QWidget()
        exp_container.setStyleSheet("background: transparent;")
        exp_layout = QHBoxLayout(exp_container)
        exp_layout.setContentsMargins(0, 0, 0, 0)
        exp_layout.setSpacing(8)

        exp_icon = QLabel()
        exp_icon.setPixmap(icons.pixmap("Clock", c.primary, 18, 1.6))
        exp_layout.addWidget(exp_icon)

        self._experience_label = QLabel()
        self._experience_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        exp_layout.addWidget(self._experience_label, 1)

        layout.addWidget(exp_container)

        # Education
        edu_container = QWidget()
        edu_container.setStyleSheet("background: transparent;")
        edu_layout = QHBoxLayout(edu_container)
        edu_layout.setContentsMargins(0, 0, 0, 0)
        edu_layout.setSpacing(8)

        edu_icon = QLabel()
        edu_icon.setPixmap(icons.pixmap("AcademicCap", c.primary, 18, 1.6))
        edu_layout.addWidget(edu_icon)

        self._education_label = QLabel()
        self._education_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        edu_layout.addWidget(self._education_label, 1)

        layout.addWidget(edu_container)

        # Skills section
        skills_divider = QFrame()
        skills_divider.setFrameShape(QFrame.Shape.HLine)
        skills_divider.setStyleSheet(f"background-color: {c.border_light};")
        layout.addWidget(skills_divider)

        skills_title = QLabel("Required Skills")
        skills_title.setStyleSheet(f"font-weight: 600; font-size: 14px; color: {c.text_primary};")
        layout.addWidget(skills_title)

        self._required_skills_widget = QWidget()
        self._required_skills_widget.setStyleSheet("background: transparent;")
        self._required_skills_layout = FlowLayout(self._required_skills_widget, 0, 8, 8)
        layout.addWidget(self._required_skills_widget)

        # Preferred skills
        preferred_title = QLabel("Preferred Skills")
        preferred_title.setStyleSheet(f"font-weight: 600; font-size: 14px; color: {c.text_primary};")
        layout.addWidget(preferred_title)

        self._preferred_skills_widget = QWidget()
        self._preferred_skills_widget.setStyleSheet("background: transparent;")
        self._preferred_skills_layout = FlowLayout(self._preferred_skills_widget, 0, 8, 8)
        layout.addWidget(self._preferred_skills_widget)

        return section

    def _create_similar_section(self) -> QWidget:
        """Create modern similar jobs section"""
        c = Theme.get_colors()

        section = QWidget()
        section.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel("Similar Jobs")
        title.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {c.text_primary};")
        layout.addWidget(title)

        self._similar_jobs_widget = QWidget()
        self._similar_jobs_widget.setStyleSheet("background: transparent;")
        self._similar_jobs_layout = QVBoxLayout(self._similar_jobs_widget)
        self._similar_jobs_layout.setContentsMargins(0, 0, 0, 0)
        self._similar_jobs_layout.setSpacing(12)
        layout.addWidget(self._similar_jobs_widget)

        return section

    def set_job(self, job: Dict[str, Any]):
        """Set the job to display"""
        self._job = job

        if job is None:
            self._no_job_label.setVisible(True)
            self._details_container.setVisible(False)
            return

        self._no_job_label.setVisible(False)
        self._details_container.setVisible(True)
        jooble = is_jooble(job.get('url') or '')
        self._view_btn.setText("  Find posting (Jooble link may be blocked)" if jooble else "  View Original Posting")

        c = Theme.get_colors()

        # Header
        self._title_label.setText(clean_title(job.get('title', 'Unknown Position')))

        company = job.get('company', {})
        if isinstance(company, dict):
            company_name = company.get('name', 'Unknown Company')
        else:
            company_name = str(company)
        self._company_label.setText(company_name)

        # Logo placeholder with first letter
        self._logo_label.setText(company_name[0].upper() if company_name else '?')

        # Source badge
        source = job.get('source', 'Unknown')
        self._source_badge.setText(source)

        # Match score
        score = job.get('match_score', 0) or 0
        self._score_gauge.set_value(score)

        # Bookmark state
        is_bookmarked = job.get('is_bookmarked', False)
        self._bookmark_btn.setChecked(is_bookmarked)
        self._bookmark_btn.setText("  Bookmarked" if is_bookmarked else "  Bookmark")

        # Info grid
        location = job.get('location', {})
        if isinstance(location, dict):
            loc_str = str(location.get('city', ''))
            if location.get('is_remote'):
                loc_str = 'Remote' if not loc_str else f"{loc_str} (Remote)"
        else:
            loc_str = str(location) if location else '--'
        self._info_labels['location'].setText(loc_str)

        salary = job.get('salary', {})
        if isinstance(salary, dict) and (salary.get('min_amount') or salary.get('max_amount')):
            sal_str = f"${salary.get('min_amount', 0):,.0f}"
            if salary.get('max_amount'):
                sal_str += f" - ${salary.get('max_amount'):,.0f}"
            sal_str += f" {salary.get('currency', 'USD')}/{salary.get('period', 'year')}"
        else:
            sal_str = str(salary) if salary else (str((job.get('extra_data') or {}).get('salary_text') or '') or 'Not specified')
        self._info_labels['salary'].setText(sal_str)

        job_type = job.get('job_type', {})
        if isinstance(job_type, dict):
            type_str = job_type.get('value', 'Other')
        else:
            type_str = str(job_type) if job_type else '--'
        self._info_labels['type'].setText(type_str.replace('_', ' ').title())

        self._info_labels['employment'].setText(
            job.get('employment_type', '--').replace('_', ' ').title()
        )

        posted = job.get('posted_date')
        if posted:
            if hasattr(posted, 'strftime'):
                posted_str = posted.strftime('%Y-%m-%d')
            else:
                posted_str = str(posted)[:10]
        else:
            posted_str = '--'
        self._info_labels['posted'].setText(posted_str)

        deadline = job.get('application_deadline')
        if deadline:
            if hasattr(deadline, 'strftime'):
                deadline_str = deadline.strftime('%Y-%m-%d')
            else:
                deadline_str = str(deadline)[:10]
        else:
            deadline_str = 'Open'
        self._info_labels['deadline'].setText(deadline_str)

        # Description
        description = job.get('description', 'No description available.')
        self._description_browser.setHtml(f"""
            <div style='font-family: -apple-system, BlinkMacSystemFont, sans-serif; line-height: 1.7; color: {c.text_primary};'>
                {description}
            </div>
        """)

        # Requirements
        requirements = job.get('requirements', {})
        if isinstance(requirements, dict):
            exp_years = requirements.get('experience_years')
            if exp_years:
                self._experience_label.setText(f"Experience: {exp_years}+ years required")
            else:
                self._experience_label.setText("Experience: Not specified")

            education = requirements.get('education_level')
            if education:
                self._education_label.setText(f"Education: {education.replace('_', ' ').title()}")
            else:
                self._education_label.setText("Education: Not specified")

            # Skills
            self._populate_skills(
                self._required_skills_layout,
                requirements.get('skills_required', []),
                required=True
            )
            self._populate_skills(
                self._preferred_skills_layout,
                requirements.get('skills_preferred', []),
                required=False
            )
        else:
            self._experience_label.setText("Experience: Not specified")
            self._education_label.setText("Education: Not specified")

    def _populate_skills(self, layout: QHBoxLayout, skills: List[str], required: bool):
        """Populate skills with modern match indicators"""
        # Clear existing
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        c = Theme.get_colors()

        for skill in skills[:10]:  # Limit to 10 skills
            # Check if user has this skill
            has_skill = skill.lower() in [s.lower() for s in self._user_skills]

            badge = QLabel(skill)
            if has_skill:
                badge.setStyleSheet(f"""
                    background-color: {c.success_light};
                    color: {c.success};
                    padding: 6px 14px;
                    border-radius: 14px;
                    font-size: 12px;
                    font-weight: 600;
                    border: 1px solid {c.success};
                """)
            else:
                badge.setStyleSheet(f"""
                    background-color: {c.bg_tertiary};
                    color: {c.text_secondary};
                    padding: 6px 14px;
                    border-radius: 14px;
                    font-size: 12px;
                    font-weight: 500;
                    border: 1px solid transparent;
                """)
            layout.addWidget(badge)

    def _on_bookmark_clicked(self):
        """Handle bookmark button click"""
        if self._job:
            self._job['is_bookmarked'] = self._bookmark_btn.isChecked()
            self._bookmark_btn.setText("  Bookmarked" if self._bookmark_btn.isChecked() else "  Bookmark")
            self.bookmark_clicked.emit(self._job)

    def _open_job_url(self):
        """Open job URL in browser"""
        if self._job and self._job.get('url'):
            QDesktopServices.openUrl(QUrl(posting_url(self._job)))

    def set_user_skills(self, skills: List[str]):
        """Set user skills for matching"""
        self._user_skills = skills
        # Refresh if job is displayed
        if self._job:
            self.set_job(self._job)

    def set_similar_jobs(self, jobs: List[Dict]):
        """Set similar jobs"""
        # Clear existing
        while self._similar_jobs_layout.count():
            item = self._similar_jobs_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        c = Theme.get_colors()

        for job in jobs[:5]:  # Limit to 5
            job_card = Card(clickable=True, shadow=True, padding=16)
            card_layout = job_card.get_layout()
            card_layout.setSpacing(6)

            title = QLabel(job.get('title', 'Unknown'))
            title.setStyleSheet(f"font-weight: 600; color: {c.text_primary}; font-size: 14px;")
            card_layout.addWidget(title)

            company = job.get('company', {})
            company_name = company.get('name', 'Unknown') if isinstance(company, dict) else str(company)
            company_label = QLabel(company_name)
            company_label.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
            card_layout.addWidget(company_label)

            job_card.clicked.connect(lambda j=job: self.similar_job_clicked.emit(j))
            self._similar_jobs_layout.addWidget(job_card)

    def get_job(self) -> Optional[Dict]:
        """Get current job"""
        return self._job
