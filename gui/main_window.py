#!/usr/bin/env python3
"""
Job Hunter Bot - Enhanced Main Window

Complete desktop application with:
- Sidebar navigation
- Advanced job search
- Job details panel
- Application tracking
- Analytics dashboard
- CV optimization
- System tray integration
"""

import sys
import logging
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSplitter, QStackedWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QStatusBar, QToolBar, QMessageBox,
    QSystemTrayIcon, QMenu, QProgressBar, QFrame, QTextEdit, QInputDialog, QGridLayout, QScrollArea, QSizePolicy, QFileDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSettings, QObject, QSize
from PyQt6.QtGui import QAction, QIcon, QCloseEvent
from core.utils import telegram_notifier
from datetime import datetime
from core.ingest.autosearch_plan import AutoSearchPlan
from core.ingest.extension_server import ExtensionServer
from core.ingest.external_jobs import to_jobs
from core.scrapers.browser_sources import clean_url
from core.ingest.email_alerts import EmailAlertReader
from core.utils.inbox_store import InboxStore
from core.utils.blocklist import Blocklist, company_name
from core.utils.dedupe import dedupe
from core.utils import weekly_report
from core.utils.source_status import short_status
from core.utils.learning import LearnedPreferences
from core.utils.search_history import SearchHistory
from core.utils.job_matcher import Matcher, MatchProfile, _age_days
from core.utils.saved_searches import SavedSearchStore, SeenStore, scheduled_sources
from gui.widgets.flow_layout import FlowLayout
from gui.widgets.inbox_page import InboxPage
from gui.widgets.brand_widgets import PageHeader, IconChip, HeroCard, OrbitHero, GirihBackground, fade_in, section_label
from gui.styles import icons
from gui.widgets.results_view import JobTableWidget, ResultsView, ResultsWindow
from typing import Optional, List, Dict, Any

# GUI imports
from gui.widgets.sidebar import Sidebar
from gui.widgets.advanced_search_widget import AdvancedSearchWidget
from gui.widgets.job_details_panel import JobDetailsPanel
from gui.widgets.analytics_dashboard import AnalyticsDashboard
from gui.widgets.base_widgets import LoadingSpinner, StatusIndicator
from gui.dialogs.settings_dialog import SettingsDialog
from gui.dialogs.profile_wizard import ProfileWizard
from gui.dialogs.cv_optimizer_dialog import CVOptimizerDialog
from gui.dialogs.application_tracker_dialog import ApplicationTrackerDialog
from core.utils.links import posting_url
from core.utils.digest import (apply_by_date, apply_reminders, format_digest, is_due, load_last_sent,
                               save_last_sent)
from gui.dialogs.export_dialog import ExportDialog
from gui.styles.theme import Theme, StyleSheets, get_full_stylesheet
from gui.styles.stitch import S, Colors, Spacing, Radius, FontSize, FontWeight, get_stitch_stylesheet


class _IngestBridge(QObject):
    """Carries jobs from the extension server thread to the UI thread."""
    jobs_received = pyqtSignal(list, str, str, dict)
    event_received = pyqtSignal(dict)


class SearchWorker(QThread):
    """Background worker for job searching"""

    progress = pyqtSignal(int, str)
    job_found = pyqtSignal(dict)
    completed = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, query: Dict, scrapers: List[str], db_manager=None):
        super().__init__()
        self._query = query
        self._scrapers = scrapers
        self._db_manager = db_manager
        self._running = True
        self.errors = []
        self.hidden_location = 0      # results dropped because they aren't in the requested place

    def run(self):
        """Run the search"""
        all_jobs = []
        seen_urls = set()
        total_scrapers = len(self._scrapers)

        try:
            for i, scraper_name in enumerate(self._scrapers):
                if not self._running:
                    break

                progress = int((i / total_scrapers) * 100)
                self.progress.emit(progress, f"Searching {scraper_name}...")

                try:
                    jobs = self._search_with_scraper(scraper_name)
                    for job in jobs:
                        if not self._running:
                            break
                        url = job.get('url')
                        if url in seen_urls:
                            continue
                        seen_urls.add(url)
                        self.job_found.emit(job)
                        all_jobs.append(job)
                except Exception as e:
                    logging.error(f"Error with {scraper_name}: {e}")
                    self.errors.append(f"{scraper_name}: {e}")
                    self.error.emit(self.errors[-1])

            self.progress.emit(100, "Search complete!")
            self.completed.emit(all_jobs)

        except Exception as e:
            self.error.emit(str(e))
        finally:
            from core.browser.session import BrowserSession
            BrowserSession.close_all()   # close the shared Chrome if browser sources were used

    def _search_with_scraper(self, scraper_name: str) -> List[Dict]:
        from core.scrapers.scraper_manager import ScraperManager
        from core.utils.job_filters import matches, location_rejects
        manager = ScraperManager(self._db_manager)
        scraper = None
        try:
            normalized = scraper_name.lower().replace('_', '').replace('-', '')
            name = next((n for n in manager.scraper_configs if n.lower().replace('_', '').replace('-', '') == normalized), None)
            if name is None:
                raise ValueError(f"Unsupported provider: {scraper_name}")
            config = manager.scraper_configs[name]
            config.config_params.update({'timeout': 15, 'max_retries': 1})
            scraper = manager._create_scraper_instance(name, config)
            if scraper is None:
                raise ValueError(f"Provider unavailable: {name}")
            keywords = self._query.get('keywords', '')
            if name not in ('kariyerSession', 'yenibirisSession', 'secretcvSession', 'bionlukSession'):
                from core.utils.role_catalog import english_for
                translated = english_for(keywords)        # Turkish search -> English for non-Turkish boards
                if translated:
                    keywords = translated
            jobs = scraper.scrape_jobs(keywords, self._query.get('location', ''), limit=25)
            if name in ('ArcDev', 'Freelancer'):   # these return unrelated listings for terms they don't understand
                from core.scrapers.api_sources import keywords_match
                jobs = [j for j in jobs if keywords_match(keywords, j.title, j.description)]
            result = []
            seen = set()
            for job in jobs:
                if not self._running:
                    break
                if job.url in seen:
                    continue
                if location_rejects(job, self._query):
                    self.hidden_location += 1
                    continue
                if not matches(job, self._query):
                    continue
                seen.add(job.url)
                if self._db_manager:
                    job.id = self._db_manager.save_job(job)
                result.append(job.to_dict())
            if not result and scraper.stats.get('errors'):
                self.errors.append(f"{name}: no live results ({scraper.stats['errors'][-1]})")
                self.error.emit(self.errors[-1])
            return result
        finally:
            if scraper:
                scraper.close()
            manager.close()

    def stop(self):
        """Stop the search"""
        self._running = False


