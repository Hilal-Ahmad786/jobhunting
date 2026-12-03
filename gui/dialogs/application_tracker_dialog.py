#!/usr/bin/env python3
"""
Application Tracker Dialog for Job Hunter Bot

Provides job application tracking including:
- Application list with status filters
- Kanban-style pipeline view
- Status updates and transitions
- Communication timeline
- Interview scheduling
- Notes editor
"""

from copy import deepcopy

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QCheckBox, QSpinBox,
    QGroupBox, QFormLayout, QFileDialog, QListWidget,
    QListWidgetItem, QTabWidget, QSplitter, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QMenu,
    QDateTimeEdit, QScrollArea, QCalendarWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QDateTime, QDate
from PyQt6.QtGui import QAction, QColor
from typing import Optional, Dict, Any, List
from datetime import datetime

from gui.dialogs.base_dialog import BaseDialog
from gui.widgets.base_widgets import StatusIndicator, Card, Badge
from gui.styles.theme import Theme, StyleSheets


class ApplicationCard(Card):
    """Card widget for a single application"""

    status_changed = pyqtSignal(int, str)  # app_id, new_status
    clicked_app = pyqtSignal(int)  # app_id

    def __init__(self, application: Dict, parent: Optional[QWidget] = None):
        super().__init__(parent, clickable=True)

        self._application = application
        self._app_id = application.get('id', 0)

        layout = self.get_layout()
        layout.setSpacing(8)

        c = Theme.get_colors()

        # Title
        title = QLabel(application.get('job_title', 'Unknown Position'))
        title.setStyleSheet(f"font-weight: 600; color: {c.text_primary};")
        title.setWordWrap(True)
        layout.addWidget(title)

        # Company
        company = QLabel(application.get('company', 'Unknown Company'))
        company.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        layout.addWidget(company)

        # Date applied
        applied_date = application.get('applied_date')
        if applied_date:
            date_label = QLabel(f"Applied: {applied_date}")
            date_label.setStyleSheet(f"color: {c.text_muted}; font-size: 11px;")
            layout.addWidget(date_label)

        # Status badge
        status = application.get('status', 'draft')
        badge = self._create_status_badge(status)
        layout.addWidget(badge)

        self.clicked.connect(lambda: self.clicked_app.emit(self._app_id))

    def _create_status_badge(self, status: str) -> Badge:
        """Create status badge"""
        status_config = {
            'draft': ('Draft', 'secondary'),
            'applied': ('Applied', 'primary'),
            'reviewed': ('Reviewed', 'info'),
            'interview_scheduled': ('Interview', 'warning'),
            'interviewed': ('Interviewed', 'info'),
            'offer_received': ('Offer!', 'success'),
            'accepted': ('Accepted', 'success'),
            'rejected': ('Rejected', 'error'),
            'withdrawn': ('Withdrawn', 'secondary'),
        }
        text, variant = status_config.get(status, ('Unknown', 'secondary'))
        return Badge(text=text, variant=variant)

    def get_application(self) -> Dict:
        return self._application


