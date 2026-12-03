#!/usr/bin/env python3
"""
GUI Widgets Package

Provides custom reusable widgets for the application.
"""

from .base_widgets import (
    LoadingSpinner,
    StatusIndicator,
    CollapsibleSection,
    TagWidget,
    SalaryRangeSlider,
    MatchScoreGauge,
    Card,
    Badge,
    ProgressIndicator,
    FlowLayout
)

from .job_details_panel import JobDetailsPanel
from .advanced_search_widget import AdvancedSearchWidget
from .analytics_dashboard import (
    AnalyticsDashboard,
    StatCard,
    VerticalBarChart,
    FunnelProgressBar,
    SalaryHistogram
)

from .sidebar import Sidebar, NavButton, UserMiniCard, QuickStats, ScrapingStatus

__all__ = [
    # Base widgets
    'LoadingSpinner',
    'StatusIndicator',
    'CollapsibleSection',
    'TagWidget',
    'SalaryRangeSlider',
    'MatchScoreGauge',
    'Card',
    'Badge',
    'ProgressIndicator',
    'FlowLayout',
    # Job details
    'JobDetailsPanel',
    # Advanced search
    'AdvancedSearchWidget',
    # Analytics
    'AnalyticsDashboard',
    'StatCard',
    'VerticalBarChart',
    'FunnelProgressBar',
    'SalaryHistogram',
    # Sidebar
    'Sidebar',
    'NavButton',
    'UserMiniCard',
    'QuickStats',
    'ScrapingStatus'
]
