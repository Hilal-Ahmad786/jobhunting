#!/usr/bin/env python3
"""
Analytics Dashboard Widget for Job Hunter Bot

Provides visual analytics including:
- Summary cards (Total Jobs, Applications, Response Rate, Interview Rate)
- Application funnel with horizontal progress bars
- Jobs by source vertical bar chart
- Salary distribution histogram
- Top skills cloud
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGridLayout, QScrollArea, QSizePolicy,
    QProgressBar, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPainterPath
from typing import Optional, Dict, Any, List
from collections import Counter

from gui.styles.theme import Theme, StyleSheets


class StatCard(QFrame):
    """Modern stat card with icon, value and trend"""

    def __init__(
        self,
        title: str,
        value: str,
        icon: str = "",
        icon_color: str = "#6467f2",
        trend: str = "",
        trend_positive: bool = True,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)

        c = Theme.get_colors()

        self.setStyleSheet(f"""
            StatCard {{
                background: {c.bg_secondary};
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 12px;
            }}
            StatCard:hover {{
                border-color: rgba(100, 103, 242, 0.5);
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Top row: icon and trend
        top_row = QHBoxLayout()

        # Icon container
        icon_frame = QFrame()
        icon_frame.setFixedSize(40, 40)
        icon_frame.setStyleSheet(f"""
            .QFrame {{
                background: {icon_color}20;
                border-radius: 10px;
            }}
        """)
        icon_layout = QHBoxLayout(icon_frame)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_label = QLabel(icon)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet(f"font-size: 18px;")
        icon_layout.addWidget(icon_label)
        top_row.addWidget(icon_frame)

        top_row.addStretch()

        # Trend badge
        if trend:
            trend_frame = QFrame()
            if trend_positive:
                trend_bg = "rgba(34, 197, 94, 0.1)"
                trend_color = "#22c55e"
                trend_icon = "↑"
            else:
                trend_bg = "rgba(239, 68, 68, 0.1)"
                trend_color = "#ef4444"
                trend_icon = "↓"

            trend_frame.setStyleSheet(f"""
                .QFrame {{
                    background: {trend_bg};
                    border-radius: 12px;
                    padding: 4px 8px;
                }}
            """)
            trend_layout = QHBoxLayout(trend_frame)
            trend_layout.setContentsMargins(8, 4, 8, 4)
            trend_layout.setSpacing(2)

            trend_label = QLabel(f"{trend_icon} {trend}")
            trend_label.setStyleSheet(f"color: {trend_color}; font-size: 12px; font-weight: 600;")
            trend_layout.addWidget(trend_label)

            top_row.addWidget(trend_frame)

        layout.addLayout(top_row)

        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px; font-weight: 500;")
        layout.addWidget(title_label)

        # Value
        self._value_label = QLabel(value)
        self._value_label.setStyleSheet(f"color: {c.text_primary}; font-size: 32px; font-weight: 800;")
        layout.addWidget(self._value_label)

    def set_value(self, value: str):
        """Update the value"""
        self._value_label.setText(value)


class FunnelProgressBar(QFrame):
    """Single funnel stage with horizontal progress bar"""

    def __init__(self, label: str, value: int, max_value: int, percentage: float = 0, is_success: bool = False, parent=None):
        super().__init__(parent)

        c = Theme.get_colors()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Label and value row
        top_row = QHBoxLayout()
        label_widget = QLabel(label)
        label_widget.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px; font-weight: 500;")
        top_row.addWidget(label_widget)

        top_row.addStretch()

        value_widget = QLabel(str(value))
        value_widget.setStyleSheet(f"color: {c.text_primary}; font-size: 13px; font-weight: 700;")
        top_row.addWidget(value_widget)

        layout.addLayout(top_row)

        # Progress bar
        progress_container = QFrame()
        progress_container.setFixedHeight(12)
        progress_container.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_tertiary};
                border-radius: 6px;
            }}
        """)

        bar_width = int((value / max_value * 100)) if max_value > 0 else 0
        bar_color = "#22c55e" if is_success else c.primary

        self._progress_bar = QFrame(progress_container)
        self._progress_bar.setFixedHeight(12)
        self._progress_bar.setStyleSheet(f"""
            .QFrame {{
                background: {bar_color};
                border-radius: 6px;
            }}
        """)

        layout.addWidget(progress_container)

        # Store for resizing
        self._bar_width_percent = bar_width
        self._progress_container = progress_container

    def resizeEvent(self, event):
        super().resizeEvent(event)
        container_width = self._progress_container.width()
        bar_width = int(container_width * self._bar_width_percent / 100)
        self._progress_bar.setFixedWidth(max(bar_width, 4))


class VerticalBarChart(QWidget):
    """Vertical bar chart widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []
        self.setMinimumHeight(200)

    def set_data(self, data: List[tuple]):
        """Set chart data as [(label, value), ...]"""
        self._data = data
        self.update()

    def paintEvent(self, event):
        if not self._data:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        c = Theme.get_colors()

        width = self.width()
        height = self.height()

        max_val = max(item[1] for item in self._data) if self._data else 1
        if max_val == 0:
            max_val = 1

        bar_count = len(self._data)
        if bar_count == 0:
            return

        padding = 20
        chart_height = height - 50
        bar_width = min(48, (width - padding * 2) / bar_count - 10)
        spacing = (width - padding * 2 - bar_width * bar_count) / (bar_count + 1)

        # Draw bars
        x = padding + spacing

        for label, value in self._data:
            bar_height = int((value / max_val) * chart_height) if max_val > 0 else 0
            bar_y = height - 30 - bar_height

            # Bar opacity based on value
            opacity = 0.4 + (value / max_val) * 0.6
            bar_color = QColor(c.primary)
            bar_color.setAlphaF(opacity)

            # Draw bar with rounded top
            path = QPainterPath()
            radius = 4
            path.moveTo(x, height - 30)
            path.lineTo(x, bar_y + radius)
            path.quadTo(x, bar_y, x + radius, bar_y)
            path.lineTo(x + bar_width - radius, bar_y)
            path.quadTo(x + bar_width, bar_y, x + bar_width, bar_y + radius)
            path.lineTo(x + bar_width, height - 30)
            path.closeSubpath()

            painter.fillPath(path, bar_color)

            # Label
            painter.setPen(QColor(c.text_secondary))
            painter.setFont(QFont("Inter", 10))
            painter.drawText(int(x), height - 15, int(bar_width), 20,
                           Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                           label[:8])

            x += bar_width + spacing