class MainWindow(QMainWindow):
    """Enhanced main window with complete job hunting features"""

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger(__name__)

        # Data
        self._jobs = []
        self._applications = []
        self._user_profile = {}
        self._settings = {}
        self._search_worker = None
        self._followup_entries = []
        self._saved_store = SavedSearchStore()
        self._seen_store = SeenStore()
        self._new_urls = set()
        self._alert_worker = None
        self._alert_search = None
        self._match_profile = MatchProfile.load()
        self._matcher = None
        self._score_cache = {}
        self._inbox_store = InboxStore()
        self._blocklist = Blocklist()
        from gui.widgets.results_view import JobTableWidget
        JobTableWidget.shared_blocklist = self._blocklist
        self._history = SearchHistory()
        self._ingest = _IngestBridge()
        self._extension_server = None
        self._email_busy = False
        self._auto_pending = []
        self._auto_timer = None
        self._current_search_id = None
        self._inbox_refresh_pending = False
        self._tasks = set()
        self._mobile_companion = None

        # Backend
        self.db_manager = None
        self.cv_optimizer = None
        self.job_evaluator = None
        self.pipeline_manager = None
        self.followup_tracker = None
        self.interview_prep = None
        self.pattern_analyzer = None

        # UI setup
        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._setup_status_bar()
        self._setup_system_tray()

        # Initialize backend
        self._init_backend()

        # Load saved state
        self._load_state()
        self._start_alert_scheduler()
        QTimer.singleShot(200, self._animate_dashboard)
        QTimer.singleShot(350, self._play_pattern_intro)
        self._schedule_inbox_refresh()
        self._backfill_history()
        self._refresh_search_options()
        self._start_extension_server()
        self._start_email_timer()
        self._start_digest_timer()
        self._update_stats()
        self._refresh_analytics()

    @staticmethod
    def _scrollable(page: QWidget) -> QScrollArea:
        """Wrap a page so it scrolls instead of squashing/overlapping on small screens"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setWidget(page)
        return scroll

    def _setup_ui(self):
        """Setup the main UI"""
        self.setWindowTitle("Job Hunter Bot - AI-Powered Career Assistant")
        self.setGeometry(100, 100, 1400, 900)
        self.setMinimumSize(1100, 720)

        # Apply global stylesheet
        self.setStyleSheet(get_full_stylesheet())

        c = Theme.get_colors()

        # Central widget with modern background
        central_widget = QWidget()
        central_widget.setObjectName("central_root")
        central_widget.setStyleSheet(f"QWidget#central_root {{ background-color: {c.bg_primary}; }}")
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self._sidebar = Sidebar(
            user_data=self._user_profile,
            stats={'jobs': 0, 'applications': 0, 'interviews': 0, 'bookmarks': 0}
        )
        self._sidebar.navigation_changed.connect(self._on_navigation_changed)
        self._sidebar.profile_clicked.connect(self._open_profile_wizard)
        self._sidebar.settings_clicked.connect(self._open_settings)
        self._sidebar.logout_clicked.connect(self._on_logout)
        main_layout.addWidget(self._sidebar)
        settings_store = QSettings("JobHunterBot", "MainWindow")
        self._sidebar.collapsed_changed.connect(lambda c: QSettings("JobHunterBot", "MainWindow").setValue("sidebar_collapsed", c))
        if settings_store.value("sidebar_collapsed", False, type=bool):
            self._sidebar.set_collapsed(True, animate=False)
        from PyQt6.QtGui import QKeySequence, QShortcut
        QShortcut(QKeySequence("Ctrl+B"), self, activated=self._toggle_sidebar)

        # Content area with improved spacing
        content_widget = GirihBackground()                 # faint Girih pattern (same motif as paksofts.com)
        content_widget.setObjectName("content_root")
        self._content_bg = content_widget
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(20)

        # Stacked widget for different views
        self._stack = QStackedWidget()

        # Dashboard view
        dashboard_page = self._create_dashboard_page()
        self._stack.addWidget(self._scrollable(dashboard_page))

        # Jobs view
        jobs_page = self._create_jobs_page()
        self._stack.addWidget(self._scrollable(jobs_page))

        # Applications view
        applications_page = self._create_applications_page()
        self._stack.addWidget(self._scrollable(applications_page))

        # Analytics view
        analytics_page = self._create_analytics_page()
        self._stack.addWidget(analytics_page)

        # CV Optimizer view
        cv_page = self._create_cv_page()
        self._stack.addWidget(self._scrollable(cv_page))

        # Pipeline view (index 5)
        pipeline_page = self._create_pipeline_page()
        self._stack.addWidget(self._scrollable(pipeline_page))

        # Interview Prep view (index 6)
        interview_page = self._create_interview_page()
        self._stack.addWidget(self._scrollable(interview_page))

        # Follow-ups view (index 7)
        followups_page = self._create_followups_page()
        self._stack.addWidget(self._scrollable(followups_page))

        # Review Inbox view (index 8)
        self._inbox = InboxPage()
        self._inbox.set_min_score(self._match_profile.min_score)
        self._inbox.approve_requested.connect(self._inbox_approve)
        self._inbox.skip_requested.connect(self._inbox_skip)
        self._inbox.save_requested.connect(self._inbox_save)
        self._inbox.open_requested.connect(self._inbox_open)
        self._inbox.prepare_cv_requested.connect(self._on_optimize_cv_for_job)
        self._inbox.cover_letter_requested.connect(self._open_application_kit)
        self._inbox.undo_requested.connect(self._inbox_undo)
        self._inbox.settings_requested.connect(self._open_match_settings)
        self._inbox.min_score_changed.connect(self._inbox_min_changed)
        self._stack.addWidget(self._scrollable(self._inbox))

        content_layout.addWidget(self._stack)
        main_layout.addWidget(content_widget, 1)

        # Set initial view to Dashboard (Stitch design)
        self._stack.setCurrentIndex(0)  # Dashboard view

    def _create_dashboard_page(self) -> QWidget:
        """Create dashboard page - Stitch Design"""
        from datetime import datetime

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(24)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Hero: overline + light display heading on the left, the services-page orbit animation on the right
        hour = datetime.now().hour
        greeting_text = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
        user_name = self._user_profile.get('name', 'there')

        hero = HeroCard()
        self._dash_hero = hero
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(40, 34, 24, 34)
        hero_layout.setSpacing(24)

        hero_left = QVBoxLayout()
        hero_left.setSpacing(14)
        self._dash_header = PageHeader(
            f"Dashboard  \u00b7  {datetime.now().strftime('%A, %B %d')}",
            f"{greeting_text},", accent=f"{user_name}.",
            subtitle="Your job search on autopilot: new matches ranked, alerts on Telegram, one decision at a time.")
        hero_left.addWidget(self._dash_header)
        self._hero_status = QLabel("")
        self._hero_status.setStyleSheet(f"color: {c.primary}; font-size: 14px; font-weight: 600; background: transparent;")
        hero_left.addWidget(self._hero_status)
        hero_buttons = QHBoxLayout()
        hero_buttons.setSpacing(12)
        review_btn = QPushButton("  Review Inbox")
        review_btn.setIcon(icons.icon("InboxArrowDown", "#ffffff", 18, 1.7))
        review_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        review_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        review_btn.clicked.connect(lambda: self._on_navigation_changed('inbox'))
        search_btn = QPushButton("  Start Search")
        search_btn.setIcon(icons.icon("MagnifyingGlass", c.text_primary, 18, 1.7))
        search_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        search_btn.clicked.connect(lambda: self._on_navigation_changed('jobs'))
        hero_buttons.addWidget(review_btn)
        hero_buttons.addWidget(search_btn)
        hero_buttons.addStretch()
        hero_left.addLayout(hero_buttons)
        hero_left.addStretch()
        hero_layout.addLayout(hero_left, 5)
        hero_layout.addWidget(OrbitHero(), 4)
        hero.setMinimumHeight(340)
        layout.addWidget(hero)

        layout.addWidget(section_label("Quick actions"))

        # Action cards data (Heroicons, as on the services pages)
        action_cards = [
            {'hero': 'MagnifyingGlass', 'title': 'Start Search', 'desc': 'Find your next opportunity',
             'color': c.primary, 'action': lambda: self._on_navigation_changed('jobs')},
            {'hero': 'Sparkles', 'title': 'Optimize CV', 'desc': 'AI-powered resume help',
             'color': c.accent, 'action': self._open_cv_optimizer},
            {'hero': 'Briefcase', 'title': 'Track Apps', 'desc': 'Monitor applications',
             'color': c.info, 'action': self._open_application_tracker},
            {'hero': 'ChartPie', 'title': 'Analytics', 'desc': 'View your insights',
             'color': c.warning, 'action': lambda: self._on_navigation_changed('analytics')},
            {'hero': 'ArrowPath', 'title': 'Pipeline', 'desc': 'Batch process job URLs',
             'color': c.primary_hover, 'action': lambda: self._on_navigation_changed('pipeline')},
            {'hero': 'AcademicCap', 'title': 'Interview Prep', 'desc': 'STAR stories & company intel',
             'color': c.text_secondary, 'action': lambda: self._on_navigation_changed('interview')},
        ]

        actions_grid = QGridLayout()
        actions_grid.setSpacing(16)
        for _col in range(3):
            actions_grid.setColumnStretch(_col, 1)


        self._dash_cards = []
        for _idx, card_data in enumerate(action_cards):
            card = self._create_action_card(
                card_data['hero'],
                card_data['title'],
                card_data['desc'],
                card_data['color'],
                card_data['action']
            )
            actions_grid.addWidget(card, _idx // 3, _idx % 3)
            self._dash_cards.append(card)

        layout.addLayout(actions_grid)

        # Main content area - two columns
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        # Left column - Recent Activity
        left_column = QWidget()
        left_column.setStyleSheet("background: transparent;")
        left_layout = QVBoxLayout(left_column)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(16)

        left_layout.addWidget(section_label("Recent activity"))

        # Activity card
        activity_card = QFrame()
        activity_card.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)
        activity_card_layout = QVBoxLayout(activity_card)
        activity_card_layout.setContentsMargins(20, 20, 20, 20)
        activity_card_layout.setSpacing(12)

        # Activity items (placeholder - will be populated dynamically)
        self._activity_container = QVBoxLayout()
        self._activity_container.setSpacing(8)

        activity_card_layout.addLayout(self._activity_container)

        # View all button
        view_all_btn = QPushButton("View All Activity →")
        view_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        view_all_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {c.primary};
                font-size: 13px;
                font-weight: 600;
                padding: 8px 0;
                text-align: left;
            }}
            QPushButton:hover {{
                color: {c.primary_hover};
            }}
        """)
        view_all_btn.clicked.connect(self._open_activity_dialog)
        activity_card_layout.addWidget(view_all_btn)

        left_layout.addWidget(activity_card)
        left_layout.addStretch()
        content_layout.addWidget(left_column, 1)

        # Right column - Job Market Insights
        right_column = QWidget()
        right_column.setStyleSheet("background: transparent;")
        right_layout = QVBoxLayout(right_column)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(16)

        right_layout.addWidget(section_label("Job market insights"))

        # Insights card
        insights_card = QFrame()
        insights_card.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)
        insights_card_layout = QVBoxLayout(insights_card)
        insights_card_layout.setContentsMargins(20, 20, 20, 20)
        insights_card_layout.setSpacing(16)

        # Trending skills
        trending_label = QLabel("Top Skills in Demand")
        trending_label.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 14px;
            font-weight: 600;
        """)
        insights_card_layout.addWidget(trending_label)

        # Skills tags
        skills_container = QWidget()
        skills_container.setStyleSheet("background: transparent;")
        skills_layout = FlowLayout(skills_container, 0, 8, 8)

        trending_skills = ['Python', 'React', 'AWS', 'Machine Learning', 'TypeScript']
        for skill in trending_skills:
            skill_tag = QLabel(skill)
            skill_tag.setStyleSheet(f"""
                background-color: rgba(14, 124, 123, 0.15);
                color: {c.primary};
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
            """)
            skill_tag.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            skills_layout.addWidget(skill_tag)

        insights_card_layout.addWidget(skills_container)

        # Stats preview
        stats_divider = QFrame()
        stats_divider.setFrameShape(QFrame.Shape.HLine)
        stats_divider.setStyleSheet(f"background-color: {c.border_light};")
        stats_divider.setFixedHeight(1)
        insights_card_layout.addWidget(stats_divider)

        stats_label = QLabel("Your Progress")
        stats_label.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 14px;
            font-weight: 600;
        """)
        insights_card_layout.addWidget(stats_label)

        # Mini stats row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(24)

        stat_items = [
            (str(len(self._jobs)), 'Jobs Found', c.info),
            (str(len(self._applications)), 'Applied', c.success),
            ('0', 'Interviews', c.warning),
        ]

        for value, label, color in stat_items:
            stat_widget = QWidget()
            stat_widget.setStyleSheet("background: transparent;")
            stat_layout = QVBoxLayout(stat_widget)
            stat_layout.setContentsMargins(0, 0, 0, 0)
            stat_layout.setSpacing(4)

            value_label = QLabel(value)
            value_label.setStyleSheet(f"""
                color: {c.text_primary};
                font-size: 24px;
                font-weight: 700;
            """)
            stat_layout.addWidget(value_label)

            name_label = QLabel(label)
            name_label.setStyleSheet(f"""
                color: {c.text_muted};
                font-size: 12px;
            """)
            stat_layout.addWidget(name_label)

            stats_row.addWidget(stat_widget)

        stats_row.addStretch()
        insights_card_layout.addLayout(stats_row)

        right_layout.addWidget(insights_card)
        right_layout.addStretch()
        content_layout.addWidget(right_column, 1)

        layout.addLayout(content_layout, 1)

        # Mini analytics (keep for compatibility)
        self._dashboard_analytics = AnalyticsDashboard(
            data={'jobs': self._jobs, 'applications': self._applications}
        )
        self._dashboard_analytics.setVisible(False)  # Hidden by default

        return page

    def _create_action_card(self, icon_name: str, title: str, desc: str, color: str, action) -> QFrame:
        """Quick action card: tinted Heroicon chip, title, description (hairline border, turquoise on hover)"""
        c = Theme.get_colors()
        card = QFrame()
        card.setObjectName("action_card_item")
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setStyleSheet(f"""
            QFrame#action_card_item {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
            QFrame#action_card_item:hover {{
                border-color: {color};
                background-color: {c.card_hover};
            }}
        """)
        card.setMinimumHeight(132)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(10)

        layout.addWidget(IconChip(icon_name, color, 44, 22), alignment=Qt.AlignmentFlag.AlignLeft)
        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.text_primary}; background: transparent; border: none;")
        layout.addWidget(title_label)
        desc_label = QLabel(desc)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(f"font-size: 13px; color: {c.text_secondary}; background: transparent; border: none;")
        layout.addWidget(desc_label)
        layout.addStretch()
        card.mousePressEvent = lambda e: action()
        return card

    def _create_activity_item(self, icon: str, title: str, desc: str, time: str, color: str) -> QWidget:
        """Create an activity timeline item"""
        c = Theme.get_colors()

        item = QWidget()
        item.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(item)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(12)

        # Icon with colored background
        icon_container = QLabel(icon)
        icon_container.setFixedSize(36, 36)
        icon_container.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_container.setStyleSheet(f"""
            background-color: {color}20;
            color: {color};
            border-radius: 8px;
            font-size: 16px;
        """)
        layout.addWidget(icon_container)

        # Content
        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent;")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 13px;
            font-weight: 600;
            background: transparent;
        """)
        content_layout.addWidget(title_label)

        desc_label = QLabel(desc)
        desc_label.setStyleSheet(f"""
            color: {c.text_secondary};
            font-size: 12px;
            background: transparent;
        """)
        content_layout.addWidget(desc_label)

        layout.addWidget(content_widget, 1)

        # Time
        time_label = QLabel(time)
        time_label.setStyleSheet(f"""
            color: {c.text_muted};
            font-size: 11px;
            background: transparent;
        """)
        layout.addWidget(time_label)

        return item

    def _create_jobs_page(self) -> QWidget:
        """Create jobs search page - Stitch Design"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header with title and search status
        header_layout = QHBoxLayout()
        header_layout.setSpacing(16)

        page_title = PageHeader("Search", "Job Search")
        header_layout.addWidget(page_title)

        header_layout.addStretch()

        connect_btn = QPushButton("  Connect Accounts")
        connect_btn.setIcon(icons.icon("Link", "#ffffff", 18, 1.7))
        connect_btn.setIconSize(QSize(18, 18))
        connect_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        connect_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary}; color: white; border: none; border-radius: 8px;
                padding: 8px 14px; font-size: 13px; font-weight: 600;
            }}
            QPushButton:hover {{ background: {c.primary_hover}; }}
        """)
        connect_btn.clicked.connect(self._open_connect_accounts)
        header_layout.addWidget(connect_btn)

        header_secondary_css = f"""
            QPushButton {{
                background: transparent; color: {c.text_primary}; border: 1px solid {c.border_medium};
                border-radius: 8px; padding: 8px 14px; font-size: 13px; font-weight: 600;
            }}
            QPushButton:hover {{ border-color: {c.primary}; color: {c.primary}; }}
        """
        save_search_btn = QPushButton("  Save search")
        save_search_btn.setIcon(icons.icon("Star", Theme.get_colors().text_primary, 18, 1.7))
        save_search_btn.setIconSize(QSize(18, 18))
        save_search_btn.setToolTip("Run this search automatically and alert me about new jobs")
        save_search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_search_btn.setStyleSheet(header_secondary_css)
        save_search_btn.clicked.connect(self._save_current_search)
        header_layout.addWidget(save_search_btn)
        self._saved_btn = QPushButton("")
        self._saved_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._saved_btn.setStyleSheet(header_secondary_css)
        self._saved_btn.clicked.connect(self._open_saved_searches)
        header_layout.addWidget(self._saved_btn)
        self._update_saved_button()

        # Results count badge
        self._jobs_count_label = QLabel("0 jobs found")
        self._jobs_count_label.setStyleSheet(f"""
            color: {c.text_secondary};
            font-size: 14px;
            padding: 6px 12px;
            background-color: {c.bg_secondary};
            border-radius: 8px;
            border: 1px solid {c.border_light};
        """)
        header_layout.addWidget(self._jobs_count_label)

        self._loading_spinner = LoadingSpinner(size=20)
        self._loading_spinner.stop()
        header_layout.addWidget(self._loading_spinner)

        layout.addLayout(header_layout)

        # Search bar - Stitch style compact search
        self._search_widget = AdvancedSearchWidget(expanded=False)
        self._jobs_header_layout = header_layout
        self._search_widget.search_requested.connect(self._start_search)
        layout.addWidget(self._search_widget)

        # Split view for jobs list and details
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: transparent;
                width: 16px;
            }}
        """)

        # Jobs list container - Stitch style
        list_container = QFrame()
        list_container.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)
        list_layout = QVBoxLayout(list_container)
        list_layout.setContentsMargins(16, 16, 16, 16)
        list_layout.setSpacing(12)

        # List header with filters
        list_header = QHBoxLayout()
        list_header.setSpacing(8)

        list_title = QLabel("Results")
        list_title.setStyleSheet(f"""
            font-weight: 600;
            font-size: 14px;
            color: {c.text_primary};
        """)
        list_header.addWidget(list_title)

        list_header.addStretch()

        # Evaluate selected job button
        evaluate_btn = QPushButton("  Evaluate Job")
        evaluate_btn.setIcon(icons.icon("Sparkles", Theme.get_colors().text_secondary, 18, 1.7))
        evaluate_btn.setIconSize(QSize(18, 18))
        evaluate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        evaluate_btn.setToolTip("Score selected job using A-F+G evaluation engine")
        evaluate_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {c.border_light};
                border-radius: 6px;
                padding: 6px 12px;
                color: {c.text_secondary};
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {c.bg_hover};
                border-color: {c.primary};
                color: {c.primary};
            }}
        """)
        evaluate_btn.clicked.connect(self._evaluate_selected_job)
        list_header.addWidget(evaluate_btn)

        # ATS API Scan button
        ats_btn = QPushButton("  ATS Scan")
        ats_btn.setIcon(icons.icon("ArrowPath", Theme.get_colors().text_secondary, 18, 1.7))
        ats_btn.setIconSize(QSize(18, 18))
        ats_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ats_btn.setToolTip("Scan ATS platforms (Greenhouse, Lever, Ashby) without browser")
        ats_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {c.border_light};
                border-radius: 6px;
                padding: 6px 12px;
                color: {c.text_secondary};
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {c.bg_hover};
                border-color: {c.warning};
                color: {c.warning};
            }}
        """)
        ats_btn.clicked.connect(self._run_ats_scan)
        list_header.addWidget(ats_btn)

        header_btn_css = f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {c.border_light};
                border-radius: 6px;
                padding: 6px 10px;
                color: {c.text_secondary};
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {c.bg_hover};
                border-color: {c.primary};
                color: {c.primary};
            }}
        """
        popout_btn = QPushButton("  Open in window")
        popout_btn.setIcon(icons.icon("RectangleStack", Theme.get_colors().text_secondary, 18, 1.7))
        popout_btn.setIconSize(QSize(18, 18))
        popout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        popout_btn.setToolTip("Open the results in a separate window")
        popout_btn.setStyleSheet(header_btn_css)
        popout_btn.clicked.connect(self._open_results_window)
        list_header.addWidget(popout_btn)

        self._expand_btn = QPushButton("  Expand")
        self._expand_btn.setIcon(icons.icon("ArrowsPointingOut", Theme.get_colors().text_secondary, 18, 1.7))
        self._expand_btn.setIconSize(QSize(18, 18))
        self._expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._expand_btn.setToolTip("Hide the search form so the results fill the page")
        self._expand_btn.setStyleSheet(header_btn_css)
        self._expand_btn.clicked.connect(self._toggle_results_expanded)
        list_header.addWidget(self._expand_btn)

        list_layout.addLayout(list_header)

        # Interactive results: filter box, source/type/remote filters, sort, live count
        self._jobs_table = ResultsView()
        self._jobs_table.job_selected.connect(self._on_job_selected)
        self._jobs_table.job_double_clicked.connect(self._on_job_double_clicked)
        list_layout.addWidget(self._jobs_table)

        self._results_splitter = splitter
        splitter.addWidget(list_container)

        # Job details panel - Stitch style
        details_container = QFrame()
        details_container.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)

        self._job_details = JobDetailsPanel()
        self._job_details.apply_clicked.connect(self._on_apply_job)
        self._job_details.bookmark_clicked.connect(self._on_bookmark_job)
        self._job_details.optimize_cv_clicked.connect(self._on_optimize_cv_for_job)
        self._job_details.cover_letter_clicked.connect(self._open_application_kit)

        details_layout = QVBoxLayout(details_container)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.addWidget(self._job_details)

        splitter.addWidget(details_container)

        # Set splitter sizes (40% list, 60% details)
        splitter.setChildrenCollapsible(False)
        list_container.setMinimumWidth(400)
        list_container.setMinimumHeight(600)
        details_container.setMinimumWidth(340)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([700, 380])

        layout.addWidget(splitter, 1)

        return page

    def _create_applications_page(self):
        """Applications page: header + status board (one column per status)"""
        c = Theme.get_colors()
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        header = QHBoxLayout()
        header.setSpacing(16)
        title = PageHeader("Track", "Applications")
        header.addWidget(title)
        header.addStretch()
        manage_btn = QPushButton("Manage Applications")
        manage_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manage_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary}; color: white; border: none;
                border-radius: 10px; padding: 10px 20px; font-weight: 600; font-size: 13px;
            }}
            QPushButton:hover {{ background: {c.primary_hover}; }}
        """)
        manage_btn.clicked.connect(self._open_application_tracker)
        header.addWidget(manage_btn)
        layout.addLayout(header)

        # Board lives in a horizontally scrollable area so columns never overlap
        board_host = QWidget()
        self._application_board = QHBoxLayout(board_host)
        self._application_board.setContentsMargins(0, 0, 0, 0)
        self._application_board.setSpacing(16)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setWidget(board_host)
        layout.addWidget(scroll, 1)
        return page

    def _refresh_application_board(self):
        c = Theme.get_colors()
        while self._application_board.count():
            item = self._application_board.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        groups = {}
        for application in self._applications:
            groups.setdefault(application.get('status', 'draft'), []).append(application)

        if not groups:
            empty = QFrame()
            empty.setStyleSheet(f"""
                .QFrame {{ background-color: {c.bg_secondary};
                    border: 1px dashed {c.border_light}; border-radius: 16px; }}
            """)
            box = QVBoxLayout(empty)
            box.setContentsMargins(24, 48, 24, 48)
            msg = QLabel("No applications yet")
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            msg.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.text_primary};")
            hint = QLabel("Add one with \"Manage Applications\" to start tracking.")
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint.setStyleSheet(f"font-size: 13px; color: {c.text_muted};")
            box.addWidget(msg)
            box.addWidget(hint)
            self._application_board.addWidget(empty, 1)
            return

        for status, applications in groups.items():
            frame = QFrame()
            frame.setMinimumWidth(240)
            frame.setStyleSheet(f"""
                .QFrame {{ background-color: {c.bg_secondary};
                    border: 1px solid {c.border_light}; border-radius: 12px; }}
            """)
            column = QVBoxLayout(frame)
            column.setContentsMargins(14, 14, 14, 14)
            column.setSpacing(10)
            heading = QLabel(f"{status.replace('_', ' ').title()} ({len(applications)})")
            heading.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {c.text_primary};")
            column.addWidget(heading)
            for application in applications:
                button = QPushButton(
                    f"{application.get('job_title', 'Untitled')}\n{application.get('company', '')}")
                button.setCursor(Qt.CursorShape.PointingHandCursor)
                button.setStyleSheet(f"""
                    QPushButton {{ text-align: left; padding: 10px 12px;
                        background: {c.bg_tertiary}; color: {c.text_primary};
                        border: 1px solid {c.border_light}; border-radius: 8px; font-size: 13px; }}
                    QPushButton:hover {{ background: {c.bg_hover}; }}
                """)
                button.clicked.connect(self._open_application_tracker)
                column.addWidget(button)
            column.addStretch()
            self._application_board.addWidget(frame, 1)

    def _create_kanban_column(self, name: str, color: str, count: int) -> QFrame:
        """Create a Kanban column preview"""
        c = Theme.get_colors()

        col = QFrame()
        col.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_primary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)
        col.setMinimumHeight(200)

        layout = QVBoxLayout(col)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Header
        header = QHBoxLayout()

        title = QLabel(name)
        title.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 14px;
            font-weight: 600;
        """)
        header.addWidget(title)

        header.addStretch()

        count_badge = QLabel(str(count))
        count_badge.setStyleSheet(f"""
            background-color: {color}20;
            color: {color};
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 12px;
            font-weight: 600;
        """)
        header.addWidget(count_badge)

        layout.addLayout(header)

        # Placeholder for cards
        placeholder = QLabel("Drop applications here" if count == 0 else "")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setStyleSheet(f"""
            color: {c.text_muted};
            font-size: 12px;
            padding: 20px;
        """)
        layout.addWidget(placeholder)

        layout.addStretch()

        return col

    def _create_analytics_page(self) -> QWidget:
        """Create analytics page"""
        self._analytics_dashboard = AnalyticsDashboard(
            data={'jobs': self._jobs, 'applications': self._applications}
        )
        return self._analytics_dashboard

    def _create_cv_page(self) -> QWidget:
        """Create CV optimizer page - Stitch Design Teaser"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(24)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        header_layout = QHBoxLayout()
        title = PageHeader("AI tools", "AI CV Optimizer")
        header_layout.addWidget(title)

        # Pro badge
        pro_badge = QLabel("✦ AI-Powered")
        pro_badge.setStyleSheet(f"""
            background-color: rgba(196, 87, 46, 0.15);
            color: {c.accent};
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 600;
        """)
        header_layout.addWidget(pro_badge)

        header_layout.addStretch()

        open_btn = QPushButton("Launch Optimizer →")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        open_btn.clicked.connect(self._open_cv_optimizer)
        header_layout.addWidget(open_btn)

        layout.addLayout(header_layout)

        # Main content - two column layout
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        # Left column - Feature showcase
        left_col = QFrame()
        left_col.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)
        left_layout = QVBoxLayout(left_col)
        left_layout.setContentsMargins(24, 24, 24, 24)
        left_layout.setSpacing(20)

        # Feature header
        feature_header = QLabel("Supercharge Your Applications")
        feature_header.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 18px;
            font-weight: 600;
        """)
        left_layout.addWidget(feature_header)

        desc = QLabel("Our AI analyzes job descriptions and tailors your CV to highlight "
                     "the most relevant skills and experience.")
        desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        desc.setWordWrap(True)
        left_layout.addWidget(desc)

        # Features list with icons
        features = [
            ('✓', 'Keyword Optimization', 'Match your CV to job requirements', c.success),
            ('✓', 'ATS-Friendly Format', 'Use readable, structured CV text', c.success),
            ('✓', 'Cover Letter Generator', 'Personalized letters for each role', c.success),
            ('✓', 'Skills Gap Analysis', 'Identify areas for improvement', c.success),
        ]

        for icon, title, desc, color in features:
            feature_item = QWidget()
            feature_item.setStyleSheet("background: transparent;")
            feature_layout = QHBoxLayout(feature_item)
            feature_layout.setContentsMargins(0, 8, 0, 8)
            feature_layout.setSpacing(12)

            icon_label = QLabel(icon)
            icon_label.setFixedSize(24, 24)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_label.setStyleSheet(f"""
                background-color: {color}20;
                color: {color};
                border-radius: 4px;
                font-size: 14px;
                font-weight: 700;
            """)
            feature_layout.addWidget(icon_label)

            text_widget = QWidget()
            text_widget.setStyleSheet("background: transparent;")
            text_layout = QVBoxLayout(text_widget)
            text_layout.setContentsMargins(0, 0, 0, 0)
            text_layout.setSpacing(2)

            title_label = QLabel(title)
            title_label.setStyleSheet(f"""
                color: {c.text_primary};
                font-size: 14px;
                font-weight: 600;
            """)
            text_layout.addWidget(title_label)

            desc_label = QLabel(desc)
            desc_label.setStyleSheet(f"""
                color: {c.text_secondary};
                font-size: 12px;
            """)
            text_layout.addWidget(desc_label)

            feature_layout.addWidget(text_widget, 1)

            left_layout.addWidget(feature_item)

        left_layout.addStretch()
        content_layout.addWidget(left_col, 1)

        # Right column - Preview/CTA
        right_col = QFrame()
        right_col.setStyleSheet(f"""
            .QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(14, 124, 123, 0.15),
                    stop:1 rgba(196, 87, 46, 0.15));
                border: 1px solid {c.primary}40;
                border-radius: 16px;
            }}
        """)
        right_layout = QVBoxLayout(right_col)
        right_layout.setContentsMargins(24, 24, 24, 24)
        right_layout.setSpacing(20)
        right_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Match score preview
        score_label = QLabel("Match Score")
        score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_label.setStyleSheet(f"""
            color: {c.text_secondary};
            font-size: 14px;
        """)
        right_layout.addWidget(score_label)

        # Large score display
        score_value = QLabel("—")
        score_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_value.setStyleSheet(f"""
            color: {c.primary};
            font-size: 64px;
            font-weight: 700;
        """)
        right_layout.addWidget(score_value)

        score_desc = QLabel("Run an optimization to review tailored content")
        score_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_desc.setStyleSheet(f"""
            color: {c.text_muted};
            font-size: 13px;
        """)
        right_layout.addWidget(score_desc)

        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet(f"background-color: {c.border_light};")
        divider.setFixedHeight(1)
        right_layout.addWidget(divider)

        # Stats
        stats_widget = QWidget()
        stats_widget.setStyleSheet("background: transparent;")
        stats_layout_inner = QHBoxLayout(stats_widget)
        stats_layout_inner.setSpacing(32)

        for value, label in [('PDF', 'Export'), ('DOCX', 'Export')]:
            stat = QWidget()
            stat.setStyleSheet("background: transparent;")
            stat_layout = QVBoxLayout(stat)
            stat_layout.setContentsMargins(0, 0, 0, 0)
            stat_layout.setSpacing(4)
            stat_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            stat_value = QLabel(value)
            stat_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stat_value.setStyleSheet(f"""
                color: {c.text_primary};
                font-size: 20px;
                font-weight: 700;
            """)
            stat_layout.addWidget(stat_value)

            stat_label = QLabel(label)
            stat_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stat_label.setStyleSheet(f"""
                color: {c.text_muted};
                font-size: 12px;
            """)
            stat_layout.addWidget(stat_label)

            stats_layout_inner.addWidget(stat)

        right_layout.addWidget(stats_widget)

        # CTA button
        cta_btn = QPushButton("  Start Optimizing")
        cta_btn.setIcon(icons.icon("Sparkles", "#ffffff", 18, 1.7))
        cta_btn.setIconSize(QSize(18, 18))
        cta_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cta_btn.setMinimumHeight(48)
        cta_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary_gradient};
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 15px;
                font-weight: 600;
                padding: 12px 24px;
            }}
            QPushButton:hover {{
                background-color: {c.primary_hover};
            }}
        """)
        cta_btn.clicked.connect(self._open_cv_optimizer)
        right_layout.addWidget(cta_btn)

        content_layout.addWidget(right_col, 1)

        layout.addLayout(content_layout, 1)

        return page

    # ------------------------------------------------------------------ #
    #  Pipeline Page                                                       #
    # ------------------------------------------------------------------ #
    def _create_pipeline_page(self) -> QWidget:
        """Create batch pipeline page for URL processing"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        header = QHBoxLayout()
        title = PageHeader("Automation", "Job Pipeline")
        header.addWidget(title)
        header.addStretch()

        add_btn = QPushButton("+ Add URLs")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        add_btn.clicked.connect(self._pipeline_add_urls)
        header.addWidget(add_btn)

        process_btn = QPushButton("  Process All")
        process_btn.setIcon(icons.icon("ArrowPath", Theme.get_colors().text_primary, 18, 1.7))
        process_btn.setIconSize(QSize(18, 18))
        process_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        process_btn.setStyleSheet(StyleSheets.get_button_style("secondary") if hasattr(StyleSheets, 'get_button_style') else "")
        process_btn.clicked.connect(self._pipeline_process)
        header.addWidget(process_btn)

        layout.addLayout(header)

        # Stats row
        self._pipeline_stats_widget = QWidget()
        self._pipeline_stats_widget.setStyleSheet("background: transparent;")
        stats_row = QHBoxLayout(self._pipeline_stats_widget)
        stats_row.setContentsMargins(0, 0, 0, 0)
        stats_row.setSpacing(16)

        stat_defs = [
            ('_pl_pending', 'Pending', c.warning),
            ('_pl_completed', 'Completed', c.success),
            ('_pl_expired', 'Expired', c.error),
            ('_pl_skipped', 'Skipped', c.text_muted),
        ]
        for attr, label, color in stat_defs:
            card = QFrame()
            card.setStyleSheet(f""".QFrame{{background:{c.bg_secondary};border:1px solid {c.border_light};border-radius:12px;}}""")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 12, 16, 12)
            val = QLabel("—")
            val.setStyleSheet(f"color:{color};font-size:22px;font-weight:700;")
            setattr(self, attr, val)
            cl.addWidget(val)
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color:{c.text_muted};font-size:12px;")
            cl.addWidget(lbl)
            stats_row.addWidget(card)

        stats_row.addStretch()
        layout.addWidget(self._pipeline_stats_widget)

        # Results table
        table_container = QFrame()
        table_container.setStyleSheet(f""".QFrame{{background:{c.bg_secondary};border:1px solid {c.border_light};border-radius:16px;}}""")
        tl = QVBoxLayout(table_container)
        tl.setContentsMargins(16, 16, 16, 16)

        self._pipeline_table = QTableWidget()
        self._pipeline_table.setColumnCount(5)
        self._pipeline_table.setHorizontalHeaderLabels(["URL", "Status", "Score", "Title", "Added"])
        self._pipeline_table.setAlternatingRowColors(True)
        self._pipeline_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._pipeline_table.horizontalHeader().setStretchLastSection(True)
        self._pipeline_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        tl.addWidget(self._pipeline_table)

        layout.addWidget(table_container, 1)

        return page

    def _refresh_pipeline_stats(self):
        """Reload pipeline stats from DB"""
        if not self.pipeline_manager:
            return
        try:
            stats = self.pipeline_manager.get_stats()
            by_status = stats.get('by_status', {})
            self._pl_pending.setText(str(by_status.get('pending', 0)))
            self._pl_completed.setText(str(by_status.get('completed', 0)))
            self._pl_expired.setText(str(by_status.get('expired', 0)))
            self._pl_skipped.setText(str(by_status.get('skipped', 0)))

            entries = self.pipeline_manager.get_entries()
            self._pipeline_table.setRowCount(len(entries))
            for i, entry in enumerate(entries):
                self._pipeline_table.setItem(i, 0, QTableWidgetItem(entry.url))
                self._pipeline_table.setItem(i, 1, QTableWidgetItem(
                    entry.status.value if hasattr(entry.status, 'value') else str(entry.status)
                ))
                score = entry.evaluation_score
                self._pipeline_table.setItem(i, 2, QTableWidgetItem(f"{score:.2f}" if score else "—"))
                self._pipeline_table.setItem(i, 3, QTableWidgetItem(entry.title))
                self._pipeline_table.setItem(i, 4, QTableWidgetItem(str(entry.added_at)[:10]))
        except Exception as e:
            self.logger.warning(f"Pipeline refresh error: {e}")

    def _pipeline_add_urls(self):
        """Open dialog to paste job URLs into pipeline"""
        text, ok = QInputDialog.getMultiLineText(
            self, "Add Job URLs",
            "Paste one URL per line:",
            ""
        )
        if ok and text.strip() and self.pipeline_manager:
            urls = [u.strip() for u in text.strip().splitlines() if u.strip()]
            result = self.pipeline_manager.add_urls(urls)
            added = sum(1 for v in result.values() if v)
            QMessageBox.information(self, "Pipeline", f"Added {added} new URLs to pipeline.")
            self._refresh_pipeline_stats()

    def _pipeline_process(self):
        """Process pending pipeline entries"""
        if not self.pipeline_manager:
            QMessageBox.warning(self, "Pipeline", "Pipeline manager not initialized.")
            return
        self._status_label.setText("Processing pipeline…")
        try:
            from core.database.models import UserProfile
            name = self._user_profile.get('name', 'User')
            email = self._user_profile.get('email', 'user@example.com')
            skills = self._user_profile.get('skills', [])
            profile = UserProfile(name=name, email=email, skills=skills)
            api_key = os.getenv('OPENAI_API_KEY')
            self._run_task(
                lambda: self.pipeline_manager.process_pipeline(user_profile=profile, openai_api_key=api_key),
                lambda results: (self._status_label.setText(f"Pipeline: processed {len(results)} entries"), self._refresh_pipeline_stats())
            )
        except Exception as e:
            self._status_label.setText(f"Pipeline error: {e}")
            self.logger.error(f"Pipeline process error: {e}", exc_info=True)

    # ------------------------------------------------------------------ #
    #  Interview Prep Page                                                 #
    # ------------------------------------------------------------------ #
    def _create_interview_page(self) -> QWidget:
        """Create interview preparation page"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        header = QHBoxLayout()
        title = PageHeader("Prepare", "Interview Prep")
        header.addWidget(title)

        badge = QLabel("▶ STAR Stories")
        badge.setStyleSheet(f"background:rgba(14,124,123,0.15);color:#0e7c7b;padding:6px 12px;border-radius:6px;font-size:12px;font-weight:600;")
        header.addWidget(badge)
        header.addStretch()

        gen_btn = QPushButton("Generate for Selected Job")
        gen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gen_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        gen_btn.clicked.connect(self._generate_interview_prep)
        header.addWidget(gen_btn)

        layout.addLayout(header)

        # Instructions card
        info_card = QFrame()
        info_card.setStyleSheet(f""".QFrame{{background:{c.bg_secondary};border:1px solid {c.border_light};border-radius:12px;}}""")
        il = QHBoxLayout(info_card)
        il.setContentsMargins(20, 14, 20, 14)
        info_text = QLabel("Select a job in Job Search, then click Generate to get STAR stories, company intel, and custom questions.")
        info_text.setStyleSheet(f"color:{c.text_secondary};font-size:13px;")
        info_text.setWordWrap(True)
        il.addWidget(info_text)
        layout.addWidget(info_card)

        # STAR stories display
        stories_container = QFrame()
        stories_container.setStyleSheet(f""".QFrame{{background:{c.bg_secondary};border:1px solid {c.border_light};border-radius:16px;}}""")
        sl = QVBoxLayout(stories_container)
        sl.setContentsMargins(20, 16, 20, 16)

        stories_header = QLabel("STAR Stories")
        stories_header.setStyleSheet(f"color:{c.text_primary};font-size:16px;font-weight:600;")
        sl.addWidget(stories_header)

        self._interview_text = QTextEdit()
        self._interview_text.setReadOnly(True)
        self._interview_text.setStyleSheet(f"""
            QTextEdit{{
                background:{c.bg_primary};
                color:{c.text_primary};
                border:1px solid {c.border_light};
                border-radius:8px;
                padding:12px;
                font-size:13px;
                font-family: 'SF Mono', 'Fira Code', monospace;
            }}
        """)
        self._interview_text.setPlaceholderText("Interview preparation will appear here after generation…")
        sl.addWidget(self._interview_text)

        layout.addWidget(stories_container, 1)

        return page

    def _generate_interview_prep(self):
        """Generate interview prep for the currently selected job"""
        if not self.interview_prep:
            QMessageBox.warning(self, "Interview Prep", "Interview prep module not initialized.")
            return

        job_dict = self._jobs_table.get_selected_job() if hasattr(self, '_jobs_table') else None
        if not job_dict:
            QMessageBox.information(self, "Interview Prep",
                "Please select a job in Job Search first.")
            return

        self._status_label.setText("Generating interview prep…")
        try:
            from core.database.models import Job, Company, Location, JobType
            company_raw = job_dict.get('company', 'Unknown')
            company_name = company_raw.get('name', 'Unknown') if isinstance(company_raw, dict) else str(company_raw)
            job_obj = Job(
                title=job_dict.get('title', 'Unknown'),
                company=Company(name=company_name),
                location=Location(),
                description=job_dict.get('description', ''),
                url=job_dict.get('url', ''),
                source=job_dict.get('source', 'Unknown'),
                job_type=JobType.IT_PROGRAMMING,
            )
            self._run_task(lambda: self.interview_prep.generate_prep_report(job_obj),
                           lambda report: (self._interview_text.setPlainText(report), self._status_label.setText("Interview prep ready")))
        except Exception as e:
            self._status_label.setText(f"Interview prep error: {e}")
            self.logger.error(f"Interview prep error: {e}", exc_info=True)

    # ------------------------------------------------------------------ #
    #  Follow-ups Page                                                     #
    # ------------------------------------------------------------------ #
    def _create_followups_page(self) -> QWidget:
        """Create follow-up tracking page"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        header = QHBoxLayout()
        title = PageHeader("Stay in touch", "Follow-up Tracker")
        header.addWidget(title)
        header.addStretch()

        refresh_btn = QPushButton("  Refresh")
        refresh_btn.setIcon(icons.icon("ArrowPath", Theme.get_colors().text_primary, 18, 1.7))
        refresh_btn.setIconSize(QSize(18, 18))
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet(StyleSheets.get_button_style("secondary") if hasattr(StyleSheets, 'get_button_style') else "")
        refresh_btn.clicked.connect(self._refresh_followups)
        header.addWidget(refresh_btn)

        layout.addLayout(header)

        # Due now card
        due_card = QFrame()
        due_card.setStyleSheet(f""".QFrame{{background:rgba(245,158,11,0.1);border:1px solid rgba(245,158,11,0.3);border-radius:12px;}}""")
        dl = QVBoxLayout(due_card)
        dl.setContentsMargins(20, 14, 20, 14)

        self._due_label = QLabel("Loading follow-ups…")
        self._due_label.setStyleSheet(f"color:{c.warning};font-size:14px;font-weight:600;")
        dl.addWidget(self._due_label)

        layout.addWidget(due_card)

        # Follow-ups table
        table_container = QFrame()
        table_container.setStyleSheet(f""".QFrame{{background:{c.bg_secondary};border:1px solid {c.border_light};border-radius:16px;}}""")
        tl = QVBoxLayout(table_container)
        tl.setContentsMargins(16, 16, 16, 16)

        tl_header = QHBoxLayout()
        tl_title = QLabel("All Active Follow-ups")
        tl_title.setStyleSheet(f"color:{c.text_primary};font-size:15px;font-weight:600;")
        tl_header.addWidget(tl_title)
        tl_header.addStretch()

        gen_email_btn = QPushButton("✉ Generate Email")
        gen_email_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gen_email_btn.setStyleSheet(f"""
            QPushButton{{background:transparent;border:1px solid {c.border_light};border-radius:6px;padding:6px 12px;color:{c.text_secondary};font-size:12px;}}
            QPushButton:hover{{border-color:{c.primary};color:{c.primary};}}
        """)
        gen_email_btn.clicked.connect(self._generate_followup_email)
        tl_header.addWidget(gen_email_btn)
        tl.addLayout(tl_header)

        self._followups_table = QTableWidget()
        self._followups_table.setColumnCount(6)
        self._followups_table.setHorizontalHeaderLabels(["Company", "Role", "Status", "Applied", "Due Date", "Days Left"])
        self._followups_table.setAlternatingRowColors(True)
        self._followups_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._followups_table.horizontalHeader().setStretchLastSection(True)
        self._followups_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self._followups_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tl.addWidget(self._followups_table)

        layout.addWidget(table_container, 1)

        # Email preview area
        email_container = QFrame()
        email_container.setStyleSheet(f""".QFrame{{background:{c.bg_secondary};border:1px solid {c.border_light};border-radius:16px;}}""")
        el = QVBoxLayout(email_container)
        el.setContentsMargins(16, 16, 16, 16)

        email_title = QLabel("Email Template")
        email_title.setStyleSheet(f"color:{c.text_primary};font-size:15px;font-weight:600;")
        el.addWidget(email_title)

        from PyQt6.QtWidgets import QTextEdit
        self._email_text = QTextEdit()
        self._email_text.setReadOnly(True)
        self._email_text.setMaximumHeight(180)
        self._email_text.setStyleSheet(f"""
            QTextEdit{{
                background:{c.bg_primary};
                color:{c.text_primary};
                border:1px solid {c.border_light};
                border-radius:8px;
                padding:10px;
                font-size:13px;
            }}
        """)
        self._email_text.setPlaceholderText("Select a follow-up and click Generate Email to see the template…")
        el.addWidget(self._email_text)

        layout.addWidget(email_container)

        return page

    def _refresh_followups(self):
        """Reload follow-up data"""
        if not self.followup_tracker:
            return
        try:
            due = self.followup_tracker.get_due_followups()
            all_active = self.followup_tracker.get_all_active()
            self._followup_entries = all_active  # cache for email generation

            if due:
                self._due_label.setText(f"⚠ {len(due)} follow-up(s) due now")
            else:
                self._due_label.setText("✓ No follow-ups due today")

            self._followups_table.setRowCount(len(all_active))
            from datetime import date, datetime as dt
            today = date.today()
            for i, entry in enumerate(all_active):
                self._followups_table.setItem(i, 0, QTableWidgetItem(entry.company))
                self._followups_table.setItem(i, 1, QTableWidgetItem(entry.role))
                self._followups_table.setItem(i, 2, QTableWidgetItem(entry.current_status))
                applied = str(entry.applied_date or '')[:10]
                self._followups_table.setItem(i, 3, QTableWidgetItem(applied))
                due_date = entry.next_followup_date
                self._followups_table.setItem(i, 4, QTableWidgetItem(str(due_date)[:10] if due_date else '—'))
                if due_date:
                    try:
                        d = dt.fromisoformat(str(due_date)[:10]).date()
                        days_left = (d - today).days
                        self._followups_table.setItem(i, 5, QTableWidgetItem(
                            f"{days_left}d" if days_left >= 0 else f"Overdue {-days_left}d"
                        ))
                    except Exception:
                        self._followups_table.setItem(i, 5, QTableWidgetItem('—'))
                else:
                    self._followups_table.setItem(i, 5, QTableWidgetItem('—'))
        except Exception as e:
            self.logger.warning(f"Follow-up refresh error: {e}")

    def _generate_followup_email(self):
        """Generate follow-up email for selected row"""
        if not self.followup_tracker:
            return
        row = self._followups_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Follow-ups", "Please select a follow-up row first.")
            return
        try:
            entries = getattr(self, '_followup_entries', self.followup_tracker.get_all_active())
            if row < len(entries):
                entry = entries[row]
                name = self._user_profile.get('name', 'Candidate')
                msg = self.followup_tracker.generate_followup_message(entry, your_name=name)
                self._email_text.setPlainText(msg)
        except Exception as e:
            self.logger.warning(f"Email gen error: {e}")

    # ------------------------------------------------------------------ #
    #  Job Evaluation & ATS Scan Actions                                   #
    # ------------------------------------------------------------------ #
    def _get_job_evaluator(self):
        """Lazily create JobEvaluator with current user profile"""
        if self.job_evaluator:
            return self.job_evaluator
        try:
            from core.ai.job_evaluator import JobEvaluator
            from core.database.models import UserProfile
            name = self._user_profile.get('name', 'User')
            email = self._user_profile.get('email', 'user@example.com')
            skills = self._user_profile.get('skills', [])
            profile = UserProfile(name=name, email=email, skills=skills)
            api_key = os.getenv('OPENAI_API_KEY')
            self.job_evaluator = JobEvaluator(profile, openai_api_key=api_key)
        except Exception as e:
            self.logger.warning(f"Could not create JobEvaluator: {e}")
        return self.job_evaluator

    def _evaluate_selected_job(self):
        """Evaluate the currently selected job using A-F+G engine"""
        evaluator = self._get_job_evaluator()
        if not evaluator:
            QMessageBox.warning(self, "Evaluate", "Job evaluator not initialized.")
            return

        job_dict = self._jobs_table.get_selected_job()
        if not job_dict:
            QMessageBox.information(self, "Evaluate", "Please select a job first.")
            return

        self._status_label.setText("Evaluating job…")
        try:
            from core.database.models import Job, Company, Location, JobType
            # Convert dict to Job object
            company_raw = job_dict.get('company', 'Unknown')
            company_name = company_raw.get('name', 'Unknown') if isinstance(company_raw, dict) else str(company_raw)
            location_raw = job_dict.get('location', '')
            if isinstance(location_raw, dict):
                loc_obj = Location(
                    city=location_raw.get('city', ''),
                    country=location_raw.get('country', ''),
                    is_remote=location_raw.get('is_remote', False)
                )
            else:
                loc_obj = Location(city=str(location_raw) if location_raw else '')

            job_obj = Job(
                title=job_dict.get('title', 'Unknown'),
                company=Company(name=company_name),
                location=loc_obj,
                description=job_dict.get('description', ''),
                url=job_dict.get('url', ''),
                source=job_dict.get('source', 'Unknown'),
                job_type=JobType.IT_PROGRAMMING,
            )

            def completed(result):
                score = result.global_score

                from core.ai.job_evaluator import score_label
                label = score_label(score)

                def bs(block):
                    return f"{block.score:.1f}" if block else "—"

                archetype = result.block_a.details.get('archetype', '—') if result.block_a else '—'
                legitimacy = result.block_g.details.get('tier', '—') if result.block_g else '—'

                report_lines = [
                    f"Global Score: {score:.1f} / 5.0  [{label}]",
                    f"Recommendation: {result.recommendation}",
                    f"Archetype: {archetype}",
                    f"Legitimacy: {legitimacy}",
                    "",
                    f"B (CV Match 35%):        {bs(result.block_b)}",
                    f"D (Compensation 20%):    {bs(result.block_d)}",
                    f"G (Legitimacy 20%):      {bs(result.block_g)}",
                    f"A (Archetype 10%):       {bs(result.block_a)}",
                    f"C (Level 5%):            {bs(result.block_c)}",
                    f"E (Personalisation 5%):  {bs(result.block_e)}",
                    f"F (Interview Prep 5%):   {bs(result.block_f)}",
                ]
                if result.ats_keywords:
                    report_lines += ["", f"ATS Keywords: {', '.join(result.ats_keywords[:10])}"]

                QMessageBox.information(
                    self, f"Job Evaluation — {job_dict.get('title', 'Job')}",
                    "\n".join(report_lines)
                )
                self._status_label.setText(f"Score: {score:.1f} — {label}")

                # Update job dict with evaluation data
                job_dict['evaluation_score'] = score
                job_dict['legitimacy_tier'] = legitimacy
                job_dict['archetype'] = archetype
                if self.db_manager and job_dict.get('id'):
                    saved_job = self.db_manager.get_job_by_id(job_dict['id'])
                    if saved_job:
                        saved_job.extra_data['evaluation'] = result.to_dict()
                        self.db_manager.save_job(saved_job)

            self._run_task(lambda: evaluator.evaluate(job_obj), completed)

        except Exception as e:
            self._status_label.setText(f"Evaluation error: {e}")
            self.logger.error(f"Evaluate job error: {e}", exc_info=True)

    def _run_ats_scan(self):
        self._status_label.setText("Scanning ATS platforms…")
        provider, ok = QInputDialog.getItem(self, "ATS board", "Provider", ["Greenhouse", "Lever", "Ashby"], 0, False)
        if not ok:
            return
        slug, ok = QInputDialog.getText(self, "Company board", "Company board identifier (for example stripe):")
        if not ok or not slug.strip():
            return
        import re
        if not re.fullmatch(r'[A-Za-z0-9_-]+', slug.strip()):
            QMessageBox.warning(self, "Invalid identifier", "Enter the board identifier, not its URL.")
            return
        def scan():
            from core.scrapers.ats_api_scraper import ATSApiScraper
            scraper = ATSApiScraper()
            return getattr(scraper, 'scrape_' + provider.lower())(slug.strip())
        def complete(jobs):
            known = {job.get('url') for job in self._jobs}
            for job in jobs:
                if job.url in known:
                    continue
                job.id = self.db_manager.save_job(job)
                known.add(job.url)
                self._on_job_found(job.to_dict())
            self._status_label.setText(f"ATS scan completed: {len(jobs)} jobs")
            self._update_stats()
            self._refresh_analytics()
        self._run_task(scan, complete)

    def _toggle_mobile_companion(self):
        if self._mobile_companion:
            self._mobile_companion.stop()
            self._mobile_companion = None
            self._status_label.setText("Mobile companion stopped")
            return
        from core.utils.mobile_companion import MobileCompanion
        import socket
        companion = MobileCompanion()
        port = companion.start(host='0.0.0.0')
        self._mobile_companion = companion
        try:
            address = socket.gethostbyname(socket.gethostname())
        except OSError:
            address = 'YOUR_COMPUTER_LAN_IP'
        QInputDialog.getText(self, "Mobile companion", "Open on your phone on the same network. Use this menu again to stop:", text=f"http://{address}:{port}/#{companion.token}")

    def _open_career_workspace(self):
        from gui.dialogs.career_workspace_dialog import CareerWorkspaceDialog
        CareerWorkspaceDialog(self, self._jobs).exec()

    def _setup_menus(self):
        """Setup application menus"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")

        new_search_action = QAction("New Search", self)
        new_search_action.setShortcut("Ctrl+N")
        new_search_action.triggered.connect(lambda: self._on_navigation_changed('jobs'))
        file_menu.addAction(new_search_action)

        file_menu.addSeparator()

        export_action = QAction("Export Data...", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self._open_export_dialog)
        file_menu.addAction(export_action)

        backup_action = QAction("Back up my data...", self)
        backup_action.triggered.connect(self._backup_data)
        file_menu.addAction(backup_action)

        restore_action = QAction("Restore from backup...", self)
        restore_action.triggered.connect(self._restore_data)
        file_menu.addAction(restore_action)

        file_menu.addSeparator()

        settings_action = QAction("Settings...", self)
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self._open_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("View")

        dashboard_action = QAction("Dashboard", self)
        dashboard_action.triggered.connect(lambda: self._on_navigation_changed('dashboard'))
        view_menu.addAction(dashboard_action)

        jobs_action = QAction("Job Search", self)
        jobs_action.triggered.connect(lambda: self._on_navigation_changed('jobs'))
        view_menu.addAction(jobs_action)

        apps_action = QAction("Applications", self)
        apps_action.triggered.connect(lambda: self._on_navigation_changed('applications'))
        view_menu.addAction(apps_action)

        analytics_action = QAction("Analytics", self)
        analytics_action.triggered.connect(lambda: self._on_navigation_changed('analytics'))
        view_menu.addAction(analytics_action)

        # Tools menu
        tools_menu = menubar.addMenu("Tools")

        cv_action = QAction("CV Optimizer", self)
        cv_action.triggered.connect(self._open_cv_optimizer)
        tools_menu.addAction(cv_action)

        tracker_action = QAction("Application Tracker", self)
        tracker_action.triggered.connect(self._open_application_tracker)
        tools_menu.addAction(tracker_action)

        extension_action = QAction("Browser Extension (Send to app)...", self)
        extension_action.triggered.connect(self._open_extension_dialog)
        tools_menu.addAction(extension_action)

        email_action = QAction("Check Email Alerts Now", self)
        email_action.triggered.connect(lambda: self._check_email_alerts(manual=True))
        tools_menu.addAction(email_action)

        autosearch_action = QAction("Auto-search plan (extension)...", self)
        autosearch_action.triggered.connect(self._open_autosearch_dialog)
        tools_menu.addAction(autosearch_action)

        saved_action = QAction("Saved Searches...", self)
        saved_action.triggered.connect(self._open_saved_searches)
        tools_menu.addAction(saved_action)

        report_action = QAction("Last search: source report...", self)
        report_action.triggered.connect(self._open_source_report)
        tools_menu.addAction(report_action)

        market_action = QAction("Market view (roles, cities, skills, pay)...", self)
        market_action.triggered.connect(self._open_market)
        tools_menu.addAction(market_action)

        weekly_action = QAction("Send weekly report now (Telegram)", self)
        weekly_action.triggered.connect(lambda: self._maybe_send_weekly(manual=True))
        tools_menu.addAction(weekly_action)

        kit_action = QAction("Application Kit (cover letter, answers, follow-up)...", self)
        kit_action.triggered.connect(lambda: self._open_application_kit(None))
        tools_menu.addAction(kit_action)

        ai_action = QAction("AI shortlist (best jobs for you)...", self)
        ai_action.triggered.connect(self._open_ai_shortlist)
        tools_menu.addAction(ai_action)

        block_action = QAction("Blocklist (hide companies / words)...", self)
        block_action.triggered.connect(self._open_blocklist)
        tools_menu.addAction(block_action)

        digest_action = QAction("Send digest now (Telegram)", self)
        digest_action.triggered.connect(lambda: self._maybe_send_digest(manual=True))
        tools_menu.addAction(digest_action)

        accounts_action = QAction("Connect Accounts...", self)
        accounts_action.triggered.connect(self._open_connect_accounts)
        tools_menu.addAction(accounts_action)

        tools_menu.addSeparator()

        pipeline_action = QAction("Job Pipeline", self)
        pipeline_action.triggered.connect(lambda: self._on_navigation_changed('pipeline'))
        tools_menu.addAction(pipeline_action)

        interview_action = QAction("Interview Prep", self)
        interview_action.triggered.connect(lambda: self._on_navigation_changed('interview'))
        tools_menu.addAction(interview_action)

        followups_action = QAction("Follow-up Tracker", self)
        followups_action.triggered.connect(lambda: self._on_navigation_changed('followups'))
        tools_menu.addAction(followups_action)

        tools_menu.addSeparator()

        mobile_action = QAction("Start / Stop Mobile Companion", self)
        mobile_action.triggered.connect(self._toggle_mobile_companion)
        tools_menu.addAction(mobile_action)

        workspace_action = QAction("Career Workspace", self)
        workspace_action.triggered.connect(self._open_career_workspace)
        tools_menu.addAction(workspace_action)

        profile_action = QAction("Profile Setup", self)
        profile_action.triggered.connect(self._open_profile_wizard)
        tools_menu.addAction(profile_action)

        # Help menu
        help_menu = menubar.addMenu("Help")

        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_toolbar(self):
        """Setup toolbar"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.setIconSize(QSize(18, 18))
        _ic = lambda n: icons.icon(n, Theme.get_colors().text_primary, 18, 1.6)
        sidebar_action = QAction(_ic("Bars3"), "", self)
        sidebar_action.setToolTip("Show / hide the sidebar (Ctrl+B)")
        sidebar_action.triggered.connect(self._toggle_sidebar)
        toolbar.addAction(sidebar_action)
        toolbar.addSeparator()
        search_action = QAction(_ic("MagnifyingGlass"), "Search", self)
        search_action.triggered.connect(lambda: self._on_navigation_changed('jobs'))
        toolbar.addAction(search_action)
        stop_action = QAction(_ic("XMark"), "Cancel Search", self)
        stop_action.triggered.connect(lambda: self._search_worker.stop() if self._search_worker else None)
        toolbar.addAction(stop_action)

        toolbar.addSeparator()

        cv_action = QAction(_ic("DocumentText"), "CV Optimizer", self)
        cv_action.triggered.connect(self._open_cv_optimizer)
        toolbar.addAction(cv_action)

        tracker_action = QAction(_ic("Briefcase"), "Applications", self)
        tracker_action.triggered.connect(self._open_application_tracker)
        toolbar.addAction(tracker_action)

        connect_action = QAction(_ic("Link"), "Connect Accounts", self)
        connect_action.triggered.connect(self._open_connect_accounts)
        toolbar.addAction(connect_action)

    def _setup_status_bar(self):
        """Setup status bar"""
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

        self._status_label = QLabel("Ready")
        self._status_bar.addWidget(self._status_label, 1)
        self._status_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self._status_label.mousePressEvent = self._open_source_report_if_any

        self._progress_bar = QProgressBar()
        self._progress_bar.setMaximumWidth(200)
        self._progress_bar.setVisible(False)
        self._status_bar.addPermanentWidget(self._progress_bar)

        self._status_indicator = StatusIndicator(status=StatusIndicator.Status.SUCCESS)
        self._status_bar.addPermanentWidget(self._status_indicator)

    def _setup_system_tray(self):
        """Setup system tray icon"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self._tray_icon = QSystemTrayIcon(self)
        self._tray_icon.setToolTip("Job Hunter Bot")
        from PyQt6.QtGui import QColor, QPainter, QPixmap
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.end()
        from gui.styles import brand
        self._tray_icon.setIcon(brand.app_icon())

        # Tray menu
        tray_menu = QMenu()

        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)

        search_action = QAction("New Search", self)
        search_action.triggered.connect(lambda: (self.show(), self._on_navigation_changed('jobs')))
        tray_menu.addAction(search_action)

        tray_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(QApplication.quit)
        tray_menu.addAction(quit_action)

        self._tray_icon.setContextMenu(tray_menu)
        self._tray_icon.activated.connect(self._on_tray_activated)
        self._tray_icon.show()

    def _init_backend(self):
        """Initialize backend systems"""
        try:
            from core.database.database_manager import DatabaseManager
            self.db_manager = DatabaseManager()
            self._status_label.setText("Database initialized")

            # Load existing data
            try:
                from core.ingest.card_parser import repair_database
                repair_database()          # clean Kariyer.net rows saved before the card parser existed
                jobs = self.db_manager.get_jobs(limit=500)
                from core.utils.job_filters import is_sample
                jobs = [job for job in jobs if not is_sample(job)]
                self._jobs = [j.to_dict() if hasattr(j, 'to_dict') else j for j in jobs]
                self._jobs_table.set_jobs(self._jobs)
                self._update_stats()
            except Exception as e:
                self.logger.warning(f"Could not load jobs: {e}")

            # Initialize CV optimizer if API key available
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                try:
                    from core.ai.cv_optimizer import CVOptimizer
                    self.cv_optimizer = CVOptimizer(api_key)
                    self._status_label.setText("AI features enabled")
                except Exception as e:
                    self.logger.warning(f"CV optimizer not available: {e}")
            else:
                self._status_label.setText("Ready \u2013 searching works without keys (an OpenAI key is only needed for AI CV rewriting)")

            # JobEvaluator is initialized lazily in _get_job_evaluator()
            # because it needs a UserProfile which may not be set at startup

            try:
                from core.utils.pipeline_manager import PipelineManager
                self.pipeline_manager = PipelineManager()
            except Exception as e:
                self.logger.warning(f"Pipeline manager not available: {e}")

            try:
                from core.utils.followup_tracker import FollowUpTracker
                self.followup_tracker = FollowUpTracker()
            except Exception as e:
                self.logger.warning(f"Follow-up tracker not available: {e}")

            try:
                from core.ai.interview_prep import InterviewPrepGenerator
                self.interview_prep = InterviewPrepGenerator()
            except Exception as e:
                self.logger.warning(f"Interview prep not available: {e}")

            # PatternAnalyzer initialized lazily with applications list
            # self.pattern_analyzer created in _run_pattern_analysis()

        except Exception as e:
            self._status_label.setText(f"Backend error: {e}")
            self.logger.error(f"Backend init failed: {e}")

    def _save_preferences(self):
        import json
        from pathlib import Path
        path = Path("data/preferences.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        try:
            extra = {k: v for k, v in json.loads(path.read_text()).items() if k not in ('profile', 'settings')}
        except (OSError, ValueError):
            extra = {}   # keeps keys other modules store here, e.g. cv_library_dir
        temporary.write_text(json.dumps({**extra, 'profile': self._user_profile, 'settings': self._settings}, indent=2))
        temporary.chmod(0o600)
        temporary.replace(path)

    def _run_task(self, operation, on_completed):
        from gui.workers import TaskWorker
        worker = TaskWorker(operation, self)
        self._tasks.add(worker)
        worker.completed.connect(on_completed)
        worker.failed.connect(lambda message: self._status_label.setText(f"Operation failed: {message}"))
        worker.finished.connect(lambda: self._tasks.discard(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _load_state(self):
        """Load saved application state"""
        import json
        from pathlib import Path
        path = Path("data/application_tracker.json")
        if path.exists():
            try:
                self._applications = json.loads(path.read_text())
            except (ValueError, OSError) as exc:
                self.logger.warning("Could not load applications: %s", exc)
        self._sync_external_applications()
        preferences = Path('data/preferences.json')
        if preferences.exists():
            try:
                saved = json.loads(preferences.read_text())
                self._user_profile = saved.get('profile', {})
                self._on_settings_changed(saved.get('settings', {}))
                self._sidebar.set_user_data(self._user_profile)
            except (ValueError, OSError) as exc:
                self.logger.warning('Could not load preferences: %s', exc)
        settings = QSettings("JobHunterBot", "MainWindow")

        geometry = settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)

        # Never restore a window bigger than the current screen
        screen = self.screen() or QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            self.resize(min(self.width(), avail.width()), min(self.height(), avail.height() - 30))
            self.move(max(avail.left(), min(self.x(), avail.right() - self.width())),
                      max(avail.top(), min(self.y(), avail.bottom() - self.height())))

        state = settings.value("windowState")
        if state:
            self.restoreState(state)

    def _save_state(self):
        """Save application state"""
        settings = QSettings("JobHunterBot", "MainWindow")
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())

    def _on_navigation_changed(self, section: str):
        """Handle navigation change"""
        section_map = {
            'dashboard': 0,
            'jobs': 1,
            'applications': 2,
            'analytics': 3,
            'cv': 4,
            'pipeline': 5,
            'interview': 6,
            'followups': 7,
            'inbox': 8,
        }
        index = section_map.get(section, 1)
        previous = self._stack.currentIndex()
        self._stack.setCurrentIndex(index)
        if index != previous:
            fade_in(self._stack.currentWidget(), 320)          # site-style fade between pages
            if section == 'dashboard':
                self._animate_dashboard()
        self._sidebar.set_current_section(section)

        # Refresh data-driven pages when activated
        if section == 'followups':
            self._refresh_followups()
        elif section == 'pipeline':
            self._refresh_pipeline_stats()
        elif section == 'inbox':
            self._refresh_inbox()

    def _start_search(self, query: Dict):
        """Start job search"""
        if self._search_worker and self._search_worker.isRunning():
            self._search_worker.stop()
            self._status_label.setText("Stopping current search; retry when it finishes.")
            return

        self._loading_spinner.start()
        self._progress_bar.setVisible(True)
        self._progress_bar.setValue(0)
        self._status_label.setText("Searching...")
        self._sidebar.set_scraping_status('running', 'Searching for jobs...')

        scrapers = query.get('sources', ['linkedin', 'indeed'])
        if not scrapers:
            self._on_search_error('Select at least one job source.')
            return

        label = (query.get('keywords') or 'All jobs') + (f" \u00b7 {query['location']}" if query.get('location') else "")
        if not getattr(self, '_results_expanded', False):
            self._toggle_results_expanded()       # give the results the whole page; "Edit search" brings the form back
        self._current_search_id = self._history.begin(label)
        self._refresh_search_options(select_latest=True)      # a new search starts as a clean list that fills up
        self._search_worker = SearchWorker(query, scrapers, self.db_manager)
        self._search_worker.progress.connect(self._on_search_progress)
        self._search_worker.job_found.connect(self._on_job_found)
        self._search_worker.completed.connect(self._on_search_completed)
        self._search_worker.error.connect(lambda message: self._status_label.setText(message))
        self._search_worker.start()

    def _on_search_progress(self, progress: int, message: str):
        """Handle search progress"""
        self._progress_bar.setValue(progress)
        self._status_label.setText(message)
        self._sidebar.set_scraping_status('running', message, progress)

    def _sort_jobs(self):
        choice, ok = QInputDialog.getItem(self, "Sort saved jobs", "Order", ['Newest', 'Title', 'Match score'], 0, False)
        if not ok:
            return
        key = {'Newest': lambda job: job.get('posted_date') or '', 'Title': lambda job: job.get('title', '').casefold(), 'Match score': lambda job: job.get('match_score') or 0}[choice]
        self._jobs.sort(key=key, reverse=choice != 'Title')
        self._jobs_table.set_jobs(self._jobs)

    def _toggle_results_expanded(self):
        """Hide the search form so the results fill the page (and restore)"""
        expanded = not getattr(self, '_results_expanded', False)
        self._results_expanded = expanded
        self._search_widget.setVisible(not expanded)
        self._expand_btn.setText("  Edit search" if expanded else "  Expand")
        self._expand_btn.setIcon(icons.icon("ArrowsPointingIn" if expanded else "ArrowsPointingOut",
                                            Theme.get_colors().text_secondary, 18, 1.7))
        self._expand_btn.setToolTip("Show the search form again" if expanded
                                    else "Hide the search form so the results fill the page")

    def _open_results_window(self):
        """Pop the results out into their own window (synced with the main search)"""
        windows = getattr(self, '_results_windows', None)
        if windows is None:
            windows = self._results_windows = []
        window = ResultsWindow(self._jobs, self._user_profile.get('skills'))
        window.view.set_search_options(
            [(self._search_label(r), self._history.keys_for(r.id)) for r in self._history.records if r.ts > 0],
            self._jobs_table._search.currentIndex())
        window.apply_clicked.connect(self._on_apply_job)
        window.bookmark_clicked.connect(self._on_bookmark_job)
        window.optimize_cv_clicked.connect(self._on_optimize_cv_for_job)
        window.details.cover_letter_clicked.connect(self._open_application_kit)
        window.closed.connect(lambda w: windows.remove(w) if w in windows else None)
        windows.append(window)
        window.show()
        window.raise_()

    @staticmethod
    def _search_label(record) -> str:
        if record.kind == "backfill":
            return f"{record.when()}  \u00b7  {len(record.keys)} jobs  (earlier search)"
        return f"{record.label}  \u00b7  {record.when()}  ({len(record.keys)})"

    def _backfill_history(self):
        """One-time: rebuild earlier searches (made before history existed) from saved jobs' timestamps."""
        try:
            self._history.backfill(self._jobs)
        except Exception as exc:   # noqa: BLE001 - never block startup on this
            self.logger.warning("History backfill failed: %s", exc)

    def _refresh_search_options(self, select_latest: bool = False):
        """Fill the 'Search' dropdown (latest first) in the page and any pop-out windows."""
        options = [(self._search_label(r), self._history.keys_for(r.id))
                   for r in self._history.records if r.ts > 0]
        self._jobs_table.set_search_options(options, 1 if (select_latest and options) else None)
        for window in getattr(self, '_results_windows', []):
            window.view.set_search_options(options)

    def _sync_results_windows(self):
        for window in getattr(self, '_results_windows', []):
            window.sync(self._jobs)

    # ------------------------------------------------------- extension + email ingest
    def _start_extension_server(self):
        def on_jobs(jobs, page_url, page_title, meta):     # runs on the server thread
            known = {clean_url(j.get('url') or '') for j in list(self._jobs)}
            new = sum(1 for j in jobs if clean_url(j.url) not in known)
            self._ingest.jobs_received.emit(jobs, page_url, page_title, meta)
            return new
        try:
            self._ingest.jobs_received.connect(self._on_extension_jobs)
            self._ingest.event_received.connect(self._on_extension_event)
            self._extension_server = ExtensionServer(
                on_jobs,
                plan_provider=lambda: AutoSearchPlan.load().for_extension(),
                on_event=self._ingest.event_received.emit)
            self._extension_server.start()
        except OSError as exc:
            self._extension_server = None
            self.logger.warning("Extension server not started: %s", exc)

    def _open_application_kit(self, job=None, start_tab: int = 0):
        from gui.dialogs.application_kit_dialog import ApplicationKitDialog
        if not isinstance(job, dict):
            job = None
            if hasattr(self._jobs_table, 'table'):
                job = self._jobs_table.table.get_selected_job()
        dialog = ApplicationKitDialog(job, self._user_profile, self._applications, parent=self,
                                      start_tab=start_tab if job else 3)
        dialog.exec()

    def _open_source_report_if_any(self, event):
        if getattr(self, '_last_search_errors', None):
            self._open_source_report()

    def _open_source_report(self, *_):
        from gui.dialogs.source_report_dialog import SourceReportDialog
        SourceReportDialog(getattr(self, '_last_search_errors', []), self).exec()

    def _open_market(self):
        from gui.dialogs.market_dialog import MarketDialog
        MarketDialog(self._jobs, self._get_matcher(), self).exec()

    def _backup_data(self):
        from core.utils.backup import create_backup
        default = f"job_hunter_backup_{datetime.now():%Y-%m-%d}.zip"
        path, _ = QFileDialog.getSaveFileName(self, "Back up my data", default, "Backup (*.zip)")
        if not path:
            return
        try:
            _zip, count = create_backup(path)
        except Exception as exc:   # noqa: BLE001
            QMessageBox.warning(self, "Backup failed", str(exc))
            return
        QMessageBox.information(self, "Backup saved",
                                f"{count} files saved to:\n{path}\n\nIt includes your profile and settings "
                                "(which may contain API keys) \u2013 keep it private. Browser logins are not included.")

    def _restore_data(self):
        from core.utils.backup import inspect_backup, restore_backup
        path, _ = QFileDialog.getOpenFileName(self, "Restore from backup", "", "Backup (*.zip)")
        if not path:
            return
        try:
            info = inspect_backup(path)
        except ValueError as exc:
            QMessageBox.warning(self, "Not a backup", str(exc))
            return
        if QMessageBox.question(self, "Restore backup?",
                                f"Restore {info['files']} files from the backup made {info['created']}?\n\n"
                                "Your current data is saved first (data/backups). The app must be restarted afterwards.") \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            restore_backup(path)
        except Exception as exc:   # noqa: BLE001
            QMessageBox.warning(self, "Restore failed", str(exc))
            return
        QMessageBox.information(self, "Restored", "Done. Close and reopen the app now \u2013 until then, "
                                "don't use it, or it may overwrite the restored data.")

    # ------------------------------------------------------------ AI shortlist
    def _ai_rows(self):
        from core.utils.cv_library import CVLibrary
        from core.utils.saved_searches import SeenStore as _Seen
        if not hasattr(self, '_ai_store'):
            from core.ai.shortlist import ShortlistStore
            self._ai_store = ShortlistStore()
        by_key = {_Seen.key(j): j for j in self._jobs}
        labels = {c.number: c.label for c in CVLibrary().cvs}
        rows = []
        for key, row in self._ai_store.data.items():
            job = by_key.get(key)
            if row.get('verdict') != 'apply' or not job or self._inbox_store.status(job):
                continue
            if datetime.now().timestamp() - row.get('ts', 0) > 14 * 86400:
                continue
            rows.append({**row, 'key': key, 'job': job, 'cv_label': labels.get(row.get('cv'), '')})
        return sorted(rows, key=lambda r: -r['fit'])

    def _open_ai_shortlist(self):
        from gui.dialogs.ai_shortlist_dialog import AIShortlistDialog

        def set_daily(on):
            self._settings.setdefault('ai', {})['daily_shortlist'] = bool(on)
            self._save_preferences()

        def approve(job):
            self._inbox_approve(job)
            self._ai_dialog.refresh()

        self._ai_dialog = AIShortlistDialog(
            self._ai_rows, lambda: self._run_ai_shortlist(manual=True), approve, self._inbox_open,
            lambda job: self._open_application_kit(job), self._settings.get('ai', {}).get('daily_shortlist', True),
            set_daily, self)
        self._ai_dialog.show()

    def _maybe_run_background_automation(self):
        """Project hunt (daily) and interview/rejection mail check (every 2h), off the UI thread."""
        from core.utils import daily_automation
        if getattr(self, '_bg_busy', False):
            return
        state, now = daily_automation._state(), datetime.now()
        if not (daily_automation.hunt_due(now, state) or
                (daily_automation.replies_due(now.timestamp(), state) and daily_automation.mail_credentials())):
            return
        self._bg_busy = True
        snapshot = [dict(a) for a in self._applications]

        def done(_report):
            self._bg_busy = False
            self._sync_external_applications()      # pick up new reply events right away

        def work():
            try:
                return daily_automation.run_due(snapshot, log=self.logger.info)
            except Exception as exc:   # noqa: BLE001
                self.logger.warning("Background automation failed: %s", exc)
                return {}

        self._run_task(work, done)

    def _maybe_run_ai_shortlist(self):
        from core.ai import shortlist
        now = datetime.now()
        if (not self._settings.get('ai', {}).get('daily_shortlist', True) or not os.getenv('OPENAI_API_KEY')
                or getattr(self, '_ai_busy', False) or not self._jobs
                or not shortlist.is_due(now, shortlist.load_last_run())
                or now.timestamp() - getattr(self, '_ai_last_attempt', 0) < 30 * 60):
            return
        self._run_ai_shortlist(manual=False)

    def _run_ai_shortlist(self, manual: bool = True):
        from core.ai import shortlist
        from core.utils.cv_library import CVLibrary
        dialog = getattr(self, '_ai_dialog', None)

        def say(text, done=True):
            self._status_label.setText(text)
            if dialog is not None and dialog.isVisible():
                dialog.set_status(text, done)

        key = os.getenv('OPENAI_API_KEY')
        if not key:
            say("Add your OpenAI key in Settings to use the AI shortlist")
            return
        if getattr(self, '_ai_busy', False):
            return
        if not hasattr(self, '_ai_store'):
            self._ai_store = shortlist.ShortlistStore()
        items, _ = self._inbox_candidates()
        candidates = [job for job, _result in items][:40]
        if not candidates:
            say("No jobs in the Review Inbox to judge yet")
            return
        lib = CVLibrary()
        cv_options = [{'number': c.number, 'role': c.role, 'language': c.language, 'headline': c.headline} for c in lib.cvs]
        candidate = shortlist.candidate_summary(self._user_profile, cv_options)
        valid = [c['number'] for c in cv_options]
        started, store = datetime.now(), self._ai_store
        self._ai_busy, self._ai_last_attempt = True, started.timestamp()
        say(f"AI is reading {len(candidates)} jobs\u2026", done=False)

        def done(result):
            self._ai_busy = False
            if result.get('error'):
                say(f"AI shortlist stopped: {result['error'][:120]} \u2013 {result['judged']} judged")
            else:
                say(f"AI shortlist done: {result['judged']} judged")
                if not manual:
                    shortlist.save_last_run(started.date().isoformat())
            rows = self._ai_rows()
            if dialog is not None and dialog.isVisible():
                dialog.refresh()
            fresh = [r for r in rows if r.get('ts', 0) >= started.timestamp()]
            if not manual and not result.get('error') and telegram_notifier.configured() and result['judged']:
                self._run_task(lambda: telegram_notifier.send_message(shortlist.format_telegram(fresh)), lambda _r: None)
            self._refresh_inbox()

        def work():
            try:
                return shortlist.run(candidates, candidate, valid, shortlist.openai_complete(key), store, is_open=shortlist.url_is_open)
            except Exception as exc:   # noqa: BLE001 - never leave the busy flag stuck
                return {'judged': 0, 'failed': 0, 'error': str(exc), 'pending': len(candidates)}

        self._run_task(work, done)

    def _open_blocklist(self):
        from gui.dialogs.blocklist_dialog import BlocklistDialog
        dialog = BlocklistDialog(self._blocklist, self)
        dialog.changed.connect(lambda: (self._jobs_table.refresh_view(), self._schedule_inbox_refresh()))
        dialog.exec()

    def _open_autosearch_dialog(self):
        from gui.dialogs.autosearch_dialog import AutoSearchDialog
        AutoSearchDialog(AutoSearchPlan.load(), self).exec()

    def _on_extension_event(self, event: dict):
        site = event.get('site', 'a site')
        if event.get('type') == 'blocked':
            self._status_label.setText(f"Auto-search paused on {site}: it asked for verification.")
            self._notify(f"\u26a0\ufe0f <b>Auto-search paused on {site}</b>\nIt asked for a CAPTCHA/login. "
                         f"Open {site} in Chrome and complete it yourself; the extension tries again tomorrow.",
                         "Auto-search paused", f"{site} asked for verification")
        elif event.get('type') == 'run_finished':
            self._status_label.setText(f"Auto-search run finished ({event.get('detail', '')}).")

    def _queue_auto_notification(self, added):
        """Batch everything one auto-search run finds into a single Telegram message."""
        self._auto_pending += added
        if self._auto_timer is None:
            self._auto_timer = QTimer(self)
            self._auto_timer.setSingleShot(True)
            self._auto_timer.timeout.connect(self._flush_auto_notifications)
        if not self._auto_timer.isActive():
            self._auto_timer.start(120_000)

    def _flush_auto_notifications(self):
        pending, self._auto_pending = self._auto_pending, []
        self._notify_new_jobs("Auto-search", pending)

    def _notify_new_jobs(self, title: str, added):
        """Telegram/desktop alert for new jobs that score at or above your minimum match, best first."""
        if not added:
            return
        matcher = self._get_matcher()
        added = dedupe(self._blocklist.filter(added))
        if not added:
            return
        scored = sorted(((matcher.score(j).score, j) for j in added), key=lambda t: -t[0])
        good = [(sc, j) for sc, j in scored if sc >= self._match_profile.min_score]
        if good:
            self._notify(telegram_notifier.format_new_jobs(
                title, [j for _s, j in good], {SeenStore.key(j): sc for sc, j in good}),
                f"{len(good)} new jobs", good[0][1].get('title', ''))

    def _open_extension_dialog(self):
        from gui.dialogs.extension_dialog import ExtensionDialog
        ExtensionDialog(self._extension_server, self).exec()

    def _on_extension_jobs(self, jobs, page_url: str, page_title: str, meta: dict = None):
        from urllib.parse import urlsplit
        from datetime import datetime
        meta = meta or {}
        if meta.get('auto'):                                  # found by the extension's scheduled auto-search
            added = self._ingest_jobs(jobs, f"\U0001F916 Auto \u00b7 {meta.get('site', '')} \u00b7 {meta.get('keyword', '')}", 'auto')
            self._status_label.setText(f"Auto-search ({meta.get('site', '')}, {meta.get('keyword', '')}): "
                                       f"{len(added)} new jobs")
            self._queue_auto_notification(added)
            return
        host = (urlsplit(page_url).hostname or "page").removeprefix("www.")
        added = self._ingest_jobs(jobs, f"\U0001F4CE Clipped: {host} \u00b7 {datetime.now():%H:%M}", 'clip')
        self._status_label.setText(f"Received {len(jobs)} jobs from your browser ({len(added)} new) \u2013 "
                                   f"see the Search dropdown on Job Search.")

    def _ingest_jobs(self, job_objs, label: str, kind: str) -> List[Dict]:
        """Add externally found jobs (extension / email) to results, DB and search history; returns new ones."""
        record_id = self._history.begin(label, kind)
        known = {clean_url(j.get('url') or '') for j in self._jobs}     # same job via another channel = same cleaned URL
        added: List[Dict] = []
        for job in job_objs:
            if self.db_manager:
                try:
                    job.id = self.db_manager.save_job(job)
                except Exception as exc:   # noqa: BLE001 - a DB hiccup must not drop the job from the UI
                    self.logger.warning("Could not save %s: %s", job.title, exc)
            data = job.to_dict()
            self._history.add(record_id, data)
            key = clean_url(data.get('url') or '')
            if key in known:
                continue
            known.add(key)
            self._jobs.append(data)
            self._jobs_table.add_job(data)
            added.append(data)
        self._history.finish(record_id)
        if kind in ('email', 'auto') and added:
            self._new_urls |= {j.get('url') for j in added}
            self._jobs_table.set_new_urls(self._new_urls)
        self._refresh_search_options(select_latest=(kind == 'clip'))
        self._jobs_count_label.setText(f"{len(self._jobs)} jobs")
        self._sync_results_windows()
        self._update_stats()
        self._schedule_inbox_refresh()
        return added

    # ------------------------------------------------------------------ daily digest
    def _start_digest_timer(self):
        self._digest_timer = QTimer(self)
        self._digest_timer.setInterval(60_000)
        self._digest_timer.timeout.connect(lambda: (self._maybe_send_digest(manual=False), self._maybe_send_weekly(manual=False),
                                                       self._maybe_run_ai_shortlist(), self._maybe_run_background_automation()))
        self._digest_timer.start()
        QTimer.singleShot(45_000, lambda: self._maybe_send_digest(manual=False))   # catch up after launch

    def _build_digest(self) -> str:
        items, _hidden = self._inbox_candidates()
        top = [(job, result.score) for job, result in items[:10]]
        followups = []
        if self.followup_tracker:
            try:
                followups = [(e.company, e.role) for e in self.followup_tracker.get_due_followups()]
            except Exception:   # noqa: BLE001 - the digest must never fail because of the tracker DB
                self.logger.exception("follow-up lookup failed")
        return format_digest(top, len(items), apply_reminders(self._applications), followups)

    def _maybe_send_digest(self, manual: bool = False):
        cfg = self._settings.get('digest', {})
        if not manual:
            if not cfg.get('enabled', True) or not is_due(datetime.now(), cfg.get('time', '09:00'), load_last_sent()):
                return
        text = self._build_digest()
        today = datetime.now().date().isoformat()
        if not text:
            if manual:
                self._status_label.setText("Nothing to put in a digest right now (no matches or reminders)")
            else:
                save_last_sent(today)
            return
        if not telegram_notifier.configured():
            if manual:
                self._status_label.setText("Set up Telegram in Settings to receive the digest")
            return

        def done(result):
            ok, error = result
            if ok:
                if not manual:
                    save_last_sent(today)
                self._status_label.setText("Daily digest sent to Telegram")
            else:
                self._status_label.setText(f"Digest failed: {error[:100]} (will retry)")
        self._run_task(lambda: telegram_notifier.send_message(text), done)

    def _maybe_send_weekly(self, manual: bool = False):
        cfg = self._settings.get('digest', {})
        now = datetime.now()
        if not manual and (not cfg.get('weekly', True) or not telegram_notifier.configured()
                           or not weekly_report.is_due(now, weekly_report.load_last_sent())):
            return
        if not telegram_notifier.configured():
            self._status_label.setText("Set up Telegram in Settings to receive the weekly report")
            return
        text = weekly_report.format_report(weekly_report.build_stats(self._applications, self._inbox_store.data))

        def done(result):
            ok, error = result
            if ok:
                if not manual:
                    weekly_report.save_last_sent(now.date().isoformat())
                self._status_label.setText("Weekly report sent to Telegram")
            else:
                self._status_label.setText(f"Weekly report failed: {error[:100]} (will retry)")
        self._run_task(lambda: telegram_notifier.send_message(text), done)

    def _start_email_timer(self):
        self._email_timer = QTimer(self)
        self._email_timer.setInterval(15 * 60_000)
        self._email_timer.timeout.connect(lambda: self._check_email_alerts(manual=False))
        self._email_timer.start()
        QTimer.singleShot(45_000, lambda: self._check_email_alerts(manual=False))

    def _check_email_alerts(self, manual: bool = False):
        cfg = self._settings.get('email', {})
        if not (cfg.get('enabled') and cfg.get('user') and cfg.get('password')):
            if manual:
                QMessageBox.information(self, "Email alerts", "Set this up in Settings \u2192 API \u2192 Job-alert emails.")
            return
        if self._email_busy:
            return
        self._email_busy = True
        reader = EmailAlertReader(cfg.get('host', 'imap.gmail.com'), cfg['user'], cfg['password'])
        if manual:
            self._status_label.setText("Checking your email for job alerts\u2026")

        def operation():
            try:
                return reader.check()
            finally:
                self._email_busy = False
        self._run_task(operation, lambda results: self._on_email_results(results, manual))

    def _on_email_results(self, results, manual: bool):
        all_new: List[Dict] = []
        for result in results:
            jobs = to_jobs(result.jobs, via='email')
            if jobs:
                all_new += self._ingest_jobs(jobs, result.label, 'email')
        if not results:
            if manual:
                self._status_label.setText("No new job-alert emails.")
            return
        self._status_label.setText(f"Email alerts: {len(results)} emails, {len(all_new)} new jobs")
        if not all_new:
            return
        self._notify_new_jobs("Email alerts", all_new)

    # ------------------------------------------------------------------ review inbox
    def _get_matcher(self) -> Matcher:
        if self._matcher is None:
            self._matcher = Matcher(self._match_profile, self._user_profile.get('skills'))
            self._score_cache = {}
        return self._matcher

    def _schedule_inbox_refresh(self):
        """Coalesce bursts of new jobs into one refresh."""
        if not self._inbox_refresh_pending:
            self._inbox_refresh_pending = True
            QTimer.singleShot(400, self._refresh_inbox)

    def _play_pattern_intro(self):
        """The Girih lines draw themselves in once, as on the site."""
        for widget in (getattr(self, '_content_bg', None), getattr(self, '_dash_hero', None)):
            if widget is not None:
                widget.play()

    def _toggle_sidebar(self):
        self._sidebar.toggle()

    def _animate_dashboard(self):
        """Cards enter one after another (the site's staggered fade-in)."""
        for i, card in enumerate(getattr(self, '_dash_cards', [])):
            fade_in(card, 420, delay=120 + i * 80)

    def _inbox_candidates(self):
        """(items, hidden): undecided jobs that pass the match settings, best first.
        Blocked employers/keywords are dropped, duplicates across boards merged, and the score nudged by
        what you approved/skipped before."""
        from dataclasses import replace
        matcher, profile = self._get_matcher(), self._match_profile
        learned = LearnedPreferences(self._inbox_store.data)
        items, hidden = [], 0
        for job in dedupe(self._blocklist.filter(self._jobs)):
            if self._inbox_store.status(job):
                continue
            age = _age_days(job)
            if age is not None and age > profile.max_age_days:
                hidden += 1
                continue
            key = SeenStore.key(job)
            result = self._score_cache.get(key)
            if result is None:
                result = self._score_cache[key] = matcher.score(job)
            delta, why = learned.adjust(job)
            reasons = list(result.reasons)
            if delta:
                reasons.append(why)
            also = (job.get('extra_data') or {}).get('also_on') or []
            if also:
                reasons.append("Also listed on: " + ", ".join(sorted({a['source'] for a in also if a.get('source')})))
            result = replace(result, score=max(0, min(100, result.score + delta)), reasons=reasons)
            if result.score < profile.min_score:
                hidden += 1
                continue
            items.append((job, result))
        items.sort(key=lambda pair: -pair[1].score)
        return items, hidden

    def _refresh_inbox(self):
        self._inbox_refresh_pending = False
        self._sync_external_applications()
        profile = self._match_profile
        items, hidden = self._inbox_candidates()
        hint = (f"{hidden} lower-scoring or older jobs are hidden (min match {profile.min_score}%). "
                "Change this in Match settings." if hidden else "")
        self._inbox.set_user_skills(self._user_profile.get('skills', []))
        self._inbox.set_items(items, hint)
        self._sidebar.update_badge('inbox', len(items))
        if hasattr(self, '_hero_status'):
            self._hero_status.setText(
                f"{len(items)} job{'s' if len(items) != 1 else ''} waiting in your Review Inbox" if items
                else "Your Review Inbox is clear")

    def _inbox_decided(self, job: Dict, status: str, message: str, reason: str = ""):
        self._inbox_store.decide(job, status, reason)
        self._inbox.remove_job(job)
        self._sidebar.update_badge('inbox', self._inbox.count())
        self._status_label.setText(message)

    def _inbox_approve(self, job: Dict):
        added = self._add_draft_application(job)
        import webbrowser
        if job.get('url'):
            webbrowser.open(posting_url(job))
        self._inbox_decided(job, 'approved',
                            f"Approved \u201c{job.get('title', '')}\u201d \u2013 "
                            + ("added to Applications as a draft; the posting is open in your browser."
                               if added else "already in Applications; the posting is open in your browser."))

    def _inbox_skip(self, job: Dict, reason: str):
        if reason == 'bad_company' and self._blocklist.add_company(company_name(job)):
            self._jobs_table.refresh_view()
            self._schedule_inbox_refresh()
            self._status_label.setText(f"{company_name(job)} is now hidden everywhere (Tools \u2192 Blocklist to undo)")
        self._inbox_decided(job, 'skipped', f"Skipped \u201c{job.get('title', '')}\u201d", reason)

    def _inbox_save(self, job: Dict):
        job['is_bookmarked'] = True
        self._on_bookmark_job(job)
        self._inbox_decided(job, 'saved', f"Saved \u201c{job.get('title', '')}\u201d for later")

    def _inbox_open(self, job: Dict):
        import webbrowser
        if job.get('url'):
            webbrowser.open(posting_url(job))

    def _inbox_undo(self):
        if self._inbox_store.undo() is None:
            self._status_label.setText("Nothing to undo")
            return
        self._status_label.setText("Last decision undone (any draft application it created is kept)")
        self._refresh_inbox()

    def _inbox_min_changed(self, value: int):
        self._match_profile.min_score = value
        self._match_profile.save()
        self._refresh_inbox()

    def _open_match_settings(self):
        from gui.dialogs.match_settings_dialog import MatchSettingsDialog
        dialog = MatchSettingsDialog(self._match_profile, self)
        dialog.saved.connect(self._on_match_settings_saved)
        dialog.exec()

    def _on_match_settings_saved(self, profile):
        self._match_profile = profile
        self._matcher = None
        self._score_cache = {}
        self._refresh_inbox()

    # ------------------------------------------------------------------ saved searches / alerts
    def _update_saved_button(self):
        total = len(self._saved_store.items)
        active = sum(1 for s in self._saved_store.items if s.enabled)
        self._saved_btn.setText(f"  Saved ({active}/{total})" if total else "  Saved searches")
        self._saved_btn.setIcon(icons.icon("Clock", Theme.get_colors().text_primary, 18, 1.7))
        self._saved_btn.setIconSize(QSize(18, 18))

    def _start_alert_scheduler(self):
        self._alert_timer = QTimer(self)
        self._alert_timer.setInterval(60_000)
        self._alert_timer.timeout.connect(self._check_saved_searches)
        self._alert_timer.start()
        QTimer.singleShot(20_000, self._check_saved_searches)   # catch up shortly after launch

    def _check_saved_searches(self):
        """Run the most overdue saved search (one at a time, never during a manual search)."""
        if self._alert_running() or (self._search_worker and self._search_worker.isRunning()):
            return
        due = self._saved_store.due()
        if due:
            self._run_saved_search(due[0])

    def _save_current_search(self):
        query = self._search_widget.get_search_query()
        if not (query.get('keywords') or '').strip():
            QMessageBox.information(self, "Save search", "Type what you're looking for first, then save the search.")
            return
        if not scheduled_sources(query):
            QMessageBox.information(
                self, "Save search",
                "Select at least one API source (Remotive, Jooble, Arbeitnow, ...) under Filters \u2192 Job Sources.\n"
                "Scheduled searches don't use browser-login sources.")
            return
        default = query['keywords'] + (f" \u00b7 {query['location']}" if query.get('location') else "")
        name, ok = QInputDialog.getText(self, "Save search", "Name this saved search:", text=default)
        if not ok or not name.strip():
            return
        search = self._saved_store.add(name.strip(), query, 60)
        self._update_saved_button()
        self._status_label.setText(f"Saved \u201c{search.name}\u201d \u2013 checking now, then every hour while the app is open.")
        self._run_saved_search(search)

    def _open_saved_searches(self):
        from gui.dialogs.saved_searches_dialog import SavedSearchesDialog
        running = self._alert_search.id if self._alert_running() and self._alert_search else None
        dialog = SavedSearchesDialog(self._saved_store, self._seen_store, running, self)
        dialog.run_requested.connect(self._run_saved_search)
        dialog.exec()
        self._update_saved_button()

    def _run_saved_search(self, search):
        if self._alert_running():
            self._status_label.setText("Another saved search is running; try again in a moment.")
            return
        sources = scheduled_sources(search.query)
        if not sources:
            search.last_error = "No API sources selected"
            self._saved_store.save()
            return
        self._alert_search = search
        self._status_label.setText(f"Checking saved search \u201c{search.name}\u201d\u2026")
        worker = SearchWorker(dict(search.query), sources, self.db_manager)
        worker.completed.connect(self._on_alert_done)
        worker.finished.connect(self._on_alert_finished)
        self._alert_worker = worker
        worker.start()

    def _alert_running(self) -> bool:
        return self._alert_worker is not None and self._alert_worker.isRunning()

    def _on_alert_finished(self):
        """Drop our reference *before* Qt deletes the thread object (a dangling wrapper would raise every tick)."""
        worker, self._alert_worker = self._alert_worker, None
        if worker is not None:
            worker.deleteLater()

    def _on_alert_done(self, jobs: List[Dict]):
        import time
        search, worker = self._alert_search, self._alert_worker   # still set: 'completed' precedes 'finished'
        if search is None:
            return
        errors = list(worker.errors) if worker else []
        search.last_run = time.time()
        search.last_total = len(jobs)
        if not jobs:
            # Don't record a baseline from a failed/empty run, or the next success would alert for everything
            search.last_new = 0
            search.last_error = (errors[-1][:140] if errors else "No matches")
            self._saved_store.save()
            self._status_label.setText(f"Saved search \u201c{search.name}\u201d: no results"
                                       + (f" ({len(errors)} source issues)" if errors else ""))
            return
        search.last_error = ""
        new_jobs, first_run = self._seen_store.filter_new(search.id, jobs)
        search.last_new = 0 if first_run else len(new_jobs)
        self._saved_store.save()

        if first_run or new_jobs:
            rid = self._history.begin(f"\u23f0 {search.name}", "alert")
            for job in (jobs if first_run else new_jobs):
                self._history.add(rid, job)
            self._history.finish(rid)
        known = {j.get('url') for j in self._jobs}
        for job in (jobs if first_run else new_jobs):
            if job.get('url') not in known:
                self._jobs.append(job)
                self._jobs_table.add_job(job)
                known.add(job.get('url'))
        if not first_run:
            self._new_urls |= {j.get('url') for j in new_jobs}
            self._jobs_table.set_new_urls(self._new_urls)
        self._jobs_count_label.setText(f"{len(self._jobs)} jobs")
        self._sync_results_windows()
        self._update_stats()
        self._schedule_inbox_refresh()

        if first_run:
            self._status_label.setText(f"\u201c{search.name}\u201d is active: {len(jobs)} current matches recorded.")
            self._notify(f"\u2705 <b>Saved search active</b>: <i>{search.name}</i>\n"
                         f"{len(jobs)} current matches recorded. I'll message you when new ones appear.",
                         "Saved search active", f"{search.name}: watching {len(jobs)} current matches")
        elif new_jobs:
            self._status_label.setText(f"{len(new_jobs)} new jobs for \u201c{search.name}\u201d")
            matcher = self._get_matcher()
            scored = sorted(((matcher.score(j).score, j) for j in new_jobs), key=lambda t: -t[0])
            new_jobs = [j for _s, j in scored]
            scores = {SeenStore.key(j): sc for sc, j in scored}
            self._notify(telegram_notifier.format_new_jobs(search.name, new_jobs, scores),
                         f"{len(new_jobs)} new jobs", f"{search.name}: {new_jobs[0].get('title', '')}"
                         + (f" and {len(new_jobs) - 1} more" if len(new_jobs) > 1 else ""))
        else:
            self._status_label.setText(f"\u201c{search.name}\u201d: no new jobs")

    def _notify(self, telegram_html: str, tray_title: str, tray_text: str):
        """Telegram if configured (off the UI thread); otherwise (or on failure) a desktop notification."""
        def desktop():
            tray = getattr(self, '_tray_icon', None)
            if tray:
                tray.showMessage(tray_title, tray_text, QSystemTrayIcon.MessageIcon.Information, 8000)

        if not telegram_notifier.configured():
            desktop()
            return

        def done(result):
            ok, error = result
            if not ok:
                self._status_label.setText(f"Telegram alert failed: {error[:100]}")
                if self._alert_search:
                    self._alert_search.last_error = f"Telegram: {error[:100]}"
                    self._saved_store.save()
                desktop()
        self._run_task(lambda: telegram_notifier.send_message(telegram_html), done)

    def _on_job_found(self, job: Dict):
        """Handle job found during search"""
        if self._current_search_id:
            self._history.add(self._current_search_id, job)     # even if an earlier search already found it
        if any(existing.get('url') == job.get('url') for existing in self._jobs):
            if self._current_search_id:
                self._jobs_table.table.refresh_view()
            return
        self._jobs.append(job)
        self._jobs_table.add_job(job)
        self._jobs_count_label.setText(f"{len(self._jobs)} jobs")
        self._sync_results_windows()
        self._schedule_inbox_refresh()

    def _on_search_completed(self, jobs: List[Dict]):
        """Handle search completed"""
        self._loading_spinner.stop()
        self._progress_bar.setVisible(False)
        state = "Search cancelled" if self._search_worker and not self._search_worker._running else "Search complete"
        errors = self._search_worker.errors if self._search_worker else []
        self._status_label.setText(f"{state}: {len(jobs)} jobs; {len(errors)} provider issues")
        if any('extension' in e.lower() for e in errors):
            self._status_label.setText(self._status_label.text() +
                                       "  Some browser sources were skipped – use the extension on those sites.")
        hidden = getattr(self._search_worker, 'hidden_location', 0) if self._search_worker else 0
        if hidden:
            place = (self._search_worker._query.get('location') or 'that place')
            self._status_label.setText(
                f"{state}: {len(jobs)} jobs in {place}. {hidden} remote/worldwide jobs were hidden "
                f"\u2013 tick \u201cAlso include remote / worldwide jobs\u201d under Filters to see them.")
            if not jobs:
                QMessageBox.information(
                    self, "No jobs in " + place,
                    f"The free sources found {hidden} jobs, but none are located in {place} "
                    f"(they were remote or worldwide).\n\nFor jobs based in {place}, use the browser sources: "
                    "Connect Accounts \u2192 LinkedIn / Kariyer.net, then tick them under Filters \u2192 Job Sources.\n"
                    "Or tick \u201cAlso include remote / worldwide jobs\u201d to see the remote ones.")
        self._last_search_errors = list(errors)
        self._status_label.setToolTip("\n".join(errors))
        self._sidebar.set_scraping_status('success', f'Found {len(jobs)} jobs')
        if self._current_search_id:
            self._history.finish(self._current_search_id)
            self._refresh_search_options(select_latest=True)
            self._status_label.setText(
                f"{state}: {len(jobs)} jobs \u2013 showing this search only. "
                f"Use the \u201cSearch\u201d dropdown above the table to see all results or an earlier search.")
        summary = short_status(errors)
        if summary:
            self._status_label.setText(self._status_label.text() + "  \u00b7  " + summary)

        self._update_stats()
        self._refresh_analytics()

    def _on_search_error(self, error: str):
        """Handle search error"""
        self._loading_spinner.stop()
        self._progress_bar.setVisible(False)
        self._status_label.setText(f"Search error: {error}")
        self._sidebar.set_scraping_status('error', error)

        QMessageBox.critical(self, "Search Error", f"Job search failed:\n{error}")

    def _on_job_selected(self, job: Dict):
        """Handle job selection"""
        if job.get('url') in self._new_urls:
            self._new_urls.discard(job.get('url'))
            self._jobs_table.set_new_urls(self._new_urls)
        self._job_details.set_job(job)
        if self._user_profile.get('skills'):
            self._job_details.set_user_skills(self._user_profile['skills'])

    def _on_job_double_clicked(self, job: Dict):
        """Handle job double click - open in browser"""
        import webbrowser
        url = posting_url(job)
        if url:
            webbrowser.open(url)

    def _add_draft_application(self, job: Dict) -> bool:
        """Add the job to Applications as a draft; False if it's already tracked."""
        company = job.get('company', {})
        company = company.get('name', 'Unknown') if isinstance(company, dict) else str(company or 'Unknown')
        for app in self._applications:
            same_id = job.get('id') is not None and app.get('job_id') == job.get('id')
            same_text = (app.get('job_title') == job.get('title') and app.get('company') == company)
            if same_id or same_text:
                return False
        self._applications.append({
            'id': max((a.get('id', 0) for a in self._applications), default=0) + 1,
            'job_id': job.get('id'),
            'job_title': job.get('title'),
            'company': company,
            'status': 'draft',
            'applied_date': None,
            'timeline': [],
            'notes': '',
            'url': job.get('url', ''),
            'source': job.get('source', ''),
            'match_score': getattr(self._score_cache.get(SeenStore.key(job)), 'score', None),
            'apply_by': apply_by_date(),
            'next_step': f"Apply by {apply_by_date()}",
        })
        self._persist_applications()
        self._update_stats()
        return True

    def _on_apply_job(self, job: Dict):
        """Open the posting; track it as a draft (opening a page is not proof of applying)."""
        import webbrowser
        url = posting_url(job)
        if url:
            webbrowser.open(url)
            self._add_draft_application(job)

    def _activity_entries(self):
        """[(sort_key, icon, text, when)] newest first: inbox decisions and tracked applications."""
        entries = []
        for entry in self._inbox_store.data.values():
            if entry.get('alias'):
                continue
            ts = entry.get('ts', 0)
            verb = {'approved': 'Approved', 'skipped': 'Skipped', 'saved': 'Saved'}.get(entry.get('status'), 'Reviewed')
            text = f"{verb}: {entry.get('title', '')}" + (f" \u2014 {entry['company']}" if entry.get('company') else "")
            entries.append((ts, text, datetime.fromtimestamp(ts).strftime('%d %b %Y, %H:%M') if ts else ''))
        for application in self._applications:
            when = str(application.get('applied_date') or '')[:16].replace('T', ' ')
            status = str(application.get('status', 'draft')).replace('_', ' ')
            text = f"Application ({status}): {application.get('job_title', '')} \u2014 {application.get('company', '')}"
            try:
                key = datetime.fromisoformat(application['applied_date']).timestamp() if application.get('applied_date') else 0
            except ValueError:
                key = 0
            entries.append((key, text, when))
        entries.sort(key=lambda e: -e[0])
        return entries

    def _open_activity_dialog(self):
        from PyQt6.QtWidgets import QDialog, QListWidget, QListWidgetItem
        c = Theme.get_colors()
        dialog = QDialog(self)
        dialog.setWindowTitle("All activity")
        dialog.resize(680, 520)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(PageHeader("History", "All activity", subtitle="Your inbox decisions and tracked applications, newest first."))
        entries = self._activity_entries()
        if not entries:
            empty = QLabel("Nothing yet. Approve, skip or save a job in the Review Inbox and it will show up here.")
            empty.setWordWrap(True)
            empty.setStyleSheet(f"color: {c.text_muted};")
            layout.addWidget(empty)
        else:
            listing = QListWidget()
            listing.setStyleSheet(f"QListWidget {{ background: {c.bg_secondary}; border: 1px solid {c.border_light}; "
                                  f"border-radius: 12px; padding: 6px; }} QListWidget::item {{ padding: 8px 10px; }}")
            listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            listing.setWordWrap(True)
            for _key, text, when in entries:
                listing.addItem(QListWidgetItem(f"{text}\n{when}" if when else text))
            layout.addWidget(listing, 1)
        close = QPushButton("Close")
        close.setStyleSheet(StyleSheets.get_button_style("secondary"))
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        dialog.exec()

    def _on_bookmark_job(self, job: Dict):
        """Handle bookmark toggle"""
        self.logger.info(f"Bookmarked job: {job.get('title')}")
        if self.db_manager and job.get('id'):
            self.db_manager.bookmark_job(job['id'], bool(job.get('is_bookmarked')))
        self._update_stats()

    def _on_optimize_cv_for_job(self, job: Dict):
        """Open CV optimizer for specific job"""
        dialog = CVOptimizerDialog(
            self,
            cv_optimizer=self.cv_optimizer,
            jobs=[job],
            user_profile=self._user_profile
        )
        dialog.exec()

    def _update_stats(self):
        """Update sidebar stats"""
        self._refresh_application_board()
        while self._activity_container.count():
            item = self._activity_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for application in self._applications[-5:][::-1]:
            line = QLabel(f"{application.get('job_title', '')}: {application.get('status', 'draft')}")
            line.setWordWrap(True)
            line.setMaximumWidth(520)
            self._activity_container.addWidget(line)
        if not self._applications:
            empty_line = QLabel("No application activity recorded yet.")
            empty_line.setStyleSheet(f"color: {Theme.get_colors().text_muted};")
            self._activity_container.addWidget(empty_line)
        bookmarks = sum(1 for j in self._jobs if j.get('is_bookmarked'))
        interviews = sum(1 for a in self._applications if 'interview' in a.get('status', '').lower())

        self._sidebar.set_stats({
            'jobs': len(self._jobs),
            'applications': len(self._applications),
            'interviews': interviews,
            'bookmarks': bookmarks
        })

    def _refresh_analytics(self):
        """Refresh analytics data"""
        data = {
            'jobs': self._jobs,
            'applications': self._applications
        }
        self._analytics_dashboard.set_data(data)
        self._dashboard_analytics.set_data(data)

    def _open_connect_accounts(self):
        """Log in to job platforms in a real Chrome window (read-only job search)"""
        if self._search_worker and self._search_worker.isRunning():
            QMessageBox.information(self, "Search running", "Wait for the current search to finish first.")
            return
        from gui.dialogs.connect_accounts_dialog import ConnectAccountsDialog
        from gui.widgets.advanced_search_widget import AdvancedSearchWidget
        dialog = ConnectAccountsDialog(self)
        dialog.exec()
        search_widget = self.findChild(AdvancedSearchWidget)
        if search_widget:
            search_widget.refresh_source_availability()

    def _open_settings(self):
        """Open settings dialog"""
        dialog = SettingsDialog(self, settings=self._settings)
        dialog.settings_changed.connect(self._on_settings_changed)
        dialog.exec()

    def _on_settings_changed(self, settings: Dict):
        """Handle settings changed"""
        self._settings = settings

        self._save_preferences()
        key = settings.get('api_keys', {}).get('openai', '')
        if key:
            os.environ['OPENAI_API_KEY'] = key
            from core.ai.cv_optimizer import CVOptimizer
            self.cv_optimizer = CVOptimizer(key)
        else:
            os.environ.pop('OPENAI_API_KEY', None)
            self.cv_optimizer = None
        self.job_evaluator = None
        # Job-source API keys -> environment (scrapers read them at call time)
        api_keys = settings.get('api_keys', {})
        for setting_id, env_name in (('jooble', 'JOOBLE_API_KEY'), ('adzuna_app_id', 'ADZUNA_APP_ID'),
                                     ('adzuna_app_key', 'ADZUNA_APP_KEY'),
                                     ('reliefweb', 'RELIEFWEB_APPNAME')):
            if api_keys.get(setting_id):
                os.environ[env_name] = api_keys[setting_id]
        for setting_id, env_name in (('telegram_token', 'TELEGRAM_BOT_TOKEN'), ('telegram_chat_id', 'TELEGRAM_CHAT_ID')):
            if api_keys.get(setting_id):
                os.environ[env_name] = api_keys[setting_id]
            else:
                os.environ.pop(env_name, None) if setting_id in api_keys else None
        from gui.widgets.advanced_search_widget import AdvancedSearchWidget
        search_widget = self.findChild(AdvancedSearchWidget)
        if search_widget:
            search_widget.refresh_source_availability()
        # Apply theme
        # 'theme' was a leftover default ("dark"); only an explicit choice (theme_choice) overrides the Paksoft look
        theme = settings.get('display', {}).get('theme_choice', 'paksoft')
        Theme.set_theme(theme)
        self.setStyleSheet(get_full_stylesheet())

    def _open_profile_wizard(self):
        """Open profile setup wizard"""
        wizard = ProfileWizard(self, existing_profile=self._user_profile)
        wizard.profile_completed.connect(self._on_profile_completed)
        wizard.exec()

    def _on_profile_completed(self, profile: Dict):
        """Handle profile completion"""
        self._user_profile = profile
        self._save_preferences()
        self.job_evaluator = None
        self._sidebar.set_user_data(profile)
        self._job_details.set_user_skills(profile.get('skills', []))
        self._matcher = None
        self._score_cache = {}
        self._schedule_inbox_refresh()
        self._status_label.setText("Profile saved")

    def _open_cv_optimizer(self):
        """Open CV optimizer dialog"""
        # Get bookmarked jobs for selection
        bookmarked = [j for j in self._jobs if j.get('is_bookmarked')]
        recent = self._jobs[:20] if len(self._jobs) > 20 else self._jobs

        dialog = CVOptimizerDialog(
            self,
            cv_optimizer=self.cv_optimizer,
            jobs=bookmarked + recent,
            user_profile=self._user_profile
        )
        dialog.exec()

    def _open_application_tracker(self):
        """Open application tracker dialog"""
        dialog = ApplicationTrackerDialog(
            self,
            applications=self._applications,
            db_manager=self.db_manager
        )
        dialog.application_updated.connect(self._on_applications_updated)
        dialog.exec()

    def _sync_external_applications(self):
        """Clean noisy tracker titles and merge applications made outside the app (browser agent / by hand)."""
        from core.utils import maintenance
        try:
            changed = maintenance.repair_tracker(self._applications)
            changed += maintenance.merge_external(self._applications, self._inbox_store)
            from core.ingest import reply_tracker
            changed += reply_tracker.merge_events(self._applications)
            if changed:
                self._persist_applications()
                self.logger.info("Tracker sync: %d entries repaired or added", changed)
        except Exception as exc:  # never block startup on a sync problem
            self.logger.warning("External application sync failed: %s", exc)

    def _persist_applications(self):
        import json
        from pathlib import Path
        path = Path("data/application_tracker.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self._applications, indent=2, default=str))
        temporary.replace(path)
        if self.followup_tracker:
            self.followup_tracker.retain_applications(
                application['id'] for application in self._applications
                if application.get('status', 'draft') != 'draft'
            )
            for application in self._applications:
                status = application.get('status', 'draft')
                if status == 'draft':
                    continue
                existing = self.followup_tracker.get(application['id'])
                if not existing:
                    self.followup_tracker.add_application(application['id'], application.get('company', ''), application.get('job_title', ''), application.get('applied_date'))
                if not existing or existing.current_status != status:
                    self.followup_tracker.update_status(application['id'], status)

    def _on_applications_updated(self, data: Dict):
        """Handle applications updated"""
        self._applications = data.get('applications', [])
        self._persist_applications()
        self._update_stats()
        self._refresh_analytics()

    def _open_export_dialog(self):
        """Open export dialog"""
        dialog = ExportDialog(
            self,
            data={
                'jobs': self._jobs,
                'applications': self._applications,
                'profile': self._user_profile,
                'analytics': {
                    'total_jobs': len(self._jobs),
                    'applications_sent': len(self._applications)
                }
            }
        )
        dialog.exec()

    def _show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self,
            "About Job Hunter Bot",
            "Job Hunter Bot v1.0.0\n\n"
            "AI-Powered Career Assistant\n\n"
            "Features:\n"
            "- Multi-platform job search\n"
            "- AI-powered CV optimization\n"
            "- Application tracking\n"
            "- Analytics dashboard\n\n"
            "Powered by OpenAI GPT"
        )

    def _on_logout(self):
        """Handle logout - clear user session and return to initial state"""
        reply = QMessageBox.question(
            self,
            "Confirm Logout",
            "Are you sure you want to log out?\nYour data will be preserved.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            # Clear user profile
            self._user_profile = {}
            self._sidebar.set_user_data({})

            # Reset to dashboard
            self._on_navigation_changed('dashboard')
            self._status_label.setText("Logged out")

    def _on_tray_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show()
            self.activateWindow()

    def closeEvent(self, event: QCloseEvent):
        """Handle close event"""
        if self._tasks or (self._search_worker and self._search_worker.isRunning()):
            if self._search_worker:
                self._search_worker.stop()
            self._status_label.setText("Waiting for active operations to finish before closing. Try again shortly.")
            event.ignore()
            return
        # Stop any running search
        if self._search_worker and self._search_worker.isRunning():
            self._search_worker.stop()
            self._search_worker.wait()

        if self._extension_server:
            self._extension_server.stop()
        if self._mobile_companion:
            self._mobile_companion.stop()
        # Save state
        self._save_state()

        # Close database
        if self.db_manager:
            self.db_manager.close()

        event.accept()


def create_application() -> QApplication:
    """Create and configure QApplication with Stitch design system"""
    app = QApplication(sys.argv)
    app.setApplicationName("Job Hunter Bot")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("JobHunterBot")

    # Paksoft look (same design language, font and logo as paksofts.com)
    from gui.styles import brand
    Theme.set_theme("paksoft")
    brand.apply_app_font(app)
    app.setWindowIcon(brand.app_icon())
    app.setStyleSheet(get_stitch_stylesheet())
    # Tooltips: palette must agree with the stylesheet (macOS ignores QSS colour for tooltip text otherwise)
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtWidgets import QToolTip
    pal = QPalette(app.palette())
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor("#1a1a1a"))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor("#ffffff"))
    app.setPalette(pal)
    QToolTip.setPalette(pal)
    from gui.widgets.brand_widgets import TooltipFilter
    app._tooltip_filter = TooltipFilter(app)
    app.installEventFilter(app._tooltip_filter)

    return app


def setup_logging():
    """Setup application logging"""
    os.makedirs("data/logs", exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("data/logs/job_hunter.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )


if __name__ == "__main__":
    setup_logging()
    app = create_application()
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
