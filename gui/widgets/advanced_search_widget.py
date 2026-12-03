#!/usr/bin/env python3
"""
Modern Advanced Search Widget for Job Hunter Bot

Comprehensive search controls with modern glassmorphism design:
- Keywords with autocomplete
- Job type checkboxes
- Location selector with autocomplete
- Remote/Hybrid/On-site toggle
- Salary range slider
- Experience level dropdown
- Date posted filter
- Source selector
- Search presets
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QCheckBox, QGroupBox, QFrame,
    QCompleter, QFormLayout, QButtonGroup, QRadioButton,
    QScrollArea, QMenu, QInputDialog, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QStringListModel
from PyQt6.QtGui import QColor
from typing import Optional, Dict, Any, List
import json

from gui.widgets.base_widgets import (
    TagWidget, SalaryRangeSlider, CollapsibleSection
)
from core.utils.role_catalog import all_roles, ROLE_GROUPS
from core.utils.location_data import suggest as location_suggest, canonical_location
from gui.widgets.suggest_completer import attach_list_completer, attach_dynamic_completer
from gui.styles import icons
from gui.styles.theme import Theme, StyleSheets


class AdvancedSearchWidget(QWidget):
    """Modern advanced search widget with comprehensive filters"""

    search_requested = pyqtSignal(dict)  # Emits search query
    preset_saved = pyqtSignal(str, dict)  # Emits preset name and query
    preset_loaded = pyqtSignal(dict)  # Emits loaded preset

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        expanded: bool = False,
        presets: List[Dict] = None
    ):
        super().__init__(parent)

        self._presets = presets or []
        self._expanded = expanded

        self._setup_ui()

    def _setup_ui(self):
        """Setup the UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        c = Theme.get_colors()

        # Search card container
        search_card = QFrame()
        search_card.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 16px;
            }}
        """)

        # Add shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 20))
        shadow.setOffset(0, 4)
        search_card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(search_card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()

        title = QLabel("Find Your Dream Job")
        title.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 700;
            color: {c.text_primary};
            letter-spacing: -0.5px;
        """)
        header_layout.addWidget(title)

        header_layout.addStretch()

        # Toggle advanced button
        self._toggle_btn = QPushButton("  Filters")
        self._toggle_btn.setIcon(icons.icon("AdjustmentsHorizontal", Theme.get_colors().text_primary, 18, 1.7))
        self._toggle_btn.setIconSize(QSize(18, 18))
        self._toggle_btn.setCheckable(True)
        self._toggle_btn.setChecked(self._expanded)
        self._toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_btn.setStyleSheet(f"""
            QPushButton {{
                padding: 8px 16px;
                border: 1px solid {c.border_light};
                border-radius: 8px;
                background-color: {c.bg_secondary};
                color: {c.text_secondary};
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {c.bg_hover};
                border-color: {c.primary};
                color: {c.primary};
            }}
            QPushButton:checked {{
                background-color: {c.primary};
                border-color: {c.primary};
                color: {c.text_light};
            }}
        """)
        self._toggle_btn.clicked.connect(self._toggle_advanced)
        header_layout.addWidget(self._toggle_btn)

        card_layout.addLayout(header_layout)

        # Basic search bar
        basic_layout = QHBoxLayout()
        basic_layout.setSpacing(12)

        # Keywords input with icon
        self._keywords_input = QLineEdit()
        self._keywords_input.setPlaceholderText("Job title, keywords, or company...")
        self._keywords_input.addAction(icons.icon("MagnifyingGlass", Theme.get_colors().text_muted, 18, 1.6),
                                       QLineEdit.ActionPosition.LeadingPosition)
        self._keywords_input.setStyleSheet(f"""
            QLineEdit {{
                padding: 14px 18px;
                border: 1px solid {c.border_light};
                border-radius: 12px;
                background-color: {c.bg_tertiary};
                color: {c.text_primary};
                font-size: 14px;
            }}
            QLineEdit:hover {{
                border-color: {c.border_medium};
            }}
            QLineEdit:focus {{
                border-color: {c.primary};
                border-width: 2px;
                background-color: {c.bg_secondary};
                padding: 13px 17px;
            }}
        """)
        self._keywords_input.returnPressed.connect(self._on_search)

        # Add autocomplete
        keyword_suggestions = all_roles()
        attach_list_completer(self._keywords_input, keyword_suggestions)

        basic_layout.addWidget(self._keywords_input, 3)

        # Location input
        self._location_input = QLineEdit()
        self._location_input.setPlaceholderText("City, state, or 'Remote'")
        self._location_input.addAction(icons.icon("MapPin", Theme.get_colors().text_muted, 18, 1.6),
                                       QLineEdit.ActionPosition.LeadingPosition)
        self._location_input.setStyleSheet(f"""
            QLineEdit {{
                padding: 14px 18px;
                border: 1px solid {c.border_light};
                border-radius: 12px;
                background-color: {c.bg_tertiary};
                color: {c.text_primary};
                font-size: 14px;
            }}
            QLineEdit:hover {{
                border-color: {c.border_medium};
            }}
            QLineEdit:focus {{
                border-color: {c.primary};
                border-width: 2px;
                background-color: {c.bg_secondary};
                padding: 13px 17px;
            }}
        """)
        self._location_input.returnPressed.connect(self._on_search)

        attach_dynamic_completer(self._location_input, location_suggest)

        basic_layout.addWidget(self._location_input, 2)

        # Search button - prominent
        self._search_btn = QPushButton("  Search Jobs")
        self._search_btn.setIcon(icons.icon("MagnifyingGlass", "#ffffff", 18, 1.8))
        self._search_btn.setIconSize(QSize(18, 18))
        self._search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._search_btn.setStyleSheet(f"""
            QPushButton {{
                padding: 14px 28px;
                font-size: 14px;
                font-weight: 700;
                border: none;
                border-radius: 12px;
                background: {c.primary_gradient};
                color: {c.text_light};
                min-width: 140px;
            }}
            QPushButton:hover {{
                background: {c.primary_hover};
            }}
            QPushButton:pressed {{
                background: {c.primary_dark};
            }}
        """)
        self._search_btn.clicked.connect(self._on_search)
        basic_layout.addWidget(self._search_btn)

        card_layout.addLayout(basic_layout)

        # Advanced filters (collapsible)
        self._advanced_container = QWidget()
        self._advanced_container.setVisible(self._expanded)
        self._advanced_container.setStyleSheet("background: transparent;")
        advanced_layout = QVBoxLayout(self._advanced_container)
        advanced_layout.setContentsMargins(0, 0, 0, 0)
        advanced_layout.setSpacing(20)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background-color: {c.border_light};")
        advanced_layout.addWidget(sep)

        # Two-column layout
        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(32)

        # Left column
        left_column = QVBoxLayout()
        left_column.setSpacing(20)

        # Job Type
        type_group = self._create_filter_group("Job Type")
        type_layout = type_group.layout()

        self._job_type_checkboxes = {}
        job_types = [
            ('it', 'IT / Programming'),
            ('civil', 'Civil Engineering'),
            ('freelance', 'Freelance / Contract'),
            ('marketing', 'Digital Marketing'),
            ('other', 'Other')
        ]

        for type_id, type_name in job_types:
            cb = QCheckBox(type_name)
            cb.setChecked(False)   # none ticked = any type (a default filter hid non-IT results)
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            cb.setStyleSheet(self._get_checkbox_style())
            self._job_type_checkboxes[type_id] = cb
            type_layout.addWidget(cb)

        left_column.addWidget(type_group)

        # Work Location
        location_group = self._create_filter_group("Work Location")
        location_layout = location_group.layout()

        self._location_type_group = QButtonGroup(self)
        location_options = [
            ('any', 'Any'),
            ('remote', 'Remote Only'),
            ('hybrid', 'Hybrid'),
            ('onsite', 'On-site Only')
        ]

        self._location_type_radios = {}
        for loc_id, loc_name in location_options:
            rb = QRadioButton(loc_name)
            rb.setCursor(Qt.CursorShape.PointingHandCursor)
            rb.setStyleSheet(self._get_radio_style())
            self._location_type_group.addButton(rb)
            self._location_type_radios[loc_id] = rb
            location_layout.addWidget(rb)
            if loc_id == 'any':
                rb.setChecked(True)

        self._include_remote = QCheckBox("Also include remote / worldwide jobs")
        self._include_remote.setToolTip(
            "When you type a place, only jobs located there are kept. Tick this to also see remote jobs.")
        self._include_remote.setStyleSheet(self._get_checkbox_style())
        location_layout.addWidget(self._include_remote)
        left_column.addWidget(location_group)

        filters_layout.addLayout(left_column)

        # Right column
        right_column = QVBoxLayout()
        right_column.setSpacing(20)

        # Experience Level
        exp_group = self._create_filter_group("Experience Level")
        exp_layout = exp_group.layout()

        self._experience_combo = QComboBox()
        self._experience_combo.addItems([
            "Any Level",
            "Entry Level (0-2 years)",
            "Mid Level (3-5 years)",
            "Senior Level (6-10 years)",
            "Executive (10+ years)"
        ])
        self._experience_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._experience_combo.setStyleSheet(StyleSheets.get_combobox_style())
        exp_layout.addWidget(self._experience_combo)

        right_column.addWidget(exp_group)

        # Date Posted
        date_group = self._create_filter_group("Date Posted")
        date_layout = date_group.layout()

        self._date_combo = QComboBox()
        self._date_combo.addItems([
            "Any Time",
            "Past 24 Hours",
            "Past Week",
            "Past Month",
            "Past 3 Months"
        ])
        self._date_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._date_combo.setStyleSheet(StyleSheets.get_combobox_style())
        date_layout.addWidget(self._date_combo)

        right_column.addWidget(date_group)

        filters_layout.addLayout(right_column)

        advanced_layout.addLayout(filters_layout)

        # Salary Range - Full width
        salary_group = self._create_filter_group("Salary Range")
        salary_layout = salary_group.layout()

        self._salary_slider = SalaryRangeSlider(
            min_value=0,
            max_value=300000,
            step=5000
        )
        salary_layout.addWidget(self._salary_slider)

        advanced_layout.addWidget(salary_group)

        # Job Sources
        sources_section = CollapsibleSection(title="Job Sources", expanded=False)
        sources_layout = sources_section.get_content_layout()

        self._source_checkboxes = {}
        self._build_source_list(sources_layout, c)


        # Select all/none buttons
        source_btns = QHBoxLayout()
        select_all_btn = QPushButton("Select All")
        select_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        select_all_btn.setStyleSheet(StyleSheets.get_button_style("link"))
        select_all_btn.clicked.connect(self._select_all_sources)
        source_btns.addWidget(select_all_btn)

        select_none_btn = QPushButton("Select None")
        select_none_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        select_none_btn.setStyleSheet(StyleSheets.get_button_style("link"))
        select_none_btn.clicked.connect(self._select_no_sources)
        source_btns.addWidget(select_none_btn)

        source_btns.addStretch()
        sources_layout.addLayout(source_btns)

        advanced_layout.addWidget(sources_section)

        # Presets and actions
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(12)

        # Presets dropdown
        self._presets_btn = QPushButton("\u2630  Load Preset")
        self._presets_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._presets_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        self._presets_menu = QMenu()
        self._presets_menu.setStyleSheet(f"""
            QMenu {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 10px;
                padding: 8px;
            }}
            QMenu::item {{
                padding: 10px 20px;
                border-radius: 6px;
            }}
            QMenu::item:selected {{
                background-color: {c.bg_hover};
            }}
        """)
        self._presets_btn.setMenu(self._presets_menu)
        self._update_presets_menu()
        actions_layout.addWidget(self._presets_btn)

        # Save preset button
        save_preset_btn = QPushButton("\u2606  Save Preset")
        save_preset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_preset_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        save_preset_btn.clicked.connect(self._save_preset)
        actions_layout.addWidget(save_preset_btn)

        actions_layout.addStretch()

        # Clear filters
        clear_btn = QPushButton("Clear Filters")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.setStyleSheet(StyleSheets.get_button_style("ghost"))
        clear_btn.clicked.connect(self._clear_filters)
        actions_layout.addWidget(clear_btn)

        advanced_layout.addLayout(actions_layout)

        card_layout.addWidget(self._advanced_container)

        layout.addWidget(search_card)

    def _create_filter_group(self, title: str) -> QGroupBox:
        """Create a modern filter group"""
        c = Theme.get_colors()

        group = QGroupBox(title)
        group.setStyleSheet(f"""
            QGroupBox {{
                font-weight: 600;
                font-size: 13px;
                color: {c.text_primary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
                margin-top: 12px;
                padding: 20px 16px 16px 16px;
                background-color: {c.bg_tertiary};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 16px;
                top: 4px;
                padding: 0 8px;
                background-color: {c.bg_tertiary};
            }}
        """)

        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        return group

    def _get_checkbox_style(self) -> str:
        """Get modern checkbox style"""
        c = Theme.get_colors()
        return f"""
            QCheckBox {{
                spacing: 10px;
                font-size: 13px;
                color: {c.text_primary};
                padding: 6px 0;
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
            }}
        """

    def _get_radio_style(self) -> str:
        """Get modern radio button style"""
        c = Theme.get_colors()
        return f"""
            QRadioButton {{
                spacing: 10px;
                font-size: 13px;
                color: {c.text_primary};
                padding: 6px 0;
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

    def _toggle_advanced(self):
        """Toggle advanced filters visibility"""
        self._expanded = self._toggle_btn.isChecked()
        self._advanced_container.setVisible(self._expanded)
        self._toggle_btn.setText("  Hide Filters" if self._expanded else "  Filters")
        self._toggle_btn.setIcon(icons.icon("XMark" if self._expanded else "AdjustmentsHorizontal",
                                            "#ffffff" if self._expanded else Theme.get_colors().text_primary, 18, 1.7))

    def _on_search(self):
        """Emit search request"""
        query = self.get_search_query()
        self.search_requested.emit(query)

    def get_search_query(self) -> Dict[str, Any]:
        """Get the current search query"""
        # Job types
        selected_types = [
            type_id for type_id, cb in self._job_type_checkboxes.items()
            if cb.isChecked()
        ]

        # Location type
        location_type = 'any'
        for loc_id, rb in self._location_type_radios.items():
            if rb.isChecked():
                location_type = loc_id
                break

        # Experience
        exp_map = {
            0: None,
            1: (0, 2),
            2: (3, 5),
            3: (6, 10),
            4: (10, None)
        }
        exp_range = exp_map.get(self._experience_combo.currentIndex())

        # Date posted
        date_map = {
            0: None,
            1: 'day',
            2: 'week',
            3: 'month',
            4: 'quarter'
        }
        date_filter = date_map.get(self._date_combo.currentIndex())

        # Salary
        salary_min, salary_max = self._salary_slider.get_range()

        # Sources
        selected_sources = [
            source_id for source_id, cb in self._source_checkboxes.items()
            if cb.isChecked()
        ]

        return {
            'keywords': self._keywords_input.text().strip(),
            'location': canonical_location(self._location_input.text().strip()),
            'job_types': selected_types,
            'location_type': location_type,
            'include_remote': self._include_remote.isChecked(),
            'experience_min': exp_range[0] if exp_range else None,
            'experience_max': exp_range[1] if exp_range else None,
            'date_posted': date_filter,
            'salary_min': salary_min if salary_min > 0 else None,
            'salary_max': salary_max if salary_max < 300000 else None,
            'sources': selected_sources
        }

    def set_search_query(self, query: Dict[str, Any]):
        """Set search query from dict"""
        # Keywords and location
        self._keywords_input.setText(query.get('keywords', ''))
        self._location_input.setText(query.get('location', ''))

        # Job types
        selected_types = query.get('job_types', [])
        for type_id, cb in self._job_type_checkboxes.items():
            cb.setChecked(type_id in selected_types)

        # Location type
        self._include_remote.setChecked(bool(query.get('include_remote')))
        location_type = query.get('location_type', 'any')
        if location_type in self._location_type_radios:
            self._location_type_radios[location_type].setChecked(True)

        # Experience
        exp_min = query.get('experience_min')
        if exp_min is None:
            self._experience_combo.setCurrentIndex(0)
        elif exp_min <= 2:
            self._experience_combo.setCurrentIndex(1)
        elif exp_min <= 5:
            self._experience_combo.setCurrentIndex(2)
        elif exp_min <= 10:
            self._experience_combo.setCurrentIndex(3)
        else:
            self._experience_combo.setCurrentIndex(4)

        # Date posted
        date_map = {
            None: 0, 'day': 1, 'week': 2, 'month': 3, 'quarter': 4
        }
        self._date_combo.setCurrentIndex(date_map.get(query.get('date_posted'), 0))

        # Salary
        salary_min = query.get('salary_min', 0) or 0
        salary_max = query.get('salary_max', 300000) or 300000
        self._salary_slider.set_range(salary_min, salary_max)

        # Sources
        selected_sources = query.get('sources', [])
        if selected_sources:
            for source_id, cb in self._source_checkboxes.items():
                cb.setChecked(source_id in selected_sources and cb.isEnabled())
        else:
            self._select_default_sources()

    def _clear_filters(self):
        """Clear all filters"""
        self._keywords_input.clear()
        self._location_input.clear()

        for cb in self._job_type_checkboxes.values():
            cb.setChecked(False)

        self._location_type_radios['any'].setChecked(True)
        self._include_remote.setChecked(False)
        self._experience_combo.setCurrentIndex(0)
        self._date_combo.setCurrentIndex(0)
        self._salary_slider.set_range(0, 300000)

        for cb in self._source_checkboxes.values():
            cb.setChecked(True)

    # status -> (label, color attr)
    _STATUS_TEXT = {
        'live': 'live', 'limited': 'remote only', 'key': 'free key', 'blocked': 'often blocked',
        'account': 'your login',
    }

    def _build_source_list(self, parent_layout, c):
        """Grouped, status-labelled source picker driven by the source catalog"""
        from core.scrapers.source_catalog import SOURCES, CATEGORIES
        self._source_info = {}
        status_color = {'live': c.success, 'limited': c.info, 'key': c.warning, 'blocked': c.text_muted,
                        'account': c.primary}
        for category in CATEGORIES:
            members = [src for src in SOURCES if src.category == category]
            if not members:
                continue
            heading = QLabel(category.upper())
            heading.setStyleSheet(
                f"color: {c.text_muted}; font-size: 11px; font-weight: 700; "
                f"letter-spacing: 1px; padding-top: 10px; background: transparent;")
            parent_layout.addWidget(heading)
            for src in members:
                row = QWidget()
                row.setObjectName("source_row")
                row.setStyleSheet("QWidget#source_row { background: transparent; border: none; }")
                row_layout = QHBoxLayout(row)
                row_layout.setContentsMargins(0, 0, 0, 0)
                row_layout.setSpacing(12)
                cb = QCheckBox(src.name)
                cb.setMinimumWidth(190)
                cb.setCursor(Qt.CursorShape.PointingHandCursor)
                cb.setStyleSheet(self._get_checkbox_style())
                badge = QLabel(self._STATUS_TEXT[src.status])
                badge.setMinimumWidth(90)
                badge.setStyleSheet(
                    f"color: {status_color[src.status]}; font-size: 11px; font-weight: 600; "
                    f"background: transparent;")
                note = QLabel(src.note)
                note.setStyleSheet(f"color: {c.text_muted}; font-size: 11px; background: transparent;")
                note.setWordWrap(True)
                row_layout.addWidget(cb)
                row_layout.addWidget(badge)
                row_layout.addWidget(note, 1)
                parent_layout.addWidget(row)
                self._source_checkboxes[src.id] = cb
                self._source_info[src.id] = src
        self.refresh_source_availability()

    def refresh_source_availability(self):
        """Enable key-based sources only once their key exists (call after Settings change)"""
        for source_id, cb in self._source_checkboxes.items():
            src = self._source_info[source_id]
            was_available = cb.isEnabled()
            cb.setEnabled(src.available)
            if not src.available:
                cb.setChecked(False)
                if src.status == "account":
                    cb.setToolTip("Not connected. Connect it (Tools \u2192 Connect Accounts) or use the browser extension on this site instead.")
                else:
                    cb.setToolTip(f"Needs a free API key: set {', '.join(src.env_vars)} in Settings \u2192 API.\n{src.key_url}")
            else:
                cb.setToolTip(src.note)
                if not was_available and src.default:
                    cb.setChecked(True)   # key was just added
            if src.available and not cb.isChecked() and src.default and not getattr(self, '_sources_initialized', False):
                cb.setChecked(True)
        self._sources_initialized = True

    def _select_default_sources(self):
        for source_id, cb in self._source_checkboxes.items():
            src = self._source_info[source_id]
            cb.setChecked(src.default and src.available)

    def _select_all_sources(self):
        """Select all available sources"""
        for cb in self._source_checkboxes.values():
            cb.setChecked(cb.isEnabled())

    def _select_no_sources(self):
        """Deselect all sources"""
        for cb in self._source_checkboxes.values():
            cb.setChecked(False)

    def _save_preset(self):
        """Save current query as preset"""
        name, ok = QInputDialog.getText(
            self, "Save Preset",
            "Enter a name for this search preset:"
        )
        if ok and name:
            query = self.get_search_query()
            preset = {'name': name, 'query': query}
            self._presets.append(preset)
            self._update_presets_menu()
            self.preset_saved.emit(name, query)

    def _add_roles_menu(self):
        """"Browse roles by field": pick a role to fill the keywords box"""
        roles_menu = self._presets_menu.addMenu("Browse roles by field")
        for group, roles in ROLE_GROUPS.items():
            sub = roles_menu.addMenu(group)
            for role in roles:
                action = sub.addAction(role)
                action.triggered.connect(lambda checked=False, r=role: self._keywords_input.setText(r))
        self._presets_menu.addSeparator()

    def _update_presets_menu(self):
        """Update presets dropdown menu"""
        self._presets_menu.clear()
        self._add_roles_menu()

        c = Theme.get_colors()

        if not self._presets:
            action = self._presets_menu.addAction("No presets saved")
            action.setEnabled(False)
            return

        for preset in self._presets:
            action = self._presets_menu.addAction(preset['name'])
            action.triggered.connect(
                lambda checked, p=preset: self._load_preset(p)
            )

        self._presets_menu.addSeparator()

        clear_action = self._presets_menu.addAction("Clear All Presets")
        clear_action.triggered.connect(self._clear_presets)

    def _load_preset(self, preset: Dict):
        """Load a preset"""
        self.set_search_query(preset['query'])
        self.preset_loaded.emit(preset['query'])

    def _clear_presets(self):
        """Clear all presets"""
        self._presets = []
        self._update_presets_menu()

    def set_presets(self, presets: List[Dict]):
        """Set presets"""
        self._presets = presets
        self._update_presets_menu()

    def get_presets(self) -> List[Dict]:
        """Get all presets"""
        return self._presets.copy()

    def expand(self):
        """Expand advanced filters"""
        if not self._expanded:
            self._toggle_btn.setChecked(True)
            self._toggle_advanced()

    def collapse(self):
        """Collapse advanced filters"""
        if self._expanded:
            self._toggle_btn.setChecked(False)
            self._toggle_advanced()
