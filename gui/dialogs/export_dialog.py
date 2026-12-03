#!/usr/bin/env python3
"""
Export Dialog for Job Hunter Bot

Provides data export functionality including:
- Data selection (Jobs, Applications, Analytics)
- Format options (JSON, CSV, Excel, PDF)
- Date range filtering
- Privacy settings
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QCheckBox, QSpinBox,
    QGroupBox, QFormLayout, QFileDialog, QListWidget,
    QListWidgetItem, QDateEdit, QProgressBar, QFrame,
    QGridLayout, QButtonGroup
)
from PyQt6.QtCore import Qt, pyqtSignal, QDate, QThread
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import json
import csv
import os

from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import Theme, StyleSheets


class ExportWorker(QThread):
    """Background worker for data export"""

    progress = pyqtSignal(int, str)
    completed = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(
        self,
        data: Dict,
        file_path: str,
        format_type: str,
        options: Dict
    ):
        super().__init__()
        self._data = data
        self._file_path = file_path
        self._format_type = format_type
        self._options = options

    def run(self):
        """Run the export"""
        try:
            self.progress.emit(10, "Preparing data...")

            if self._format_type == 'json':
                self._export_json()
            elif self._format_type == 'csv':
                self._export_csv()
            elif self._format_type == 'excel':
                self._export_excel()
            elif self._format_type == 'pdf':
                self._export_pdf()

            self.progress.emit(100, "Export complete!")
            self.completed.emit(self._file_path)

        except Exception as e:
            self.error.emit(str(e))

    def _export_json(self):
        """Export as JSON"""
        self.progress.emit(50, "Writing JSON file...")

        with open(self._file_path, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, indent=2, default=str)

    def _export_csv(self):
        """One CSV containing all selected sections, including profile/analytics."""
        with open(self._file_path, 'w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(['section', 'record'])
            for section, records in self._data.items():
                for record in records if isinstance(records, list) else [records]:
                    writer.writerow([section, json.dumps(record, ensure_ascii=False, default=str)])

    def _write_csv(self, file_path: str, data: List[Dict], fields: List[str]):
        """Write data to CSV file"""
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
            writer.writeheader()
            for row in data:
                writer.writerow(row)

    def _export_excel(self):
        import pandas as pd
        with pd.ExcelWriter(self._file_path, engine='openpyxl') as writer:
            if not self._data:
                pd.DataFrame({'message': ['No data selected']}).to_excel(writer, sheet_name='Summary', index=False)
            for section, records in self._data.items():
                records = records if isinstance(records, list) else [records]
                pd.DataFrame(records).to_excel(writer, sheet_name=section[:31], index=False)

    def _export_pdf(self):
        from core.utils.documents import write_document
        import json
        text = "JOB HUNTER BOT — EXPORT REPORT\n\n" + json.dumps(self._data, indent=2, ensure_ascii=False, default=str)
        write_document(self._file_path, text)


class DataSelectionCard(QFrame):
    """Styled checkbox card for data selection"""

    toggled = pyqtSignal(bool)

    def __init__(self, title: str, subtitle: str, checked: bool = False, parent=None):
        super().__init__(parent)
        self._checked = checked
        self._title = title

        c = Theme.get_colors()

        self.setFixedHeight(70)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Checkbox
        self._checkbox = QCheckBox()
        self._checkbox.setChecked(checked)
        self._checkbox.setStyleSheet(f"""
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
                border-radius: 4px;
                border: 2px solid {c.border_light};
                background: transparent;
            }}
            QCheckBox::indicator:checked {{
                background: {c.primary};
                border-color: {c.primary};
            }}
            QCheckBox::indicator:hover {{
                border-color: {c.primary};
            }}
        """)
        self._checkbox.toggled.connect(self._on_toggle)
        layout.addWidget(self._checkbox)

        # Text container
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {c.text_primary}; font-size: 14px; font-weight: 500;")
        text_layout.addWidget(title_label)

        subtitle_label = QLabel(subtitle)
        subtitle_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        text_layout.addWidget(subtitle_label)

        layout.addLayout(text_layout, 1)

        self._update_style()

    def _update_style(self):
        c = Theme.get_colors()
        border_color = c.primary if self._checked else c.border_light
        bg_color = "rgba(100, 103, 242, 0.05)" if self._checked else "rgba(255, 255, 255, 0.05)"

        self.setStyleSheet(f"""
            DataSelectionCard {{
                background: {bg_color};
                border: 1px solid {border_color};
                border-radius: 8px;
            }}
            DataSelectionCard:hover {{
                border-color: rgba(100, 103, 242, 0.5);
            }}
        """)

    def _on_toggle(self, checked: bool):
        self._checked = checked
        self._update_style()
        self.toggled.emit(checked)

    def mousePressEvent(self, event):
        self._checkbox.setChecked(not self._checkbox.isChecked())
        super().mousePressEvent(event)

    def isChecked(self) -> bool:
        return self._checkbox.isChecked()

    def setChecked(self, checked: bool):
        self._checkbox.setChecked(checked)


class FormatButton(QPushButton):
    """Format selection button with icon"""

    def __init__(self, icon: str, label: str, format_type: str, parent=None):
        super().__init__(parent)
        self.format_type = format_type
        self._selected = False

        self.setCheckable(True)
        self.setFixedHeight(80)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)

        icon_label = QLabel(icon)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("font-size: 24px;")
        layout.addWidget(icon_label)

        text_label = QLabel(label)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setStyleSheet("font-size: 12px; font-weight: 600;")
        layout.addWidget(text_label)

        self._icon_label = icon_label
        self._text_label = text_label

        self._update_style()
        self.toggled.connect(self._on_toggle)

    def _update_style(self):
        c = Theme.get_colors()

        if self._selected:
            self.setStyleSheet(f"""
                FormatButton {{
                    background: rgba(100, 103, 242, 0.1);
                    border: 1px solid {c.primary};
                    border-radius: 12px;
                }}
            """)
            self._icon_label.setStyleSheet(f"font-size: 24px; color: {c.primary};")
            self._text_label.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {c.primary};")
        else:
            self.setStyleSheet(f"""
                FormatButton {{
                    background: transparent;
                    border: 1px solid {c.border_light};
                    border-radius: 12px;
                }}
                FormatButton:hover {{
                    background: rgba(255, 255, 255, 0.05);
                }}
            """)
            self._icon_label.setStyleSheet(f"font-size: 24px; color: {c.text_secondary};")
            self._text_label.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {c.text_secondary};")

    def _on_toggle(self, checked: bool):
        self._selected = checked
        self._update_style()


class ToggleSwitch(QFrame):
    """Custom toggle switch widget"""

    toggled = pyqtSignal(bool)

    def __init__(self, label: str, checked: bool = False, parent=None):
        super().__init__(parent)
        self._checked = checked

        c = Theme.get_colors()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._label = QLabel(label)
        self._label.setStyleSheet(f"color: {c.text_secondary}; font-size: 14px;")
        layout.addWidget(self._label, 1)

        # Toggle track
        self._track = QFrame()
        self._track.setFixedSize(44, 24)
        self._track.setCursor(Qt.CursorShape.PointingHandCursor)

        # Toggle knob
        self._knob = QFrame(self._track)
        self._knob.setFixedSize(20, 20)

        layout.addWidget(self._track)

        self._update_style()

    def _update_style(self):
        c = Theme.get_colors()

        if self._checked:
            self._track.setStyleSheet(f"""
                .QFrame {{
                    background: {c.primary};
                    border-radius: 12px;
                }}
            """)
            self._knob.setStyleSheet("""
                QFrame {
                    background: white;
                    border-radius: 10px;
                }
            """)
            self._knob.move(22, 2)
        else:
            self._track.setStyleSheet(f"""
                .QFrame {{
                    background: {c.border_light};
                    border-radius: 12px;
                }}
            """)
            self._knob.setStyleSheet("""
                QFrame {
                    background: white;
                    border-radius: 10px;
                }
            """)
            self._knob.move(2, 2)

    def mousePressEvent(self, event):
        if self._track.geometry().contains(event.pos()):
            self._checked = not self._checked
            self._update_style()
            self.toggled.emit(self._checked)
        super().mousePressEvent(event)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool):
        self._checked = checked
        self._update_style()


class ExportDialog(BaseDialog):
    """Export dialog for data export"""

    export_completed = pyqtSignal(str)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        db_manager=None,
        data: Dict[str, Any] = None
    ):
        super().__init__(
            parent=parent,
            title="Export Data",
            width=640,
            height=620
        )

        self._db_manager = db_manager
        self._data = data or {}
        self._worker = None
        self._selected_format = 'json'

        self.add_header(
            "Export Application Data",
            "Download your job search history and analytics"
        )

        self._create_ui()
        self._create_footer()

    def _create_ui(self):
        """Create the UI"""
        layout = self.get_content_layout()
        layout.setSpacing(24)

        c = Theme.get_colors()

        # Section 1: Data Selection
        section1 = QWidget()
        section1_layout = QVBoxLayout(section1)
        section1_layout.setContentsMargins(0, 0, 0, 0)
        section1_layout.setSpacing(12)

        header1 = QHBoxLayout()
        icon1 = QLabel("🗃")
        icon1.setStyleSheet(f"font-size: 18px;")
        header1.addWidget(icon1)
        title1 = QLabel("Select Data to Export")
        title1.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600;")
        header1.addWidget(title1)
        header1.addStretch()
        section1_layout.addLayout(header1)

        # Data cards grid
        data_grid = QGridLayout()
        data_grid.setSpacing(12)

        self._export_jobs = DataSelectionCard("Saved Jobs", "Bookmarks & interest lists", checked=True)
        data_grid.addWidget(self._export_jobs, 0, 0)

        self._export_applications = DataSelectionCard("Active Applications", "Status, notes & timeline", checked=True)
        data_grid.addWidget(self._export_applications, 0, 1)

        self._export_analytics = DataSelectionCard("Interview Analytics", "Performance metrics", checked=False)
        data_grid.addWidget(self._export_analytics, 1, 0)

        self._export_profile = DataSelectionCard("User Profile", "Resume & personal data", checked=False)
        data_grid.addWidget(self._export_profile, 1, 1)

        section1_layout.addLayout(data_grid)
        layout.addWidget(section1)

        # Section 2: Format Selection
        section2 = QWidget()
        section2_layout = QVBoxLayout(section2)
        section2_layout.setContentsMargins(0, 0, 0, 0)
        section2_layout.setSpacing(12)

        header2 = QHBoxLayout()
        icon2 = QLabel("📄")
        icon2.setStyleSheet(f"font-size: 18px;")
        header2.addWidget(icon2)
        title2 = QLabel("File Format")
        title2.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600;")
        header2.addWidget(title2)
        header2.addStretch()
        section2_layout.addLayout(header2)

        # Format buttons
        format_grid = QHBoxLayout()
        format_grid.setSpacing(12)

        self._format_buttons = QButtonGroup(self)
        self._format_buttons.setExclusive(True)

        formats = [
            ("{ }", "JSON", "json"),
            ("📊", "CSV", "csv"),
            ("📑", "Excel", "excel"),
            ("📕", "PDF", "pdf")
        ]

        for i, (icon, label, fmt) in enumerate(formats):
            btn = FormatButton(icon, label, fmt)
            if i == 0:  # Default to JSON
                btn.setChecked(True)
                btn._selected = True
                btn._update_style()
            self._format_buttons.addButton(btn, i)
            format_grid.addWidget(btn)

        self._format_buttons.idClicked.connect(self._on_format_changed)
        section2_layout.addLayout(format_grid)
        layout.addWidget(section2)

        # Section 3: Settings & Privacy
        section3 = QWidget()
        section3_layout = QVBoxLayout(section3)
        section3_layout.setContentsMargins(0, 0, 0, 0)
        section3_layout.setSpacing(12)

        header3 = QHBoxLayout()
        icon3 = QLabel("⚙")
        icon3.setStyleSheet(f"font-size: 18px;")
        header3.addWidget(icon3)
        title3 = QLabel("Settings & Privacy")
        title3.setStyleSheet(f"color: {c.text_primary}; font-size: 15px; font-weight: 600;")
        header3.addWidget(title3)
        header3.addStretch()
        section3_layout.addLayout(header3)

        # Date range row
        date_row = QHBoxLayout()
        date_row.setSpacing(12)

        self._date_input = QLineEdit()
        self._date_input.setPlaceholderText("Oct 24, 2023 - Nov 24, 2023")
        self._date_input.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 10px 12px 10px 36px;
                color: {c.text_primary};
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border-color: {c.primary};
            }}
        """)
        date_row.addWidget(self._date_input, 1)

        # Quick date buttons
        self._last30_btn = QPushButton("Last 30 Days")
        self._last30_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(100, 103, 242, 0.1);
                color: {c.primary};
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(100, 103, 242, 0.2);
            }}
        """)
        self._last30_btn.clicked.connect(self._set_last_30_days)
        date_row.addWidget(self._last30_btn)

        self._all_time_btn = QPushButton("All Time")
        self._all_time_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.05);
                color: {c.text_secondary};
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 0.1);
            }}
        """)
        self._all_time_btn.clicked.connect(self._set_all_time)
        date_row.addWidget(self._all_time_btn)

        section3_layout.addLayout(date_row)

        # Toggle switches
        toggles_grid = QGridLayout()
        toggles_grid.setSpacing(16)

        self._include_archived = ToggleSwitch("Include archived items", checked=False)
        toggles_grid.addWidget(self._include_archived, 0, 0)

        self._anonymize_data = ToggleSwitch("Anonymize sensitive data", checked=True)
        toggles_grid.addWidget(self._anonymize_data, 0, 1)

        section3_layout.addLayout(toggles_grid)
        layout.addWidget(section3)

        # Progress (hidden by default)
        self._progress_frame = QFrame()
        self._progress_frame.setVisible(False)
        progress_layout = QVBoxLayout(self._progress_frame)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)

        self._progress_bar = QProgressBar()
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
        progress_layout.addWidget(self._progress_bar)

        self._progress_label = QLabel("")
        self._progress_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        progress_layout.addWidget(self._progress_label)

        layout.addWidget(self._progress_frame)
        layout.addStretch()

    def _create_footer(self):
        """Create dialog footer with buttons"""
        c = Theme.get_colors()

        footer = QFrame()
        footer.setStyleSheet(f"""
            .QFrame {{
                background: #151522;
                border-top: 1px solid {c.border_light};
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
            }}
        """)

        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(24, 16, 24, 16)
        footer_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.05);
                color: {c.text_secondary};
                border: 1px solid {c.border_light};
                border-radius: 8px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 0.1);
            }}
        """)
        cancel_btn.clicked.connect(self.reject)
        footer_layout.addWidget(cancel_btn)

        export_btn = QPushButton("⬇  Export Data")
        export_btn.setStyleSheet(f"""
            QPushButton {{
                background: {c.primary};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: #5558e0;
            }}
        """)
        export_btn.clicked.connect(self._start_export)
        footer_layout.addWidget(export_btn)

        self.layout().addWidget(footer)

    def _on_format_changed(self, index: int):
        """Handle format change"""
        formats = ['json', 'csv', 'excel', 'pdf']
        self._selected_format = formats[index]

        # Update button styles
        for i, btn in enumerate(self._format_buttons.buttons()):
            btn._selected = (i == index)
            btn._update_style()

    def _set_last_30_days(self):
        """Set date range to last 30 days"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        self._date_input.setText(f"{start_date.strftime('%b %d, %Y')} - {end_date.strftime('%b %d, %Y')}")

        c = Theme.get_colors()
        self._last30_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(100, 103, 242, 0.1);
                color: {c.primary};
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(100, 103, 242, 0.2);
            }}
        """)
        self._all_time_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.05);
                color: {c.text_secondary};
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 0.1);
            }}
        """)

    def _set_all_time(self):
        """Set date range to all time"""
        self._date_input.setText("")
        self._date_input.setPlaceholderText("All time (no filter)")

        c = Theme.get_colors()
        self._all_time_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(100, 103, 242, 0.1);
                color: {c.primary};
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(100, 103, 242, 0.2);
            }}
        """)
        self._last30_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.05);
                color: {c.text_secondary};
                border: none;
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 0.1);
            }}
        """)

    def _get_export_data(self) -> Dict:
        """Get data to export based on selections"""
        export_data = {}

        if self._export_jobs.isChecked():
            export_data['jobs'] = self._data.get('jobs', [])

        if self._export_applications.isChecked():
            export_data['applications'] = self._data.get('applications', [])

        if self._export_analytics.isChecked():
            export_data['analytics'] = self._data.get('analytics', {})

        if self._export_profile.isChecked():
            profile = self._data.get('profile', {})
            if self._anonymize_data.isChecked():
                # Anonymize sensitive fields
                profile = {k: v for k, v in profile.items()
                          if k not in ['email', 'phone', 'address']}
            export_data['profile'] = profile

        date_range = self._date_input.text().strip()
        if date_range:
            try:
                start, end = [datetime.strptime(value.strip(), '%b %d, %Y').date() for value in date_range.split(' - ')]
            except ValueError as exc:
                raise ValueError('Use a date range such as Jan 01, 2026 - Jan 31, 2026, or select All time.') from exc
            if start > end:
                raise ValueError('Start date must be on or before the end date.')
            for section, field in [('jobs', 'posted_date'), ('applications', 'applied_date')]:
                if section in export_data:
                    def in_range(record):
                        try:
                            value = datetime.fromisoformat(str(record.get(field))).date()
                            return start <= value <= end
                        except ValueError:
                            return False
                    export_data[section] = [record for record in export_data[section] if in_range(record)]
        return export_data

    def _get_file_extension(self) -> str:
        """Get file extension for selected format"""
        extensions = {'json': '.json', 'csv': '.csv', 'excel': '.xlsx', 'pdf': '.pdf'}
        return extensions.get(self._selected_format, '.json')

    def _start_export(self):
        """Start the export process"""
        # Validate selection
        if not any([
            self._export_jobs.isChecked(),
            self._export_applications.isChecked(),
            self._export_analytics.isChecked(),
            self._export_profile.isChecked()
        ]):
            self.show_error("Error", "Please select at least one data type to export.")
            return

        # Get save path
        ext = self._get_file_extension()
        format_name = self._selected_format.upper()

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Data",
            f"job_hunter_export_{datetime.now().strftime('%Y%m%d')}{ext}",
            f"{format_name} Files (*{ext});;All Files (*)"
        )

        if not file_path:
            return

        # Ensure correct extension
        if not file_path.endswith(ext):
            file_path += ext

        # Get export data
        try:
            export_data = self._get_export_data()
        except ValueError as exc:
            self.show_error('Invalid date range', str(exc))
            return

        # Show progress
        self._progress_frame.setVisible(True)
        self._progress_bar.setValue(0)

        # Start worker
        self._worker = ExportWorker(
            export_data,
            file_path,
            self._selected_format,
            {}
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.completed.connect(self._on_completed)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress(self, value: int, message: str):
        """Handle progress update"""
        self._progress_bar.setValue(value)
        self._progress_label.setText(message)

    def _on_completed(self, file_path: str):
        """Handle export completion"""
        self._progress_frame.setVisible(False)
        self.export_completed.emit(file_path)
        self.show_info("Export Complete", f"Data exported successfully to:\n{file_path}")
        self.accept()

    def _on_error(self, error: str):
        """Handle export error"""
        self._progress_frame.setVisible(False)
        self.show_error("Export Error", f"Failed to export data:\n{error}")

    def set_data(self, data: Dict[str, Any]):
        """Set the data to export"""
        self._data = data