class SalaryHistogram(QWidget):
    """Salary distribution histogram widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []
        self.setMinimumHeight(180)

    def set_data(self, data: List[tuple]):
        """Set histogram data as [(label, value), ...]"""
        self._data = data
        self.update()

    def paintEvent(self, event):
        if not self._data:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        c = Theme.get_colors()

        width = self.width()
        height = self.height()

        max_val = max(item[1] for item in self._data) if self._data else 1
        if max_val == 0:
            max_val = 1

        bar_count = len(self._data)
        if bar_count == 0:
            return

        padding = 10
        chart_height = height - 40
        bar_width = (width - padding * 2) / bar_count - 4
        gap = 4

        x = padding

        # Find the peak bar
        peak_val = max(item[1] for item in self._data)

        for label, value in self._data:
            bar_height = int((value / max_val) * chart_height) if max_val > 0 else 0
            bar_y = height - 30 - bar_height

            # Highlight peak bar
            if value == peak_val and value > 0:
                bar_color = QColor(c.primary)
            else:
                bar_color = QColor(c.border_light)

            # Draw bar
            path = QPainterPath()
            radius = 2
            path.moveTo(x, height - 30)
            path.lineTo(x, bar_y + radius)
            path.quadTo(x, bar_y, x + radius, bar_y)
            path.lineTo(x + bar_width - radius, bar_y)
            path.quadTo(x + bar_width, bar_y, x + bar_width, bar_y + radius)
            path.lineTo(x + bar_width, height - 30)
            path.closeSubpath()

            painter.fillPath(path, bar_color)

            # Label
            if value == peak_val and value > 0:
                painter.setPen(QColor(c.text_primary))
                font = QFont("Inter", 9)
                font.setBold(True)
                painter.setFont(font)
            else:
                painter.setPen(QColor(c.text_secondary))
                painter.setFont(QFont("Inter", 9))

            painter.drawText(int(x), height - 15, int(bar_width), 20,
                           Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                           label)

            x += bar_width + gap


class SkillTag(QPushButton):
    """Skill tag button"""

    def __init__(self, skill: str, count: int, is_top: bool = False, parent=None):
        super().__init__(skill, parent)

        c = Theme.get_colors()

        if is_top:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: {c.primary};
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 8px 16px;
                    font-size: 13px;
                    font-weight: 600;
                }}
                QPushButton:hover {{
                    background: #5558e0;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: rgba(100, 103, 242, 0.1);
                    color: {c.text_primary};
                    border: none;
                    border-radius: 8px;
                    padding: 6px 12px;
                    font-size: 12px;
                    font-weight: 500;
                }}
                QPushButton:hover {{
                    background: {c.primary};
                    color: white;
                }}
            """)


