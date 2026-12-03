#!/usr/bin/env python3
"""
GUI Tests for Job Hunter Bot

Tests PyQt6 dialogs and widgets using pytest-qt.
Note: These tests require pytest-qt to be installed.
"""

import pytest
import sys
from unittest.mock import Mock, patch, MagicMock

# Skip all tests if PyQt6 is not available
pytestmark = pytest.mark.skipif(
    not pytest.importorskip("PyQt6", reason="PyQt6 not installed"),
    reason="PyQt6 required for GUI tests"
)


@pytest.fixture
def qapp():
    """Create QApplication for testing"""
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app


class TestBaseWidgets:
    """Tests for base widget components"""

    def test_loading_spinner_creation(self, qapp):
        """Test LoadingSpinner widget creation"""
        from gui.widgets.base_widgets import LoadingSpinner

        spinner = LoadingSpinner()
        assert spinner is not None
        spinner.close()

    def test_status_indicator_creation(self, qapp):
        """Test StatusIndicator widget creation"""
        from gui.widgets.base_widgets import StatusIndicator

        indicator = StatusIndicator()
        assert indicator is not None
        indicator.close()

    def test_status_indicator_states(self, qapp):
        """Test StatusIndicator state changes"""
        from gui.widgets.base_widgets import StatusIndicator

        indicator = StatusIndicator()

        # Test different states
        indicator.set_status(StatusIndicator.Status.IDLE)
        indicator.set_status(StatusIndicator.Status.ACTIVE)
        indicator.set_status(StatusIndicator.Status.SUCCESS)
        indicator.set_status(StatusIndicator.Status.ERROR)

        indicator.close()

    def test_collapsible_section(self, qapp):
        """Test CollapsibleSection widget"""
        from gui.widgets.base_widgets import CollapsibleSection
        from PyQt6.QtWidgets import QLabel

        section = CollapsibleSection(title="Test Section")
        section.get_content_layout().addWidget(QLabel("Test Content"))

        assert section is not None
        section.close()

    def test_tag_widget(self, qapp):
        """Test TagWidget creation and interaction"""
        from gui.widgets.base_widgets import TagWidget

        tag = TagWidget()
        tag.set_tags(["Python"])
        assert tag is not None
        assert tag.get_tags() == ["Python"]
        tag.close()

    def test_salary_range_slider(self, qapp):
        """Test SalaryRangeSlider widget"""
        from gui.widgets.base_widgets import SalaryRangeSlider

        slider = SalaryRangeSlider(min_value=0, max_value=200000)
        assert slider is not None

        # Test value setting
        slider.set_range(50000, 150000)
        min_val, max_val = slider.get_range()
        assert min_val >= 0
        assert max_val <= 200000

        slider.close()

    def test_match_score_gauge(self, qapp):
        """Test MatchScoreGauge widget"""
        from gui.widgets.base_widgets import MatchScoreGauge

        gauge = MatchScoreGauge()
        assert gauge is not None

        # Test score setting
        gauge.set_value(75)
        gauge.set_value(0)
        gauge.set_value(100)

        gauge.close()

    def test_card_widget(self, qapp):
        """Test Card widget"""
        from gui.widgets.base_widgets import Card

        card = Card()
        assert card is not None
        card.close()

    def test_badge_widget(self, qapp):
        """Test Badge widget"""
        from gui.widgets.base_widgets import Badge

        badge = Badge(text="New", variant="primary")
        assert badge is not None
        badge.close()


class TestSidebar:
    """Tests for Sidebar navigation"""

    def test_sidebar_creation(self, qapp):
        """Test Sidebar widget creation"""
        from gui.widgets.sidebar import Sidebar

        sidebar = Sidebar()
        assert sidebar is not None
        sidebar.close()

    def test_sidebar_navigation(self, qapp):
        """Test Sidebar navigation signals"""
        from gui.widgets.sidebar import Sidebar

        sidebar = Sidebar()

        # Track navigation changes
        nav_sections = []
        sidebar.navigation_changed.connect(lambda s: nav_sections.append(s))

        # Simulate navigation
        sidebar.set_current_section('jobs')
        sidebar.set_current_section('analytics')

        assert sidebar.get_current_section() in ['jobs', 'analytics']
        sidebar.close()

    def test_sidebar_user_data(self, qapp):
        """Test Sidebar user data display"""
        from gui.widgets.sidebar import Sidebar

        sidebar = Sidebar()

        user_data = {
            'name': 'Test User',
            'current_title': 'Software Engineer'
        }
        sidebar.set_user_data(user_data)

        sidebar.close()

    def test_sidebar_stats(self, qapp):
        """Test Sidebar quick stats"""
        from gui.widgets.sidebar import Sidebar

        sidebar = Sidebar()

        stats = {
            'jobs': 150,
            'applications': 25,
            'interviews': 5,
            'bookmarks': 30
        }
        sidebar.set_stats(stats)

        sidebar.close()


