#!/usr/bin/env python3
"""
Settings Dialog for Job Hunter Bot - Stitch Design System

Provides configuration options with sidebar navigation:
- General settings
- API Configuration
- Scraper Management
- Notifications
- Data management
"""

from PyQt6.QtWidgets import (
    QTimeEdit,
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QCheckBox, QSpinBox, QGroupBox,
    QStackedWidget, QFileDialog, QListWidget, QListWidgetItem,
    QMessageBox, QFormLayout, QSlider, QFrame, QScrollArea,
    QSizePolicy
)
from PyQt6.QtCore import Qt, QSize, QTime, pyqtSignal
from typing import Optional, Dict, Any
import os
import json

from gui.dialogs.base_dialog import BaseDialog
from gui.styles import icons
from gui.styles.theme import Theme, StyleSheets


class SettingsNavButton(QPushButton):
    """Navigation button for settings sidebar"""

    def __init__(self, text: str, icon: str = "", parent=None):
        super().__init__(parent)
        self._icon_name = icon                       # Heroicon name
        self.setText(f"  {text}")
        self.setIconSize(QSize(18, 18))
        self.setCheckable(True)
        self.setFixedHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style(False)

    def set_active(self, active: bool):
        self.setChecked(active)
        self._update_style(active)

    def _update_style(self, active: bool):
        c = Theme.get_colors()
        if self._icon_name:
            self.setIcon(icons.icon(self._icon_name, c.primary if active else c.text_secondary, 18, 1.6))
        if active:
            self.setStyleSheet(f"""
                QPushButton {{
                    text-align: left;
                    padding: 0 16px;
                    border: none;
                    border-radius: 10px;
                    background-color: {Theme.tint(c.primary, 0.09)};
                    color: {c.primary};
                    font-size: 14px;
                    font-weight: 600;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    text-align: left;
                    padding: 0 16px;
                    border: none;
                    border-radius: 10px;
                    background-color: transparent;
                    color: {c.text_secondary};
                    font-size: 14px;
                    font-weight: 500;
                }}
                QPushButton:hover {{
                    background-color: {c.bg_hover};
                    color: {c.text_primary};
                }}
            """)