class AnalyticsDashboard(QWidget):
    """Complete analytics dashboard matching Stitch design"""

    refresh_requested = pyqtSignal()

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        data: Dict[str, Any] = None
    ):
        super().__init__(parent)

        self._data = data or {}

        self._setup_ui()
        self._refresh_data()

    def _setup_ui(self):
        """Setup the UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        c = Theme.get_colors()

        # Header
        header = QFrame()
        header.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_primary};
                border-bottom: 1px solid {c.border_light};
            }}
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(32, 24, 32, 24)
        header_layout.setSpacing(4)

        top_row = QHBoxLayout()

        # Title section
        title_section = QVBoxLayout()
        title = QLabel("Analytics & Insights")
        title.setStyleSheet(f"""
            font-size: 28px;
            font-weight: 800;
            color: {c.text_primary};
            letter-spacing: -0.5px;
        """)
        title_section.addWidget(title)

        subtitle = QLabel("Track your job search performance over the last 30 days")
        subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        title_section.addWidget(subtitle)

        top_row.addLayout(title_section)
        top_row.addStretch()

        # Date filter
        date_filter = QComboBox()
        date_filter.addItems(["Last 30 Days", "Last 7 Days", "This Year"])
        date_filter.setStyleSheet(f"""
            QComboBox {{
                background: {c.bg_secondary};
                color: {c.text_primary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 500;
                min-width: 140px;
            }}
            QComboBox:hover {{
                border-color: {c.primary};
            }}
            QComboBox::drop-down {{
                border: none;
                padding-right: 10px;
            }}
            QComboBox QAbstractItemView {{
                background: {c.bg_secondary};
                color: {c.text_primary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                selection-background-color: {c.primary};
            }}
        """)
        top_row.addWidget(date_filter)

        # Export button
        export_btn = QPushButton("⬇  Export Report")
        export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        export_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: #5558e0;
            }}
        """)
        top_row.addWidget(export_btn)

        header_layout.addLayout(top_row)
        layout.addWidget(header)

        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background: {c.bg_primary};
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {c.primary};
                border-radius: 4px;
                min-height: 20px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
        """)

        content = QWidget()
        content.setStyleSheet(f".QWidget {{ background: {c.bg_primary}; }}")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(32, 24, 32, 32)
        content_layout.setSpacing(24)

        # Summary cards row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

        self._jobs_card = StatCard("Total Jobs Saved", "0", icon="📑", icon_color="#3b82f6", trend="+5%", trend_positive=True)
        cards_layout.addWidget(self._jobs_card)

        self._apps_card = StatCard("Applications Sent", "0", icon="📤", icon_color="#8b5cf6", trend="+12%", trend_positive=True)
        cards_layout.addWidget(self._apps_card)

        self._response_card = StatCard("Response Rate", "0%", icon="💬", icon_color="#f97316", trend="-2%", trend_positive=False)
        cards_layout.addWidget(self._response_card)

        self._interview_card = StatCard("Interview Rate", "0%", icon="🤝", icon_color="#22c55e", trend="0%", trend_positive=True)
        cards_layout.addWidget(self._interview_card)

        content_layout.addLayout(cards_layout)

        # Charts row
        charts_row = QHBoxLayout()
        charts_row.setSpacing(16)

        # Application Funnel Card
        funnel_card = QFrame()
        funnel_card.setMinimumHeight(340)
        funnel_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 12px;
            }}
        """)
        funnel_layout = QVBoxLayout(funnel_card)
        funnel_layout.setContentsMargins(24, 24, 24, 24)
        funnel_layout.setSpacing(16)

        funnel_header = QHBoxLayout()
        funnel_title_section = QVBoxLayout()
        funnel_title = QLabel("Application Funnel")
        funnel_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        funnel_title_section.addWidget(funnel_title)
        funnel_subtitle = QLabel("Conversion from applied to offer")
        funnel_subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        funnel_title_section.addWidget(funnel_subtitle)
        funnel_header.addLayout(funnel_title_section)
        funnel_header.addStretch()
        funnel_layout.addLayout(funnel_header)

        # Funnel bars container
        self._funnel_container = QWidget()
        self._funnel_layout = QVBoxLayout(self._funnel_container)
        self._funnel_layout.setContentsMargins(0, 0, 0, 0)
        self._funnel_layout.setSpacing(20)
        funnel_layout.addWidget(self._funnel_container, 1)

        charts_row.addWidget(funnel_card)

        # Jobs by Source Card
        source_card = QFrame()
        source_card.setMinimumHeight(340)
        source_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 12px;
            }}
        """)
        source_layout = QVBoxLayout(source_card)
        source_layout.setContentsMargins(24, 24, 24, 24)
        source_layout.setSpacing(16)

        source_header = QHBoxLayout()
        source_title_section = QVBoxLayout()
        source_title = QLabel("Jobs by Source")
        source_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        source_title_section.addWidget(source_title)
        source_subtitle = QLabel("Where you are finding opportunities")
        source_subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        source_title_section.addWidget(source_subtitle)
        source_header.addLayout(source_title_section)
        source_header.addStretch()
        source_layout.addLayout(source_header)

        self._source_chart = VerticalBarChart()
        source_layout.addWidget(self._source_chart, 1)

        charts_row.addWidget(source_card)

        content_layout.addLayout(charts_row)

        # Bottom row
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(16)

        # Salary Distribution Card (wider)
        salary_card = QFrame()
        salary_card.setMinimumHeight(280)
        salary_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 12px;
            }}
        """)
        salary_layout = QVBoxLayout(salary_card)
        salary_layout.setContentsMargins(24, 24, 24, 24)
        salary_layout.setSpacing(16)

        salary_header = QVBoxLayout()
        salary_title = QLabel("Salary Distribution")
        salary_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        salary_header.addWidget(salary_title)
        salary_subtitle = QLabel("Range of salaries for saved jobs (in USD)")
        salary_subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        salary_header.addWidget(salary_subtitle)
        salary_layout.addLayout(salary_header)

        self._salary_chart = SalaryHistogram()
        salary_layout.addWidget(self._salary_chart, 1)

        bottom_row.addWidget(salary_card, 2)

        # Top Skills Card
        skills_card = QFrame()
        skills_card.setMinimumHeight(280)
        skills_card.setStyleSheet(f"""
            .QFrame {{
                background: {c.bg_secondary};
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 12px;
            }}
        """)
        skills_layout = QVBoxLayout(skills_card)
        skills_layout.setContentsMargins(24, 24, 24, 24)
        skills_layout.setSpacing(16)

        skills_header = QVBoxLayout()
        skills_title = QLabel("Top Skills")
        skills_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 700;")
        skills_header.addWidget(skills_title)
        skills_subtitle = QLabel("Most frequent keywords in saved jobs")
        skills_subtitle.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        skills_header.addWidget(skills_subtitle)
        skills_layout.addLayout(skills_header)

        # Skills container with flow layout
        self._skills_container = QWidget()
        self._skills_flow = FlowLayout(self._skills_container)
        self._skills_flow.setSpacing(8)
        skills_layout.addWidget(self._skills_container, 1)

        bottom_row.addWidget(skills_card, 1)

        content_layout.addLayout(bottom_row)
        content_layout.addStretch()

        scroll.setWidget(content)
        layout.addWidget(scroll)

    def _refresh_data(self):
        """Refresh all charts with current data"""
        c = Theme.get_colors()

        jobs = self._data.get('jobs', [])
        applications = self._data.get('applications', [])

        # Summary cards
        self._jobs_card.set_value(str(len(jobs)))

        total_apps = len(applications)
        self._apps_card.set_value(str(total_apps))

        # Response rate
        responded = sum(1 for a in applications if a.get('status') in ['responded', 'reviewed', 'interview_scheduled', 'interviewed', 'offer_received', 'accepted', 'rejected'])
        response_rate = (responded / total_apps * 100) if total_apps > 0 else 0
        self._response_card.set_value(f"{response_rate:.0f}%")

        # Interview rate
        interviews = sum(1 for a in applications if 'interview' in a.get('status', '').lower())
        interview_rate = (interviews / total_apps * 100) if total_apps > 0 else 0
        self._interview_card.set_value(f"{interview_rate:.0f}%")

        # Application funnel
        self._update_funnel(applications)

        # Jobs by source
        source_counts = Counter(j.get('source', 'Unknown') for j in jobs)
        source_data = [(source, count) for source, count in source_counts.most_common(5)]
        self._source_chart.set_data(source_data)

        # Salary distribution
        self._update_salary_distribution(jobs)

        # Top skills
        self._update_skills(jobs)

    def _update_funnel(self, applications: List[Dict]):
        """Update funnel chart"""
        # Clear existing
        while self._funnel_layout.count():
            item = self._funnel_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        applied = sum(1 for a in applications if a.get('status') != 'draft')
        viewed = sum(1 for a in applications if a.get('status') in ['reviewed', 'interview_scheduled', 'interviewed', 'offer_received', 'accepted'])
        interview = sum(1 for a in applications if a.get('status') in ['interview_scheduled', 'interviewed', 'offer_received', 'accepted'])
        offer = sum(1 for a in applications if a.get('status') in ['offer_received', 'accepted'])

        max_val = max(applied, 1)

        stages = [
            ("Applied", applied, False),
            ("Viewed", viewed, False),
            ("Interview", interview, False),
            ("Offer", offer, True)
        ]

        for label, value, is_success in stages:
            bar = FunnelProgressBar(label, value, max_val, is_success=is_success)
            self._funnel_layout.addWidget(bar)

        self._funnel_layout.addStretch()

    def _update_salary_distribution(self, jobs: List[Dict]):
        """Update salary distribution histogram"""
        salary_ranges = {
            '<80k': 0,
            '90k': 0,
            '100k': 0,
            '110k': 0,
            '120k': 0,
            '140k': 0,
            '160k': 0,
            '180k+': 0
        }

        for j in jobs:
            salary = j.get('salary', {})
            if isinstance(salary, dict):
                min_sal = salary.get('min_amount', 0) or 0
            else:
                continue

            if not min_sal or salary.get('currency') != 'USD' or salary.get('period', 'year') not in ('year', 'yearly', 'annual'):
                continue
            if min_sal < 80000:
                salary_ranges['<80k'] += 1
            elif min_sal < 95000:
                salary_ranges['90k'] += 1
            elif min_sal < 105000:
                salary_ranges['100k'] += 1
            elif min_sal < 115000:
                salary_ranges['110k'] += 1
            elif min_sal < 130000:
                salary_ranges['120k'] += 1
            elif min_sal < 150000:
                salary_ranges['140k'] += 1
            elif min_sal < 170000:
                salary_ranges['160k'] += 1
            else:
                salary_ranges['180k+'] += 1

        salary_data = [(label, count) for label, count in salary_ranges.items()]
        self._salary_chart.set_data(salary_data)

    def _update_skills(self, jobs: List[Dict]):
        """Update skills cloud"""
        # Clear existing
        for i in reversed(range(self._skills_flow.count())):
            item = self._skills_flow.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()

        # Extract skills from jobs
        skill_counts = Counter()
        for j in jobs:
            skills = j.get('requirements', {}).get('skills_required', j.get('skills', []))
            if isinstance(skills, list):
                for skill in skills:
                    if isinstance(skill, str):
                        skill_counts[skill] += 1

        # Add skill tags
        for i, (skill, count) in enumerate(skill_counts.most_common(10)):
            tag = SkillTag(skill, count, is_top=(i == 0))
            self._skills_flow.addWidget(tag)

    def set_data(self, data: Dict[str, Any]):
        """Set analytics data"""
        self._data = data
        self._refresh_data()

    def get_data(self) -> Dict[str, Any]:
        """Get current data"""
        return self._data.copy()


class FlowLayout(QHBoxLayout):
    """Qt-owned layout items; safe to refresh repeatedly."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(8)