class TestJobDetailsPanel:
    """Tests for JobDetailsPanel"""

    def test_panel_creation(self, qapp):
        """Test JobDetailsPanel creation"""
        from gui.widgets.job_details_panel import JobDetailsPanel

        panel = JobDetailsPanel()
        assert panel is not None
        panel.close()

    def test_panel_set_job(self, qapp):
        """Test setting job in panel"""
        from gui.widgets.job_details_panel import JobDetailsPanel
        from core.database.models import Job, Company, Location

        panel = JobDetailsPanel()

        job = Job(
            title="Software Engineer",
            company=Company(name="Test Corp"),
            location=Location(city="San Francisco", country="USA"),
            description="Build software",
            url="https://example.com",
            source="LinkedIn",
            job_type=__import__("core.database.models", fromlist=["JobType"]).JobType.IT_PROGRAMMING
        )

        panel.set_job(job.to_dict())
        panel.close()


class TestAdvancedSearchWidget:
    """Tests for AdvancedSearchWidget"""

    def test_search_widget_creation(self, qapp):
        """Test AdvancedSearchWidget creation"""
        from gui.widgets.advanced_search_widget import AdvancedSearchWidget

        widget = AdvancedSearchWidget()
        assert widget is not None
        widget.close()

    def test_search_query_building(self, qapp):
        """Test building search query from widget"""
        from gui.widgets.advanced_search_widget import AdvancedSearchWidget

        widget = AdvancedSearchWidget()

        # Get search query
        if hasattr(widget, 'get_search_query'):
            query = widget.get_search_query()
            assert query is not None

        widget.close()


class TestAnalyticsDashboard:
    """Tests for AnalyticsDashboard"""

    def test_dashboard_creation(self, qapp):
        """Test AnalyticsDashboard creation"""
        from gui.widgets.analytics_dashboard import AnalyticsDashboard

        dashboard = AnalyticsDashboard()
        assert dashboard is not None
        dashboard.close()

    def test_stat_card(self, qapp):
        """Test StatCard widget"""
        from gui.widgets.analytics_dashboard import StatCard

        card = StatCard(
            title="Total Jobs",
            value="1,234",
            trend="+15%"
        )
        assert card is not None
        card.close()


class TestDialogs:
    """Tests for dialog windows"""

    def test_settings_dialog_creation(self, qapp):
        """Test SettingsDialog creation"""
        from gui.dialogs.settings_dialog import SettingsDialog

        dialog = SettingsDialog()
        assert dialog is not None
        dialog.close()

    def test_profile_wizard_creation(self, qapp):
        """Test ProfileWizard creation"""
        from gui.dialogs.profile_wizard import ProfileWizard

        wizard = ProfileWizard()
        assert wizard is not None
        wizard.close()

    def test_cv_optimizer_dialog_creation(self, qapp):
        """Test CVOptimizerDialog creation"""
        from gui.dialogs.cv_optimizer_dialog import CVOptimizerDialog

        dialog = CVOptimizerDialog()
        assert dialog is not None
        dialog.close()

    def test_application_tracker_dialog_creation(self, qapp):
        """Test ApplicationTrackerDialog creation"""
        from gui.dialogs.application_tracker_dialog import ApplicationTrackerDialog

        dialog = ApplicationTrackerDialog()
        assert dialog is not None
        dialog.close()

    def test_export_dialog_creation(self, qapp):
        """Test ExportDialog creation"""
        from gui.dialogs.export_dialog import ExportDialog

        dialog = ExportDialog()
        assert dialog is not None
        dialog.close()


class TestMainWindow:
    """Tests for MainWindow"""

    @patch('core.database.database_manager.DatabaseManager')
    def test_main_window_creation(self, mock_db, qapp):
        """Test MainWindow creation"""
        from gui.main_window import MainWindow

        mock_db.return_value = MagicMock()

        window = MainWindow()
        assert window is not None
        window.close()

    @patch('core.database.database_manager.DatabaseManager')
    def test_main_window_navigation(self, mock_db, qapp):
        """Test MainWindow navigation"""
        from gui.main_window import MainWindow

        mock_db.return_value = MagicMock()

        window = MainWindow()

        # Test navigation to different sections
        if hasattr(window, '_sidebar'):
            window._sidebar.set_current_section('dashboard')
            window._sidebar.set_current_section('jobs')
            window._sidebar.set_current_section('analytics')

        window.close()


class TestTheme:
    """Tests for theme system"""

    def test_theme_colors(self):
        """Test theme color definitions"""
        from gui.styles.theme import Theme, LIGHT_THEME, DARK_THEME

        # Test light theme colors exist
        assert LIGHT_THEME.primary is not None
        assert LIGHT_THEME.bg_primary is not None

        # Test dark theme colors exist
        assert DARK_THEME.primary is not None
        assert DARK_THEME.bg_primary is not None

    def test_theme_switching(self):
        """Test theme switching"""
        from gui.styles.theme import Theme

        # Set light theme
        Theme.set_theme("light")
        light_colors = Theme.get_colors()

        # Set dark theme
        Theme.set_theme("dark")
        dark_colors = Theme.get_colors()

        # Colors should be different
        assert light_colors.bg_primary != dark_colors.bg_primary

    def test_stylesheet_generation(self):
        """Test stylesheet generation"""
        from gui.styles.theme import StyleSheets

        # Test various stylesheets
        button_style = StyleSheets.get_button_style()
        assert isinstance(button_style, str)
        assert len(button_style) > 0

        input_style = StyleSheets.get_input_style()
        assert isinstance(input_style, str)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