class KanbanColumn(QWidget):
    """Kanban column widget"""

    application_dropped = pyqtSignal(int, str)  # app_id, new_status

    def __init__(
        self,
        title: str,
        status: str,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)

        self._status = status
        self._cards = []

        c = Theme.get_colors()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Header
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 8)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-weight: 600; font-size: 14px; color: {c.text_primary};")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        self._count_label = QLabel("0")
        self._count_label.setStyleSheet(f"""
            background-color: {c.bg_tertiary};
            color: {c.text_secondary};
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 12px;
        """)
        header_layout.addWidget(self._count_label)

        layout.addWidget(header)

        # Scroll area for cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {c.bg_tertiary};
                border-radius: 8px;
            }}
        """)

        self._cards_widget = QWidget()
        self._cards_layout = QVBoxLayout(self._cards_widget)
        self._cards_layout.setContentsMargins(4, 4, 4, 4)
        self._cards_layout.setSpacing(8)
        self._cards_layout.addStretch()

        scroll.setWidget(self._cards_widget)
        layout.addWidget(scroll)

        self.setAcceptDrops(True)
        self.setMinimumWidth(200)

    def add_application(self, application: Dict):
        """Add an application card"""
        card = ApplicationCard(application)
        self._cards.append(card)
        self._cards_layout.insertWidget(self._cards_layout.count() - 1, card)
        self._update_count()

    def clear_applications(self):
        """Clear all application cards"""
        for card in self._cards:
            card.deleteLater()
        self._cards = []
        self._update_count()

    def _update_count(self):
        """Update the count label"""
        self._count_label.setText(str(len(self._cards)))

    @property
    def status(self) -> str:
        return self._status


class ApplicationTrackerDialog(BaseDialog):
    """Application tracker with list and kanban views"""

    application_updated = pyqtSignal(dict)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        applications: List[Dict] = None,
        db_manager=None
    ):
        super().__init__(
            parent=parent,
            title="Application Tracker",
            width=1200,
            height=700
        )

        self._applications = deepcopy(applications or [])
        self._db_manager = db_manager
        self._selected_app = None

        self.add_header(
            "Application Tracker",
            "Track and manage your job applications"
        )

        self._create_ui()
        self.setup_apply_close_buttons(
            apply_text="Save Changes",
            apply_callback=self._save_changes,
            close_callback=self.close
        )

        self._load_applications()

    def _create_ui(self):
        """Create the main UI"""
        layout = self.get_content_layout()

        # Toolbar
        toolbar = self._create_toolbar()
        layout.addWidget(toolbar)

        # Main content with splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left side - Views
        left_panel = self._create_views_panel()
        splitter.addWidget(left_panel)

        # Right side - Details
        right_panel = self._create_details_panel()
        splitter.addWidget(right_panel)

        splitter.setSizes([800, 400])

        layout.addWidget(splitter, 1)

    def _create_toolbar(self) -> QWidget:
        """Create toolbar"""
        toolbar = QWidget()
        toolbar.setFixedHeight(60)
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(0, 0, 0, 8)

        c = Theme.get_colors()

        # Filter
        filter_label = QLabel("Filter:")
        layout.addWidget(filter_label)

        self._filter_combo = QComboBox()
        self._filter_combo.addItems([
            "All Applications",
            "Active",
            "Draft",
            "Applied",
            "Interviewing",
            "Offers",
            "Rejected"
        ])
        self._filter_combo.setStyleSheet(StyleSheets.get_combobox_style())
        self._filter_combo.currentIndexChanged.connect(self._apply_filter)
        self._filter_combo.setStyleSheet(
            StyleSheets.get_combobox_style()
            + "QComboBox { padding: 6px 12px; padding-right: 32px; min-height: 24px; }")
        self._filter_combo.setFixedHeight(40)
        layout.addWidget(self._filter_combo)

        # Search
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search applications...")
        self._search_input.setStyleSheet(StyleSheets.get_input_style())
        self._search_input.setMaximumWidth(250)
        self._search_input.textChanged.connect(self._apply_search)
        self._search_input.setStyleSheet(
            StyleSheets.get_input_style()
            + "QLineEdit { padding: 6px 14px; min-height: 24px; }")
        self._search_input.setFixedHeight(40)
        layout.addWidget(self._search_input)

        layout.addStretch()

        # Stats
        self._stats_label = QLabel("")
        self._stats_label.setStyleSheet(f"color: {c.text_secondary};")
        layout.addWidget(self._stats_label)

        # Add new application button
        add_btn = QPushButton("+ New Application")
        add_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        add_btn.clicked.connect(self._add_application)
        layout.addWidget(add_btn)

        return toolbar

    def _create_views_panel(self) -> QWidget:
        """Create the views panel (list and kanban)"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        # Tab widget for different views
        self._views_tabs = QTabWidget()

        # List view
        list_tab = self._create_list_view()
        self._views_tabs.addTab(list_tab, "List View")

        # Kanban view
        kanban_tab = self._create_kanban_view()
        self._views_tabs.addTab(kanban_tab, "Pipeline View")

        layout.addWidget(self._views_tabs)

        return panel

    def _create_list_view(self) -> QWidget:
        """Create list view"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        self._table = QTableWidget()
        self._table.setColumnCount(7)
        self._table.setHorizontalHeaderLabels([
            "Job Title", "Company", "Status", "Applied", "Response", "Next Step", "Actions"
        ])
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setStyleSheet(StyleSheets.get_table_style())
        self._table.itemClicked.connect(self._on_table_item_clicked)

        # Set column widths
        header = self._table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)

        # Context menu
        self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table.customContextMenuRequested.connect(self._show_context_menu)

        layout.addWidget(self._table)

        return widget

    def _create_kanban_view(self) -> QWidget:
        """Create kanban pipeline view"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Create columns
        self._kanban_columns = {}

        columns = [
            ("Draft", "draft"),
            ("Applied", "applied"),
            ("Reviewed", "reviewed"),
            ("Interview", "interview_scheduled"),
            ("Offer", "offer_received"),
            ("Closed", "closed")  # rejected, accepted, withdrawn
        ]

        for title, status in columns:
            column = KanbanColumn(title, status)
            self._kanban_columns[status] = column
            layout.addWidget(column)

        # Horizontal scroll so six columns never force the dialog wider than it is
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setWidget(widget)
        return scroll

    def _create_details_panel(self) -> QWidget:
        """Create details panel"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(16)

        c = Theme.get_colors()

        # Header
        header_label = QLabel("Application Details")
        header_label.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {c.text_primary};")
        layout.addWidget(header_label)

        # No selection message
        self._no_selection = QLabel("Select an application to view details")
        self._no_selection.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._no_selection.setStyleSheet(f"color: {c.text_muted}; padding: 40px;")
        layout.addWidget(self._no_selection)

        # Details widget (hidden initially)
        self._details_widget = QWidget()
        self._details_widget.setVisible(False)
        details_layout = QVBoxLayout(self._details_widget)
        details_layout.setContentsMargins(0, 0, 0, 0)

        # Job info
        self._detail_title = QLabel()
        self._detail_title.setStyleSheet(f"font-size: 18px; font-weight: 600;")
        self._detail_title.setWordWrap(True)
        details_layout.addWidget(self._detail_title)

        self._detail_company = QLabel()
        self._detail_company.setStyleSheet(f"color: {c.text_secondary};")
        details_layout.addWidget(self._detail_company)

        # Status selector
        status_layout = QHBoxLayout()
        status_layout.addWidget(QLabel("Status:"))

        self._status_combo = QComboBox()
        self._status_combo.addItems([
            "Draft", "Applied", "Reviewed", "Interview Scheduled",
            "Interviewed", "Offer Received", "Accepted", "Rejected", "Withdrawn"
        ])
        self._status_combo.setStyleSheet(StyleSheets.get_combobox_style())
        self._status_combo.currentIndexChanged.connect(self._on_status_changed)
        status_layout.addWidget(self._status_combo)

        status_layout.addStretch()
        details_layout.addLayout(status_layout)

        # Tabs for different sections
        detail_tabs = QTabWidget()

        # Timeline tab
        timeline_tab = QWidget()
        timeline_layout = QVBoxLayout(timeline_tab)

        self._timeline_list = QListWidget()
        self._timeline_list.setStyleSheet(StyleSheets.get_list_style())
        timeline_layout.addWidget(self._timeline_list)

        add_event_btn = QPushButton("Add Event")
        add_event_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        add_event_btn.clicked.connect(self._add_timeline_event)
        timeline_layout.addWidget(add_event_btn)

        detail_tabs.addTab(timeline_tab, "Timeline")

        # Interview tab
        interview_tab = QWidget()
        interview_layout = QVBoxLayout(interview_tab)

        self._interview_list = QListWidget()
        self._interview_list.setStyleSheet(StyleSheets.get_list_style())
        interview_layout.addWidget(self._interview_list)

        schedule_btn = QPushButton("Schedule Interview")
        schedule_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        schedule_btn.clicked.connect(self._schedule_interview)
        interview_layout.addWidget(schedule_btn)

        detail_tabs.addTab(interview_tab, "Interviews")

        # Notes tab
        notes_tab = QWidget()
        notes_layout = QVBoxLayout(notes_tab)

        self._notes_edit = QTextEdit()
        self._notes_edit.setPlaceholderText("Add notes about this application...")
        self._notes_edit.setStyleSheet(StyleSheets.get_input_style())
        notes_layout.addWidget(self._notes_edit)

        detail_tabs.addTab(notes_tab, "Notes")

        # Documents tab
        docs_tab = QWidget()
        docs_layout = QVBoxLayout(docs_tab)

        self._docs_list = QListWidget()
        self._docs_list.setStyleSheet(StyleSheets.get_list_style())
        docs_layout.addWidget(self._docs_list)

        docs_btn_layout = QHBoxLayout()
        add_doc_btn = QPushButton("Add Document")
        add_doc_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        add_doc_btn.clicked.connect(self._add_document)
        docs_btn_layout.addWidget(add_doc_btn)
        docs_btn_layout.addStretch()
        docs_layout.addLayout(docs_btn_layout)

        detail_tabs.addTab(docs_tab, "Documents")

        details_layout.addWidget(detail_tabs)

        layout.addWidget(self._details_widget)

        layout.addStretch()

        return panel

    def _load_applications(self):
        """Load applications into views"""
        # Update stats
        total = len(self._applications)
        active = sum(1 for a in self._applications if a.get('status') not in ['rejected', 'withdrawn', 'accepted'])
        self._stats_label.setText(f"{total} total, {active} active")

        # Populate table
        self._populate_table()

        # Populate kanban
        self._populate_kanban()

    def _populate_table(self, applications: List[Dict] = None):
        """Populate the table view"""
        apps = applications if applications is not None else self._applications
        self._visible_applications = apps

        self._table.setRowCount(len(apps))

        status_colors = {
            'draft': '#6c757d',
            'applied': '#007bff',
            'reviewed': '#17a2b8',
            'interview_scheduled': '#ffc107',
            'interviewed': '#17a2b8',
            'offer_received': '#28a745',
            'accepted': '#28a745',
            'rejected': '#dc3545',
            'withdrawn': '#6c757d',
        }

        for row, app in enumerate(apps):
            self._table.setItem(row, 0, QTableWidgetItem(app.get('job_title', 'Unknown')))
            self._table.setItem(row, 1, QTableWidgetItem(app.get('company', 'Unknown')))

            status = app.get('status', 'draft')
            status_item = QTableWidgetItem(status.replace('_', ' ').title())
            status_item.setForeground(QColor(status_colors.get(status, '#000000')))
            self._table.setItem(row, 2, status_item)

            self._table.setItem(row, 3, QTableWidgetItem(str(app.get('applied_date') or '-')))
            self._table.setItem(row, 4, QTableWidgetItem(str(app.get('response_date') or '-')))
            self._table.setItem(row, 5, QTableWidgetItem(app.get('next_step', '-')))

            # Action button
            view_btn = QPushButton("View")
            view_btn.setStyleSheet(StyleSheets.get_button_style("link"))
            view_btn.clicked.connect(lambda checked, a=app: self._select_application(a))
            self._table.setCellWidget(row, 6, view_btn)

    def _populate_kanban(self):
        """Populate the kanban view"""
        # Clear existing
        for column in self._kanban_columns.values():
            column.clear_applications()

        # Add applications to columns
        for app in self._applications:
            status = app.get('status', 'draft')

            # Map statuses to columns
            if status in ['rejected', 'accepted', 'withdrawn']:
                column_status = 'closed'
            elif status == 'interviewed':
                column_status = 'interview_scheduled'
            else:
                column_status = status

            if column_status in self._kanban_columns:
                self._kanban_columns[column_status].add_application(app)

    def _on_table_item_clicked(self, item: QTableWidgetItem):
        """Handle table item click"""
        row = item.row()
        if 0 <= row < len(self._visible_applications):
            self._select_application(self._visible_applications[row])

    def _select_application(self, application: Dict):
        """Select an application to show details"""
        self._selected_app = application

        self._no_selection.setVisible(False)
        self._details_widget.setVisible(True)

        # Update details
        self._detail_title.setText(application.get('job_title', 'Unknown Position'))
        self._detail_company.setText(application.get('company', 'Unknown Company'))

        # Set status combo
        status_map = {
            'draft': 0, 'applied': 1, 'reviewed': 2, 'interview_scheduled': 3,
            'interviewed': 4, 'offer_received': 5, 'accepted': 6, 'rejected': 7, 'withdrawn': 8
        }
        status = application.get('status', 'draft')
        self._status_combo.setCurrentIndex(status_map.get(status, 0))

        # Update timeline
        self._timeline_list.clear()
        for event in application.get('timeline', []):
            self._timeline_list.addItem(f"{event.get('date', '')} - {event.get('description', '')}")

        # Update interviews
        self._interview_list.clear()
        for interview in application.get('interviews', []):
            self._interview_list.addItem(f"{interview.get('date', '')} - {interview.get('type', 'Interview')}")

        # Update notes
        self._notes_edit.setText(application.get('notes', ''))

        # Update documents
        self._docs_list.clear()
        for doc in application.get('documents', []):
            self._docs_list.addItem(doc.get('name', 'Document'))

    def _on_status_changed(self, index: int):
        """Handle status change"""
        if not self._selected_app:
            return

        status_map = {
            0: 'draft', 1: 'applied', 2: 'reviewed', 3: 'interview_scheduled',
            4: 'interviewed', 5: 'offer_received', 6: 'accepted', 7: 'rejected', 8: 'withdrawn'
        }
        new_status = status_map.get(index, 'draft')
        self._selected_app['status'] = new_status
        if new_status == 'applied' and not self._selected_app.get('applied_date'):
            from datetime import datetime
            self._selected_app['applied_date'] = datetime.now().isoformat()
        if new_status == 'applied':
            self._selected_app['next_step'] = 'Wait for a response (follow-up reminder is automatic)'
            self._selected_app.pop('apply_by', None)

        # Refresh views
        self._populate_table()
        self._populate_kanban()

    def _apply_filter(self, index: int):
        """Apply filter"""
        filter_map = {
            0: None,  # All
            1: ['applied', 'reviewed', 'interview_scheduled', 'interviewed', 'offer_received'],  # Active
            2: ['draft'],
            3: ['applied'],
            4: ['interview_scheduled', 'interviewed'],
            5: ['offer_received'],
            6: ['rejected']
        }

        statuses = filter_map.get(index)
        if statuses is None:
            filtered = self._applications
        else:
            filtered = [a for a in self._applications if a.get('status') in statuses]

        self._populate_table(filtered)

    def _apply_search(self, text: str):
        """Apply search filter"""
        if not text:
            self._populate_table()
            return

        text_lower = text.lower()
        filtered = [
            a for a in self._applications
            if text_lower in a.get('job_title', '').lower()
            or text_lower in a.get('company', '').lower()
        ]
        self._populate_table(filtered)

    def _show_context_menu(self, pos):
        """Show context menu"""
        menu = QMenu(self)

        view_action = QAction("View Details", self)
        view_action.triggered.connect(self._view_selected)
        menu.addAction(view_action)

        menu.addSeparator()

        delete_action = QAction("Delete Application", self)
        delete_action.triggered.connect(self._delete_selected)
        menu.addAction(delete_action)

        menu.exec(self._table.mapToGlobal(pos))

    def _view_selected(self):
        """View selected application"""
        row = self._table.currentRow()
        if 0 <= row < len(self._visible_applications):
            self._select_application(self._visible_applications[row])

    def _delete_selected(self):
        """Delete selected application"""
        row = self._table.currentRow()
        if 0 <= row < len(self._visible_applications):
            if self.confirm("Delete Application", "Are you sure you want to delete this application?"):
                self._applications.remove(self._visible_applications[row])
                self._load_applications()

    def _add_application(self):
        """Add new application"""
        from PyQt6.QtWidgets import QInputDialog
        title, ok = QInputDialog.getText(self, "Add application", "Job title")
        if not ok or not title.strip():
            return
        company, ok = QInputDialog.getText(self, "Add application", "Company")
        if not ok or not company.strip():
            return
        # Create empty application
        new_app = {
            'id': max((a.get('id', 0) for a in self._applications), default=0) + 1,
            'job_title': title.strip(),
            'company': company.strip(),
            'status': 'draft',
            'applied_date': None,
            'response_date': None,
            'next_step': 'Prepare application',
            'timeline': [],
            'interviews': [],
            'notes': '',
            'documents': []
        }
        self._applications.append(new_app)
        self._load_applications()
        self._select_application(new_app)

    def _add_timeline_event(self):
        """Add timeline event"""
        if not self._selected_app:
            return

        event = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'description': 'New event'
        }
        if 'timeline' not in self._selected_app:
            self._selected_app['timeline'] = []
        self._selected_app['timeline'].append(event)
        self._timeline_list.addItem(f"{event['date']} - {event['description']}")

    def _schedule_interview(self):
        """Schedule an interview"""
        if not self._selected_app:
            return

        interview = {
            'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'type': 'Phone Screen'
        }
        if 'interviews' not in self._selected_app:
            self._selected_app['interviews'] = []
        self._selected_app['interviews'].append(interview)
        self._interview_list.addItem(f"{interview['date']} - {interview['type']}")

        self.show_info("Interview Scheduled", "Interview has been added to your calendar.")

    def _add_document(self):
        """Add document"""
        if not self._selected_app:
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Document",
            "",
            "All Files (*)"
        )
        if file_path:
            doc = {
                'name': os.path.basename(file_path),
                'path': file_path
            }
            if 'documents' not in self._selected_app:
                self._selected_app['documents'] = []
            self._selected_app['documents'].append(doc)
            self._docs_list.addItem(doc['name'])

    def _save_changes(self):
        """Save all changes"""
        # Update notes for selected application
        if self._selected_app:
            self._selected_app['notes'] = self._notes_edit.toPlainText()

        self.application_updated.emit({'applications': deepcopy(self._applications)})
        self.show_info("Saved", "Changes have been saved.")

    def set_applications(self, applications: List[Dict]):
        """Set applications"""
        self._applications = deepcopy(applications)
        self._load_applications()

    def get_applications(self) -> List[Dict]:
        """Get all applications"""
        return self._applications.copy()