class SettingsDialog(BaseDialog):
    """Settings dialog with sidebar navigation - Stitch Design"""

    settings_changed = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None, settings: Dict[str, Any] = None):
        super().__init__(
            parent=parent,
            title="Settings",
            width=900,
            height=650
        )

        self._settings = settings or {}
        self._load_default_settings()

        c = Theme.get_colors()

        # Main layout - sidebar + content
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet(f"""
            .QWidget {{
                background-color: {c.bg_secondary};
                border-right: 1px solid {c.border_light};
            }}
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 20, 12, 20)
        sidebar_layout.setSpacing(4)

        # Sidebar header
        sidebar_title = QLabel("Settings")
        sidebar_title.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 20px;
            font-weight: 700;
            padding: 8px 8px 16px 8px;
        """)
        sidebar_layout.addWidget(sidebar_title)

        # Navigation buttons
        self._nav_buttons = {}
        nav_items = [
            ('general', 'General', 'Cog6Tooth'),
            ('api', 'API & Alerts', 'ShieldCheck'),
            ('scraping', 'Sources', 'MagnifyingGlass'),
            ('notifications', 'Notifications', 'Bell'),
            ('data', 'Data & Storage', 'Cloud'),
        ]

        for section_id, name, icon in nav_items:
            btn = SettingsNavButton(name, icon)
            btn.clicked.connect(lambda checked, s=section_id: self._on_nav_click(s))
            self._nav_buttons[section_id] = btn
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()

        # Version info
        version_label = QLabel("Version 1.0.0")
        version_label.setStyleSheet(f"""
            color: {c.text_muted};
            font-size: 11px;
            padding: 8px;
        """)
        sidebar_layout.addWidget(version_label)

        main_layout.addWidget(sidebar)

        # Content area
        content_container = QWidget()
        content_container.setStyleSheet(f".QWidget {{ background-color: {c.bg_primary}; }}")
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(20)

        # Stacked widget for different sections
        self._stack = QStackedWidget()

        # Create section pages
        self._create_general_page()
        self._create_api_page()
        self._create_scraping_page()
        self._create_notifications_page()
        self._create_data_page()

        content_layout.addWidget(self._stack, 1)

        # Footer with buttons
        footer = QWidget()
        footer.setStyleSheet(f"background-color: transparent;")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(0, 16, 0, 0)

        footer_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        cancel_btn.clicked.connect(self.close)
        footer_layout.addWidget(cancel_btn)

        save_btn = QPushButton("Save Changes")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        save_btn.clicked.connect(self._save_settings)
        footer_layout.addWidget(save_btn)

        content_layout.addWidget(footer)

        main_layout.addWidget(content_container, 1)

        self.get_content_layout().addWidget(main_widget)

        # Set initial section
        self._nav_buttons['general'].set_active(True)
        self._stack.setCurrentIndex(0)

    def _on_nav_click(self, section: str):
        """Handle navigation click"""
        section_map = {
            'general': 0,
            'api': 1,
            'scraping': 2,
            'notifications': 3,
            'data': 4
        }

        for btn_section, btn in self._nav_buttons.items():
            btn.set_active(btn_section == section)

        self._stack.setCurrentIndex(section_map.get(section, 0))

    def _load_default_settings(self):
        """Load default settings"""
        defaults = {
            'api_keys': {
                'openai': '',
                'google': '',
                'jooble': '',
                'adzuna_app_id': '',
                'adzuna_app_key': '',
                'reliefweb': '',
                'telegram_token': '',
                'telegram_chat_id': '',
            },
            'email': {
                'enabled': False,
                'host': 'imap.gmail.com',
                'user': '',
                'password': '',
            },
            'scraping': {
                'enabled_scrapers': ['linkedin', 'indeed', 'glassdoor'],
                'rate_limit': 2.0,
                'max_results_per_source': 50,
                'timeout': 30,
                'retry_attempts': 3,
            },
            'notifications': {
                'email_enabled': False,
                'email_address': '',
                'desktop_enabled': True,
                'notify_new_jobs': True,
                'notify_applications': True,
                'daily_digest': False,
            },
            'display': {
                'theme': 'dark',
                'font_size': 14,
                'compact_mode': False,
                'show_salary': True,
                'show_match_score': True,
            },
            'data': {
                'database_path': 'data/job_hunter.db',
                'auto_backup': True,
                'backup_interval_days': 7,
                'cleanup_old_jobs_days': 90,
            }
        }

        for key, value in defaults.items():
            if key not in self._settings:
                self._settings[key] = value
            elif isinstance(value, dict):
                for subkey, subvalue in value.items():
                    if subkey not in self._settings[key]:
                        self._settings[key][subkey] = subvalue

    def _create_section_header(self, title: str, desc: str) -> QWidget:
        """Create a section header"""
        c = Theme.get_colors()

        header = QWidget()
        header.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 16)
        layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            color: {c.text_primary};
            font-size: 24px;
            font-weight: 700;
        """)
        layout.addWidget(title_label)

        desc_label = QLabel(desc)
        desc_label.setStyleSheet(f"""
            color: {c.text_secondary};
            font-size: 14px;
        """)
        layout.addWidget(desc_label)

        return header

    def _create_settings_card(self, title: str = None) -> QFrame:
        """Create a settings card"""
        c = Theme.get_colors()

        card = QFrame()
        card.setStyleSheet(f"""
            .QFrame {{
                background-color: {c.bg_secondary};
                border: 1px solid {c.border_light};
                border-radius: 12px;
            }}
        """)

        return card

    def _create_general_page(self):
        """Create general settings page"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        layout.addWidget(self._create_section_header(
            "General",
            "Configure display and general preferences"
        ))

        # Theme card
        theme_card = self._create_settings_card()
        theme_layout = QVBoxLayout(theme_card)
        theme_layout.setContentsMargins(20, 20, 20, 20)
        theme_layout.setSpacing(16)

        theme_header = QLabel("Appearance")
        theme_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        theme_layout.addWidget(theme_header)

        # Theme selector
        theme_row = QHBoxLayout()
        theme_label = QLabel("Theme")
        theme_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        theme_row.addWidget(theme_label)

        theme_row.addStretch()

        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Paksoft (default)", "paksoft")
        self._theme_combo.addItem("Dark", "dark")
        self._theme_combo.addItem("Light", "light")
        current_theme = self._settings['display'].get('theme_choice', 'paksoft')
        self._theme_combo.setCurrentIndex(max(0, self._theme_combo.findData(current_theme)))
        self._theme_combo.setStyleSheet(StyleSheets.get_combobox_style())
        self._theme_combo.setFixedWidth(200)
        theme_row.addWidget(self._theme_combo)

        theme_layout.addLayout(theme_row)

        # Font size
        font_row = QHBoxLayout()
        font_label = QLabel("Font Size")
        font_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        font_row.addWidget(font_label)

        font_row.addStretch()

        self._font_size_spin = QSpinBox()
        self._font_size_spin.setRange(10, 20)
        self._font_size_spin.setValue(self._settings['display'].get('font_size', 14))
        self._font_size_spin.setSuffix(" px")
        self._font_size_spin.setStyleSheet(StyleSheets.get_spinbox_style())
        self._font_size_spin.setFixedWidth(100)
        font_row.addWidget(self._font_size_spin)

        theme_layout.addLayout(font_row)

        layout.addWidget(theme_card)

        # Display options card
        display_card = self._create_settings_card()
        display_layout = QVBoxLayout(display_card)
        display_layout.setContentsMargins(20, 20, 20, 20)
        display_layout.setSpacing(16)

        display_header = QLabel("Display Options")
        display_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        display_layout.addWidget(display_header)

        self._compact_mode = self._create_toggle_row(
            "Compact Mode",
            "Use smaller spacing throughout the app",
            self._settings['display'].get('compact_mode', False)
        )
        display_layout.addWidget(self._compact_mode)

        self._show_salary = self._create_toggle_row(
            "Show Salary Information",
            "Display salary ranges in job listings",
            self._settings['display'].get('show_salary', True)
        )
        display_layout.addWidget(self._show_salary)

        self._show_match_score = self._create_toggle_row(
            "Show Match Scores",
            "Display AI match scores for jobs",
            self._settings['display'].get('show_match_score', True)
        )
        display_layout.addWidget(self._show_match_score)

        layout.addWidget(display_card)

        layout.addStretch()
        self._add_page(page)

    def _add_page(self, page: QWidget):
        """Add a settings page inside a scroll area so content is never squashed"""
        page.setMinimumHeight(page.sizeHint().height())
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setWidget(page)
        self._stack.addWidget(scroll)

    def _create_toggle_row(self, title: str, desc: str, checked: bool) -> QWidget:
        """Create a toggle row with title and description"""
        c = Theme.get_colors()

        row = QWidget()
        row.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(16)

        text_widget = QWidget()
        text_widget.setStyleSheet("background: transparent;")
        text_layout = QVBoxLayout(text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {c.text_primary}; font-size: 14px; font-weight: 500;")
        text_layout.addWidget(title_label)

        desc_label = QLabel(desc)
        desc_label.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        text_layout.addWidget(desc_label)

        layout.addWidget(text_widget, 1)

        toggle = QCheckBox()
        toggle.setChecked(checked)
        toggle.setStyleSheet(f"""
            QCheckBox::indicator {{
                width: 44px;
                height: 24px;
                border-radius: 12px;
                background-color: {c.bg_tertiary};
            }}
            QCheckBox::indicator:checked {{
                background-color: {c.primary};
            }}
        """)
        layout.addWidget(toggle)

        row.toggle = toggle
        return row

    def _create_api_page(self):
        """Create API configuration page - Stitch style"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        layout.addWidget(self._create_section_header(
            "API Configuration",
            "Manage your API keys and integrations"
        ))

        # OpenAI card
        openai_card = self._create_settings_card()
        openai_layout = QVBoxLayout(openai_card)
        openai_layout.setContentsMargins(20, 20, 20, 20)
        openai_layout.setSpacing(16)

        openai_header = QHBoxLayout()
        openai_title = QLabel("OpenAI API")
        openai_title.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        openai_header.addWidget(openai_title)

        openai_header.addStretch()

        self._openai_status = QLabel("Not configured")
        self._openai_status.setStyleSheet(f"""
            color: {c.warning};
            font-size: 12px;
            padding: 4px 12px;
            background-color: {c.warning}20;
            border-radius: 6px;
        """)
        openai_header.addWidget(self._openai_status)

        openai_layout.addLayout(openai_header)

        openai_desc = QLabel("Required for CV optimization and AI-powered features")
        openai_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        openai_layout.addWidget(openai_desc)

        # API key input
        key_layout = QHBoxLayout()
        self._openai_key_input = QLineEdit()
        self._openai_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._openai_key_input.setPlaceholderText("sk-...")
        self._openai_key_input.setText(self._settings['api_keys'].get('openai', ''))
        self._openai_key_input.setStyleSheet(StyleSheets.get_input_style())
        key_layout.addWidget(self._openai_key_input)

        validate_btn = QPushButton("Validate")
        validate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        validate_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        validate_btn.clicked.connect(self._validate_openai_key)
        key_layout.addWidget(validate_btn)

        openai_layout.addLayout(key_layout)

        # Update status if key exists
        if self._settings['api_keys'].get('openai'):
            self._openai_status.setText("Configured")
            self._openai_status.setStyleSheet(f"""
                color: {c.success};
                font-size: 12px;
                padding: 4px 12px;
                background-color: {c.success}20;
                border-radius: 6px;
            """)

        layout.addWidget(openai_card)

        # Job source API keys (free) - these unlock the aggregator sources
        sources_card = self._create_settings_card()
        sources_layout = QVBoxLayout(sources_card)
        sources_layout.setContentsMargins(20, 20, 20, 20)
        sources_layout.setSpacing(12)
        sources_title = QLabel("Job source API keys (free)")
        sources_title.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.text_primary};")
        sources_layout.addWidget(sources_title)
        sources_desc = QLabel(
            "Jooble is strongest for US searches (weak abroad, no Turkey) \u2013 free key at jooble.org/api/about. "
            "Adzuna covers UK/US/EU/AU/CA/IN (no Turkey) \u2013 free keys at developer.adzuna.com.")
        sources_desc.setWordWrap(True)
        sources_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        sources_layout.addWidget(sources_desc)
        self._source_key_inputs = {}
        for key_id, label, placeholder in [
            ('jooble', 'Jooble API key', 'xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx'),
            ('adzuna_app_id', 'Adzuna app ID', '8 characters'),
            ('adzuna_app_key', 'Adzuna app key', '32 characters'),
            ('reliefweb', 'ReliefWeb app name (apidoc.reliefweb.int/#appname)', 'the name ReliefWeb approved for you'),
        ]:
            field_label = QLabel(label)
            field_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; font-weight: 600;")
            sources_layout.addWidget(field_label)
            field = QLineEdit()
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setPlaceholderText(placeholder)
            field.setText(self._settings['api_keys'].get(key_id, ''))
            field.setStyleSheet(StyleSheets.get_input_style())
            sources_layout.addWidget(field)
            self._source_key_inputs[key_id] = field
        layout.addWidget(sources_card)

        # Telegram alerts for saved searches
        tg_card = self._create_settings_card()
        tg_layout = QVBoxLayout(tg_card)
        tg_layout.setContentsMargins(20, 20, 20, 20)
        tg_layout.setSpacing(10)
        tg_title = QLabel("Telegram alerts")
        tg_title.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.text_primary};")
        tg_layout.addWidget(tg_title)
        tg_desc = QLabel(
            "Get a message when a saved search finds new jobs.\n"
            "1) In Telegram open @BotFather \u2192 /newbot \u2192 copy the token.\n"
            "2) Open your new bot and press Start (send it any message).\n"
            "3) Paste the token here, press Detect chat ID, then Send test.")
        tg_desc.setWordWrap(True)
        tg_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        tg_layout.addWidget(tg_desc)
        self._tg_token = QLineEdit()
        self._tg_token.setEchoMode(QLineEdit.EchoMode.Password)
        self._tg_token.setPlaceholderText("Bot token  (123456:ABC...)")
        self._tg_token.setText(self._settings['api_keys'].get('telegram_token', ''))
        self._tg_token.setStyleSheet(StyleSheets.get_input_style())
        tg_layout.addWidget(self._tg_token)
        self._tg_chat = QLineEdit()
        self._tg_chat.setPlaceholderText("Chat ID  (filled by Detect chat ID)")
        self._tg_chat.setText(self._settings['api_keys'].get('telegram_chat_id', ''))
        self._tg_chat.setStyleSheet(StyleSheets.get_input_style())
        tg_layout.addWidget(self._tg_chat)
        tg_row = QHBoxLayout()
        detect_btn = QPushButton("Detect chat ID")
        detect_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        detect_btn.clicked.connect(self._telegram_detect)
        test_btn = QPushButton("Send test message")
        test_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        test_btn.clicked.connect(self._telegram_test)
        tg_row.addWidget(detect_btn)
        tg_row.addWidget(test_btn)
        tg_row.addStretch()
        tg_layout.addLayout(tg_row)
        self._tg_status = QLabel("")
        self._tg_status.setWordWrap(True)
        self._tg_status.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        tg_layout.addWidget(self._tg_status)

        # Daily digest
        digest_cfg = self._settings.get('digest', {})
        digest_row = QHBoxLayout()
        self._digest_enabled = QCheckBox("Send me a daily digest at")
        self._digest_enabled.setChecked(bool(digest_cfg.get('enabled', True)))
        self._digest_enabled.setStyleSheet(StyleSheets.get_checkbox_style())
        self._digest_enabled.setToolTip("One Telegram message: jobs to apply to today, follow-ups due, and your top "
                                        "matches. If the app was closed, it is sent when you next open it.")
        self._digest_time = QTimeEdit()
        self._digest_time.setDisplayFormat("HH:mm")
        self._digest_time.setTime(QTime.fromString(digest_cfg.get('time', '09:00'), "HH:mm"))
        self._digest_time.setFixedWidth(90)
        self._digest_time.setStyleSheet(StyleSheets.get_input_style())
        digest_row.addWidget(self._digest_enabled)
        digest_row.addWidget(self._digest_time)
        digest_row.addStretch()
        tg_layout.addLayout(digest_row)
        digest_note = QLabel("Includes jobs to apply to, follow-ups due and your top Review Inbox matches. "
                             "Use Tools \u2192 Send digest now to preview it.")
        digest_note.setWordWrap(True)
        digest_note.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        tg_layout.addWidget(digest_note)
        self._weekly_enabled = QCheckBox("Also send a weekly report on Mondays (applications, response rate, best sources)")
        self._weekly_enabled.setChecked(bool(digest_cfg.get('weekly', True)))
        self._weekly_enabled.setStyleSheet(StyleSheets.get_checkbox_style())
        tg_layout.addWidget(self._weekly_enabled)
        layout.addWidget(tg_card)

        # Job-alert emails
        mail_card = self._create_settings_card()
        mail_layout = QVBoxLayout(mail_card)
        mail_layout.setContentsMargins(20, 20, 20, 20)
        mail_layout.setSpacing(10)
        mail_title = QLabel("Job-alert emails")
        mail_title.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.text_primary};")
        mail_layout.addWidget(mail_title)
        mail_desc = QLabel(
            "Turn on job alerts on LinkedIn, Kariyer.net, Upwork, Indeed\u2026 The app reads those emails every "
            "15 minutes, adds the jobs to your Inbox and alerts you on Telegram. It only opens mail from job sites, "
            "read-only (nothing is marked read, moved or deleted), and never keeps the email text.\n"
            "Gmail: turn on 2-Step Verification, then create an App password at myaccount.google.com/apppasswords.")
        mail_desc.setWordWrap(True)
        mail_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        mail_layout.addWidget(mail_desc)
        email_cfg = self._settings.get('email', {})
        self._mail_enabled = QCheckBox("Read my job-alert emails")
        self._mail_enabled.setChecked(bool(email_cfg.get('enabled')))
        self._mail_enabled.setStyleSheet(StyleSheets.get_checkbox_style())
        mail_layout.addWidget(self._mail_enabled)
        self._mail_host = QLineEdit(email_cfg.get('host', 'imap.gmail.com'))
        self._mail_host.setPlaceholderText("IMAP server, e.g. imap.gmail.com")
        self._mail_host.setStyleSheet(StyleSheets.get_input_style())
        mail_layout.addWidget(self._mail_host)
        self._mail_user = QLineEdit(email_cfg.get('user', ''))
        self._mail_user.setPlaceholderText("Your email address")
        self._mail_user.setStyleSheet(StyleSheets.get_input_style())
        mail_layout.addWidget(self._mail_user)
        self._mail_pass = QLineEdit(email_cfg.get('password', ''))
        self._mail_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self._mail_pass.setPlaceholderText("App password (not your normal password)")
        self._mail_pass.setStyleSheet(StyleSheets.get_input_style())
        mail_layout.addWidget(self._mail_pass)
        mail_test = QPushButton("Test connection")
        mail_test.setStyleSheet(StyleSheets.get_button_style("secondary"))
        mail_test.clicked.connect(self._email_test)
        mail_row = QHBoxLayout()
        mail_row.addWidget(mail_test)
        mail_row.addStretch()
        mail_layout.addLayout(mail_row)
        self._mail_status = QLabel("")
        self._mail_status.setWordWrap(True)
        self._mail_status.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        mail_layout.addWidget(self._mail_status)
        layout.addWidget(mail_card)

        # Integration tip
        tip_label = QLabel("Tip: You can also set the OPENAI_API_KEY environment variable")
        tip_label.setStyleSheet(f"color: {c.text_muted}; font-size: 12px; font-style: italic;")
        layout.addWidget(tip_label)

        layout.addStretch()
        self._add_page(page)

    def _create_scraping_page(self):
        """Create scraper management page - Stitch style"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        layout.addWidget(self._create_section_header(
            "Scraper Management",
            "Configure job sources and scraping behavior"
        ))

        # Enabled scrapers card
        scrapers_card = self._create_settings_card()
        scrapers_layout = QVBoxLayout(scrapers_card)
        scrapers_layout.setContentsMargins(20, 20, 20, 20)
        scrapers_layout.setSpacing(16)

        scrapers_header = QLabel("Job Sources")
        scrapers_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        scrapers_layout.addWidget(scrapers_header)

        # Scraper toggles
        self._scraper_toggles = {}
        scrapers = [
            ('linkedin', 'LinkedIn', True),
            ('indeed', 'Indeed', True),
            ('glassdoor', 'Glassdoor', True),
            ('dice', 'Dice', False),
            ('remoteok', 'RemoteOK', False),
            ('upwork', 'Upwork', False),
        ]

        enabled = self._settings['scraping'].get('enabled_scrapers', [])

        for scraper_id, name, default_enabled in scrapers:
            toggle_row = self._create_scraper_toggle(
                name,
                f"Enable {name} job scraping",
                scraper_id in enabled
            )
            self._scraper_toggles[scraper_id] = toggle_row.toggle
            scrapers_layout.addWidget(toggle_row)

        layout.addWidget(scrapers_card)

        # Rate limiting card
        rate_card = self._create_settings_card()
        rate_layout = QVBoxLayout(rate_card)
        rate_layout.setContentsMargins(20, 20, 20, 20)
        rate_layout.setSpacing(16)

        rate_header = QLabel("Rate Limiting")
        rate_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        rate_layout.addWidget(rate_header)

        # Rate limit slider
        rate_row = QHBoxLayout()
        rate_label = QLabel("Request Delay")
        rate_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        rate_row.addWidget(rate_label)

        rate_row.addStretch()

        self._rate_limit_spin = QSpinBox()
        self._rate_limit_spin.setRange(1, 10)
        self._rate_limit_spin.setValue(int(self._settings['scraping'].get('rate_limit', 2)))
        self._rate_limit_spin.setSuffix(" sec")
        self._rate_limit_spin.setStyleSheet(StyleSheets.get_spinbox_style())
        self._rate_limit_spin.setFixedWidth(100)
        rate_row.addWidget(self._rate_limit_spin)

        rate_layout.addLayout(rate_row)

        # Max results
        max_row = QHBoxLayout()
        max_label = QLabel("Max Results Per Source")
        max_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        max_row.addWidget(max_label)

        max_row.addStretch()

        self._max_results_spin = QSpinBox()
        self._max_results_spin.setRange(10, 200)
        self._max_results_spin.setValue(self._settings['scraping'].get('max_results_per_source', 50))
        self._max_results_spin.setStyleSheet(StyleSheets.get_spinbox_style())
        self._max_results_spin.setFixedWidth(100)
        max_row.addWidget(self._max_results_spin)

        rate_layout.addLayout(max_row)

        layout.addWidget(rate_card)

        layout.addStretch()
        self._add_page(page)

    def _create_scraper_toggle(self, title: str, desc: str, checked: bool) -> QWidget:
        """Create a scraper toggle row with status indicator"""
        c = Theme.get_colors()

        row = QWidget()
        row.setStyleSheet("background: transparent;")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(16)

        # Status indicator
        status = QLabel("●")
        status.setFixedWidth(16)
        status.setStyleSheet(f"color: {c.success if checked else c.text_muted}; font-size: 10px;")
        layout.addWidget(status)

        text_widget = QWidget()
        text_widget.setStyleSheet("background: transparent;")
        text_layout = QVBoxLayout(text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {c.text_primary}; font-size: 14px; font-weight: 500;")
        text_layout.addWidget(title_label)

        layout.addWidget(text_widget, 1)

        toggle = QCheckBox()
        toggle.setChecked(checked)
        toggle.setStyleSheet(f"""
            QCheckBox::indicator {{
                width: 44px;
                height: 24px;
                border-radius: 12px;
                background-color: {c.bg_tertiary};
            }}
            QCheckBox::indicator:checked {{
                background-color: {c.primary};
            }}
        """)

        # Update status when toggle changes
        def update_status(checked):
            status.setStyleSheet(f"color: {c.success if checked else c.text_muted}; font-size: 10px;")
        toggle.toggled.connect(update_status)

        layout.addWidget(toggle)

        row.toggle = toggle
        return row

    def _create_notifications_page(self):
        """Create notifications page"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        layout.addWidget(self._create_section_header(
            "Notifications",
            "Configure how you receive alerts and updates"
        ))

        # Desktop notifications card
        desktop_card = self._create_settings_card()
        desktop_layout = QVBoxLayout(desktop_card)
        desktop_layout.setContentsMargins(20, 20, 20, 20)
        desktop_layout.setSpacing(16)

        desktop_header = QLabel("Desktop Notifications")
        desktop_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        desktop_layout.addWidget(desktop_header)

        self._desktop_enabled = self._create_toggle_row(
            "Enable Desktop Notifications",
            "Show system notifications for important events",
            self._settings['notifications'].get('desktop_enabled', True)
        )
        desktop_layout.addWidget(self._desktop_enabled)

        self._notify_new_jobs = self._create_toggle_row(
            "New Job Alerts",
            "Notify when new matching jobs are found",
            self._settings['notifications'].get('notify_new_jobs', True)
        )
        desktop_layout.addWidget(self._notify_new_jobs)

        self._notify_applications = self._create_toggle_row(
            "Application Updates",
            "Notify on application status changes",
            self._settings['notifications'].get('notify_applications', True)
        )
        desktop_layout.addWidget(self._notify_applications)

        layout.addWidget(desktop_card)

        # Email notifications card
        email_card = self._create_settings_card()
        email_layout = QVBoxLayout(email_card)
        email_layout.setContentsMargins(20, 20, 20, 20)
        email_layout.setSpacing(16)

        email_header = QLabel("Email Notifications")
        email_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        email_layout.addWidget(email_header)

        self._email_enabled = self._create_toggle_row(
            "Enable Email Notifications",
            "Receive notifications via email",
            self._settings['notifications'].get('email_enabled', False)
        )
        email_layout.addWidget(self._email_enabled)

        # Email input
        email_input_row = QHBoxLayout()
        email_label = QLabel("Email Address")
        email_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        email_input_row.addWidget(email_label)

        email_input_row.addStretch()

        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("your@email.com")
        self._email_input.setText(self._settings['notifications'].get('email_address', ''))
        self._email_input.setStyleSheet(StyleSheets.get_input_style())
        self._email_input.setFixedWidth(250)
        email_input_row.addWidget(self._email_input)

        email_layout.addLayout(email_input_row)

        layout.addWidget(email_card)

        layout.addStretch()
        self._add_page(page)

    def _create_data_page(self):
        """Create data management page"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        c = Theme.get_colors()

        # Header
        layout.addWidget(self._create_section_header(
            "Data & Storage",
            "Manage your data, backups, and storage"
        ))

        # Backup card
        backup_card = self._create_settings_card()
        backup_layout = QVBoxLayout(backup_card)
        backup_layout.setContentsMargins(20, 20, 20, 20)
        backup_layout.setSpacing(16)

        backup_header = QLabel("Backup")
        backup_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        backup_layout.addWidget(backup_header)

        self._auto_backup = self._create_toggle_row(
            "Automatic Backups",
            "Automatically backup your data periodically",
            self._settings['data'].get('auto_backup', True)
        )
        backup_layout.addWidget(self._auto_backup)

        # Backup interval
        interval_row = QHBoxLayout()
        interval_label = QLabel("Backup Interval")
        interval_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        interval_row.addWidget(interval_label)

        interval_row.addStretch()

        self._backup_interval_spin = QSpinBox()
        self._backup_interval_spin.setRange(1, 30)
        self._backup_interval_spin.setValue(self._settings['data'].get('backup_interval_days', 7))
        self._backup_interval_spin.setSuffix(" days")
        self._backup_interval_spin.setStyleSheet(StyleSheets.get_spinbox_style())
        self._backup_interval_spin.setFixedWidth(120)
        interval_row.addWidget(self._backup_interval_spin)

        backup_layout.addLayout(interval_row)

        # Backup buttons
        backup_btns = QHBoxLayout()
        backup_now_btn = QPushButton("Backup Now")
        backup_now_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        backup_now_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        backup_now_btn.clicked.connect(self._backup_now)
        backup_btns.addWidget(backup_now_btn)

        restore_btn = QPushButton("Restore Backup")
        restore_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        restore_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        restore_btn.clicked.connect(self._restore_backup)
        backup_btns.addWidget(restore_btn)

        backup_btns.addStretch()
        backup_layout.addLayout(backup_btns)

        layout.addWidget(backup_card)

        # Cleanup card
        cleanup_card = self._create_settings_card()
        cleanup_layout = QVBoxLayout(cleanup_card)
        cleanup_layout.setContentsMargins(20, 20, 20, 20)
        cleanup_layout.setSpacing(16)

        cleanup_header = QLabel("Data Cleanup")
        cleanup_header.setStyleSheet(f"color: {c.text_primary}; font-size: 16px; font-weight: 600;")
        cleanup_layout.addWidget(cleanup_header)

        cleanup_desc = QLabel("Remove old job listings to free up space")
        cleanup_desc.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        cleanup_layout.addWidget(cleanup_desc)

        cleanup_row = QHBoxLayout()
        cleanup_label = QLabel("Remove jobs older than")
        cleanup_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        cleanup_row.addWidget(cleanup_label)

        cleanup_row.addStretch()

        self._cleanup_days_spin = QSpinBox()
        self._cleanup_days_spin.setRange(30, 365)
        self._cleanup_days_spin.setValue(self._settings['data'].get('cleanup_old_jobs_days', 90))
        self._cleanup_days_spin.setSuffix(" days")
        self._cleanup_days_spin.setStyleSheet(StyleSheets.get_spinbox_style())
        self._cleanup_days_spin.setFixedWidth(120)
        cleanup_row.addWidget(self._cleanup_days_spin)

        cleanup_layout.addLayout(cleanup_row)

        cleanup_btn = QPushButton("Run Cleanup")
        cleanup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cleanup_btn.setStyleSheet(StyleSheets.get_button_style("danger"))
        cleanup_btn.clicked.connect(self._run_cleanup)
        cleanup_layout.addWidget(cleanup_btn, 0, Qt.AlignmentFlag.AlignLeft)

        layout.addWidget(cleanup_card)

        layout.addStretch()
        self._add_page(page)

    def _telegram_run(self, operation, done):
        from gui.workers import TaskWorker
        self._tg_status.setText("Working\u2026")
        worker = TaskWorker(operation, self)
        worker.completed.connect(done)
        worker.failed.connect(lambda m: self._tg_status.setText(f"Failed: {m[:160]}"))
        worker.finished.connect(worker.deleteLater)
        self._tg_worker = worker
        worker.start()

    def _email_test(self):
        host, user, password = self._mail_host.text().strip(), self._mail_user.text().strip(), self._mail_pass.text()
        if not (host and user and password):
            self._mail_status.setText("Fill in the server, your email and the app password first.")
            return
        from core.ingest.email_alerts import EmailAlertReader
        from gui.workers import TaskWorker
        self._mail_status.setText("Connecting\u2026")
        worker = TaskWorker(lambda: EmailAlertReader(host, user, password).test(), self)
        worker.completed.connect(lambda r: self._mail_status.setText(("\u2713 " if r[0] else "") + r[1]))
        worker.failed.connect(lambda m: self._mail_status.setText(f"Failed: {m[:140]}"))
        worker.finished.connect(worker.deleteLater)
        self._mail_worker = worker
        worker.start()

    def _telegram_detect(self):
        token = self._tg_token.text().strip()
        if not token:
            self._tg_status.setText("Paste the bot token first.")
            return
        from core.utils import telegram_notifier as tg

        def done(result):
            chat_id, info = result
            if chat_id:
                self._tg_chat.setText(chat_id)
                self._tg_status.setText(f"Found chat with {info}. Now press Send test message.")
            else:
                self._tg_status.setText(info)
        self._telegram_run(lambda: tg.detect_chat_id(token), done)

    def _telegram_test(self):
        token, chat = self._tg_token.text().strip(), self._tg_chat.text().strip()
        if not (token and chat):
            self._tg_status.setText("Enter the token and chat ID first (or press Detect chat ID).")
            return
        from core.utils import telegram_notifier as tg

        def done(result):
            ok, error = result
            self._tg_status.setText("\u2713 Sent! Check Telegram. Remember to press Save Changes."
                                    if ok else f"Failed: {error}")
        self._telegram_run(lambda: tg.send_message(
            "\u2705 Job Hunter is connected. You'll get alerts here when your saved searches find new jobs.",
            token, chat), done)

    def _validate_openai_key(self):
        key = self._openai_key_input.text().strip()
        if not key:
            self._openai_status.setText("Not configured")
            return
        if getattr(self, '_worker', None) and self._worker.isRunning():
            return
        from gui.workers import TaskWorker
        def validate():
            from openai import OpenAI
            client = OpenAI(api_key=key, timeout=12, max_retries=0)
            try:
                client.models.list()
                return 'Connected'
            finally:
                client.close()
        self._openai_status.setText('Checking connection…')
        self._worker = TaskWorker(validate, self)
        self._worker.completed.connect(self._openai_status.setText)
        self._worker.failed.connect(lambda _: self._openai_status.setText('Connection failed — check API key and network'))
        self._worker.start()

    def _backup_now(self):
        """Create a backup now"""
        try:
            path = self.parent().db_manager.backup_database()
            QMessageBox.information(self, "Backup", f"Database backup saved to {path}")
        except Exception as exc:
            self.show_error("Backup failed", str(exc))

    def _restore_backup(self):
        """Restore from backup"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Backup to Restore",
            "data/backups",
            "SQLite Database (*.db);;All Files (*)"
        )
        if file_path:
            reply = QMessageBox.question(
                self, "Restore Backup",
                "This will replace your current database. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    import sqlite3
                    manager = self.parent().db_manager
                    if self.parent()._tasks or (self.parent()._search_worker and self.parent()._search_worker.isRunning()):
                        raise ValueError("Wait for active operations to finish before restoring.")
                    with sqlite3.connect(f"file:{file_path}?mode=ro", uri=True) as source:
                        if source.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                            raise ValueError('Backup is not a valid SQLite database')
                        tables = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                        if not {'jobs', 'applications', 'user_profiles'} <= tables:
                            raise ValueError('This is not a Job Hunter backup')
                        manager.backup_database()
                        with manager.get_connection() as destination:
                            source.backup(destination)
                    QMessageBox.information(self, "Restore", "Database restored. Restart the app to reload all views.")
                except Exception as exc:
                    self.show_error("Restore failed", str(exc))

    def _run_cleanup(self):
        """Run data cleanup"""
        days = self._cleanup_days_spin.value()
        reply = QMessageBox.question(
            self, "Cleanup",
            f"Remove all jobs older than {days} days?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                result = self.parent().db_manager.cleanup_old_data(days)
                QMessageBox.information(self, "Cleanup", f"Removed {result['jobs_deleted']} old jobs.")
            except Exception as exc:
                self.show_error("Cleanup failed", str(exc))

    def _save_settings(self):
        """Save settings"""
        # API keys
        self._settings['api_keys']['openai'] = self._openai_key_input.text().strip()
        for key_id, field in self._source_key_inputs.items():
            self._settings['api_keys'][key_id] = field.text().strip()
        self._settings['api_keys']['telegram_token'] = self._tg_token.text().strip()
        self._settings['api_keys']['telegram_chat_id'] = self._tg_chat.text().strip()
        self._settings['digest'] = {
            'enabled': self._digest_enabled.isChecked(),
            'weekly': self._weekly_enabled.isChecked(),
            'time': self._digest_time.time().toString("HH:mm"),
        }
        self._settings['email'] = {
            'enabled': self._mail_enabled.isChecked(),
            'host': self._mail_host.text().strip() or 'imap.gmail.com',
            'user': self._mail_user.text().strip(),
            'password': self._mail_pass.text(),
        }

        # Scraping
        enabled_scrapers = [
            scraper_id for scraper_id, toggle in self._scraper_toggles.items()
            if toggle.isChecked()
        ]
        self._settings['scraping']['enabled_scrapers'] = enabled_scrapers
        self._settings['scraping']['rate_limit'] = self._rate_limit_spin.value()
        self._settings['scraping']['max_results_per_source'] = self._max_results_spin.value()

        # Notifications
        self._settings['notifications']['desktop_enabled'] = self._desktop_enabled.toggle.isChecked()
        self._settings['notifications']['notify_new_jobs'] = self._notify_new_jobs.toggle.isChecked()
        self._settings['notifications']['notify_applications'] = self._notify_applications.toggle.isChecked()
        self._settings['notifications']['email_enabled'] = self._email_enabled.toggle.isChecked()
        self._settings['notifications']['email_address'] = self._email_input.text().strip()

        # Display
        self._settings['display']['theme_choice'] = self._theme_combo.currentData()
        self._settings['display']['font_size'] = self._font_size_spin.value()
        self._settings['display']['compact_mode'] = self._compact_mode.toggle.isChecked()
        self._settings['display']['show_salary'] = self._show_salary.toggle.isChecked()
        self._settings['display']['show_match_score'] = self._show_match_score.toggle.isChecked()

        # Data
        self._settings['data']['auto_backup'] = self._auto_backup.toggle.isChecked()
        self._settings['data']['backup_interval_days'] = self._backup_interval_spin.value()
        self._settings['data']['cleanup_old_jobs_days'] = self._cleanup_days_spin.value()

        # Emit and close
        self.settings_changed.emit(self._settings)
        QMessageBox.information(self, "Settings", "Settings saved successfully!")
        self.close()

    def get_settings(self) -> Dict[str, Any]:
        """Get current settings"""
        return self._settings.copy()
