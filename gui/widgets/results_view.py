#!/usr/bin/env python3
"""Interactive search results: filterable/sortable table, reusable in the page and a pop-out window."""

from core.utils.links import posting_url
from core.ingest.external_jobs import clean_title
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
)

from core.scrapers.browser_sources import clean_url
from core.utils.location_data import normalize
from gui.styles.theme import StyleSheets, Theme

# ------------------------------------------------------------------ helpers

def _company_name(job: Dict) -> str:
    company = job.get('company', {})
    return company.get('name', 'Unknown') if isinstance(company, dict) else str(company or 'Unknown')


def _location_text(job: Dict) -> str:
    location = job.get('location', {})
    if isinstance(location, dict):
        return location.get('city') or ('Remote' if location.get('is_remote') else 'Unknown')
    return str(location) if location else 'Unknown'


def _is_remote(job: Dict) -> bool:
    location = job.get('location', {})
    if isinstance(location, dict) and location.get('is_remote'):
        return True
    return 'remote' in normalize(f"{_location_text(job)} {job.get('title', '')}")


def _salary_value(job: Dict) -> float:
    salary = job.get('salary')
    if isinstance(salary, dict):
        return float(salary.get('min_amount') or salary.get('max_amount') or 0)
    return 0.0


def _build_blob(job: Dict) -> str:
    """Everything the filter box searches (accent-insensitive: 'insaat' finds '\u0130n\u015faat')."""
    return normalize(" ".join([
        job.get('title', ''), _company_name(job), _location_text(job), job.get('source', ''),
        str(job.get('description', ''))[:800], " ".join(map(str, (job.get('extra_data') or {}).get('tags', []))),
    ]))


def _job_key(job: Dict) -> str:
    url = (job.get('url') or '').split('#')[0].strip()
    if url:
        return url
    return f"{job.get('title', '')}|{_company_name(job)}".lower()


SORTS: Dict[str, Optional[Callable]] = {
    "Relevance": None,
    "Newest first": (lambda j: str(j.get('posted_date') or ''), True),
    "Title A–Z": (lambda j: normalize(j.get('title', '')), False),
    "Company A–Z": (lambda j: normalize(_company_name(j)), False),
    "Salary (high → low)": (_salary_value, True),
    "Source": (lambda j: normalize(j.get('source', '')), False),
}

TYPE_LABELS = {'it': 'IT / Programming', 'civil': 'Civil engineering', 'marketing': 'Marketing',
               'freelance': 'Freelance', 'other': 'Other'}


# -------------------------------------------------------------------- table

class JobTableWidget(QTableWidget):
    shared_blocklist = None      # one Blocklist shared by every results table/window
    """Job table that keeps the full result set and shows a filtered/sorted view of it."""

    job_selected = pyqtSignal(dict)
    job_double_clicked = pyqtSignal(dict)
    view_changed = pyqtSignal(int, int)     # shown, total

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all: List[Dict] = []
        self._jobs: List[Dict] = []          # what is currently displayed
        self._text = ""
        self._source = ""
        self._type = ""
        self._remote_only = False
        self._new_only = False
        self._search_keys: Optional[set] = None     # None = all searches
        self._new_urls: set = set()
        self._sort = "Relevance"
        self._blobs: Dict[int, str] = {}     # id(job) -> searchable text (kept out of the job dicts)

        self.setColumnCount(6)
        self.setHorizontalHeaderLabels(["Title", "Company", "Location", "Salary", "Source", "Posted"])
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.setStyleSheet(StyleSheets.get_table_style())
        self.verticalHeader().setVisible(False)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)

        header = self.horizontalHeader()
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(70)
        for col, width in ((0, 230), (1, 120), (2, 100), (3, 76), (4, 84), (5, 84)):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            header.resizeSection(col, width)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)         # title takes the spare room
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.itemClicked.connect(lambda _item: self._emit_selected(self.job_selected))
        self.itemDoubleClicked.connect(lambda _item: self._emit_selected(self.job_double_clicked))
        self.currentCellChanged.connect(lambda row, *_: self._emit_selected(self.job_selected)
                                        if self.hasFocus() else None)   # arrow-key navigation

    # --- data
    def set_jobs(self, jobs: List[Dict]):
        self._all = list(jobs)
        self._blobs = {k: v for k, v in self._blobs.items() if k in {id(j) for j in self._all}}
        self.refresh_view()

    def add_job(self, job: Dict):
        self._all.append(job)
        self.refresh_view()

    def get_jobs(self) -> List[Dict]:
        return list(self._all)

    def shown_jobs(self) -> List[Dict]:
        return list(self._jobs)

    def get_selected_job(self) -> Optional[Dict]:
        row = self.currentRow()
        return self._jobs[row] if 0 <= row < len(self._jobs) else None

    def sources(self) -> List[str]:
        return sorted({j.get('source', '') for j in self._all if j.get('source')})

    def types(self) -> List[str]:
        return sorted({str(j.get('job_type', '')) for j in self._all if j.get('job_type')})

    # --- view controls
    def set_new_urls(self, urls):
        """URLs to flag as NEW (from saved-search alerts)."""
        self._new_urls = set(urls)
        self.refresh_view()

    def new_count(self) -> int:
        return sum(1 for j in self._all if j.get('url') in self._new_urls)

    def set_search_keys(self, keys: Optional[set]):
        """Restrict the view to jobs found by one search (None = show all)."""
        self._search_keys = keys          # kept by reference: a running search keeps adding to it
        self.refresh_view()

    def set_filters(self, text: str = None, source: str = None, job_type: str = None,
                    remote_only: bool = None, sort: str = None, new_only: bool = None):
        if text is not None:
            self._text = normalize(text)
        if source is not None:
            self._source = source
        if job_type is not None:
            self._type = job_type
        if remote_only is not None:
            self._remote_only = remote_only
        if sort is not None:
            self._sort = sort
        if new_only is not None:
            self._new_only = new_only
        self.refresh_view()

    def blocked_count(self) -> int:
        bl = JobTableWidget.shared_blocklist
        return sum(1 for j in self._all if bl.is_blocked(j)) if bl else 0

    def _passes(self, job: Dict) -> bool:
        if JobTableWidget.shared_blocklist and JobTableWidget.shared_blocklist.is_blocked(job):
            return False
        if self._source and job.get('source') != self._source:
            return False
        if self._type and str(job.get('job_type', '')) != self._type:
            return False
        if self._remote_only and not _is_remote(job):
            return False
        if self._new_only and job.get('url') not in self._new_urls:
            return False
        if self._search_keys is not None:
            key = _job_key(job)
            if key not in self._search_keys and clean_url(key) not in self._search_keys:
                return False
        if self._text:
            blob = self._blobs.get(id(job))
            if blob is None:
                blob = self._blobs[id(job)] = _build_blob(job)
            return all(token in blob for token in self._text.split())
        return True

    def refresh_view(self):
        selected_url = (self.get_selected_job() or {}).get('url')
        jobs = [j for j in self._all if self._passes(j)]
        sort = SORTS.get(self._sort)
        if sort:
            key, reverse = sort
            jobs.sort(key=key, reverse=reverse)
        self._jobs = jobs
        self._render(selected_url)
        self.view_changed.emit(len(jobs), len(self._all))

    def _render(self, keep_url: Optional[str] = None):
        self.setUpdatesEnabled(False)
        self.clearSelection()
        self.setRowCount(len(self._jobs))
        restore_row = -1
        for row, job in enumerate(self._jobs):
            salary = job.get('salary')
            if isinstance(salary, dict) and salary.get('min_amount'):
                sal = f"{salary.get('min_amount', 0):,.0f} {salary.get('currency', '')}/{salary.get('period', 'year')}"
            else:
                sal = str((job.get('extra_data') or {}).get('salary_text') or '') or '\u2014'
            posted = job.get('posted_date')
            posted_str = (posted.strftime('%Y-%m-%d') if hasattr(posted, 'strftime') else str(posted)[:10]) if posted else '\u2014'
            title = clean_title(job.get('title', 'Unknown'))
            if job.get('url') in self._new_urls:
                title = "\u25cf NEW  " + title
            values = [title, _company_name(job), _location_text(job), sal,
                      job.get('source', 'Unknown'), posted_str]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.setItem(row, col, item)
            if keep_url and job.get('url') == keep_url:
                restore_row = row
        if restore_row >= 0:
            self.selectRow(restore_row)
        # Columns that are empty for every row only waste room the title needs
        self.setColumnHidden(3, bool(self._jobs) and all(self.item(r, 3).text() == '\u2014' for r in range(len(self._jobs))))
        self.setColumnHidden(5, bool(self._jobs) and all(self.item(r, 5).text() == '\u2014' for r in range(len(self._jobs))))
        self.setUpdatesEnabled(True)

    def _emit_selected(self, signal):
        job = self.get_selected_job()
        if job:
            signal.emit(job)


# ------------------------------------------------------------------ view

class ResultsView(QWidget):
    """Filter bar + table. Same widget is used in the Job Search page and in the pop-out window."""

    job_selected = pyqtSignal(dict)
    job_double_clicked = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        c = Theme.get_colors()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        combo_css = StyleSheets.get_combobox_style() + \
            "QComboBox { padding: 4px 8px; padding-right: 22px; min-height: 22px; min-width: 30px; font-size: 12px; }"
        self._search = QComboBox()
        self._source = QComboBox()
        self._type = QComboBox()
        self._sort = QComboBox()
        for combo in (self._search, self._source, self._type, self._sort):
            combo.setStyleSheet(combo_css)
            combo.setFixedHeight(34)
            combo.setCursor(Qt.CursorShape.PointingHandCursor)
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(4)
        self._search.setToolTip("Show jobs from one search only")
        self._search_sets: list = []
        self._search.addItem("All results")
        self._source.addItem("All sources", "")
        self._type.addItem("All types", "")
        for name in SORTS:
            self._sort.addItem(name)

        self._filter = QLineEdit()
        self._filter.setPlaceholderText("Filter\u2026 (title, company, place)")
        self._filter.setClearButtonEnabled(True)
        self._filter.setStyleSheet(
            StyleSheets.get_input_style() + "QLineEdit { padding: 4px 12px; min-height: 22px; font-size: 13px; }")
        self._filter.setFixedHeight(34)

        self._new = QCheckBox("New")
        self._new.setToolTip("Show only jobs found by your saved searches since you last looked")
        self._new.setStyleSheet(StyleSheets.get_checkbox_style())
        self._remote = QCheckBox("Remote")
        self._remote.setToolTip("Show remote jobs only")
        self._remote.setStyleSheet(StyleSheets.get_checkbox_style())
        self._count = QLabel("")
        self._count.setStyleSheet(f"color: {c.text_muted}; font-size: 12px; background: transparent;")

        # Two compact rows (the table needs the vertical space)
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        search_label = QLabel("Search")
        search_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; font-weight: 600; background: transparent;")
        row1.addWidget(search_label)
        row1.addWidget(self._search, 3)
        row1.addWidget(self._filter, 2)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)
        row2.addWidget(self._source, 1)
        row2.addWidget(self._type, 1)
        row2.addWidget(self._sort, 1)
        row2.addSpacing(6)
        row2.addWidget(self._remote)
        row2.addSpacing(10)
        row2.addWidget(self._new)
        layout.addLayout(row2)

        self.table = JobTableWidget()
        self.table.setStyleSheet(self.table.styleSheet() + f"""
            QTableWidget {{ background-color: transparent; border: none; gridline-color: {c.border_light}; }}
            QTableWidget::item {{ padding: 10px 8px; border-bottom: 1px solid {c.border_light}; }}
            QTableWidget::item:selected {{ background-color: rgba(14, 124, 123, 0.15); color: {c.text_primary}; }}
        """)
        self.table.setMinimumHeight(260)
        layout.addWidget(self.table, 1)
        self._count.setFixedHeight(22)
        layout.addWidget(self._count)

        self.table.job_selected.connect(self.job_selected)
        self.table.job_double_clicked.connect(self.job_double_clicked)
        self.table.view_changed.connect(self._on_view_changed)
        self._filter.textChanged.connect(lambda t: self.table.set_filters(text=t))
        self._source.currentIndexChanged.connect(lambda _i: self.table.set_filters(source=self._source.currentData() or ""))
        self._type.currentIndexChanged.connect(lambda _i: self.table.set_filters(job_type=self._type.currentData() or ""))
        self._remote.toggled.connect(lambda on: self.table.set_filters(remote_only=on))
        self._new.toggled.connect(lambda on: self.table.set_filters(new_only=on))
        self._search.currentIndexChanged.connect(self._on_search_choice)
        self._sort.currentTextChanged.connect(lambda s: self.table.set_filters(sort=s))

    # --- table-compatible API (the page code used these on the old table)
    def set_jobs(self, jobs: List[Dict]):
        self.table.set_jobs(jobs)

    def add_job(self, job: Dict):
        self.table.add_job(job)

    def get_jobs(self) -> List[Dict]:
        return self.table.get_jobs()

    def get_selected_job(self) -> Optional[Dict]:
        return self.table.get_selected_job()

    def set_filter_text(self, text: str):
        self._filter.setText(text)

    def set_new_urls(self, urls):
        self.table.set_new_urls(urls)

    def set_search_options(self, options, select_index: Optional[int] = None):
        """options: list of (label, live_set_of_job_keys). Combo index 0 is always 'All results'."""
        current = self._search.currentIndex()
        self._search.blockSignals(True)
        self._search.clear()
        self._search.addItem("All results")
        self._search_sets = []
        for label, keys in options:
            self._search.addItem(label)
            self._search_sets.append(keys)
        index = select_index if select_index is not None else (current if current < self._search.count() else 0)
        self._search.setCurrentIndex(index)
        self._search.blockSignals(False)
        self._apply_search_choice()

    def _apply_search_choice(self):
        index = self._search.currentIndex()
        self.table.set_search_keys(None if index <= 0 or index > len(self._search_sets)
                                   else self._search_sets[index - 1])

    def _on_search_choice(self, _index: int):
        self._apply_search_choice()

    def clear_filters(self):
        self._search.setCurrentIndex(0)
        self._filter.clear()
        self._source.setCurrentIndex(0)
        self._type.setCurrentIndex(0)
        self._remote.setChecked(False)
        self._new.setChecked(False)
        self._sort.setCurrentIndex(0)

    # --- internals
    def _on_view_changed(self, shown: int, total: int):
        self._refresh_combo(self._source, self.table.sources(), "All sources", lambda v: v)
        self._refresh_combo(self._type, self.table.types(), "All types", lambda v: TYPE_LABELS.get(v, v.title()))
        filtered = shown != total
        new = self.table.new_count()
        base = f"{shown} of {total} jobs" if filtered else f"{total} jobs"
        self._count.setText(f"{base}  \u00b7  {new} new" if new else base)

    @staticmethod
    def _refresh_combo(combo: QComboBox, values: List[str], all_label: str, label_for):
        current = combo.currentData() or ""
        existing = [combo.itemData(i) for i in range(1, combo.count())]
        if existing == values:
            return
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(all_label, "")
        for value in values:
            combo.addItem(label_for(value), value)
        index = combo.findData(current)
        combo.setCurrentIndex(index if index >= 0 else 0)
        combo.blockSignals(False)


# ---------------------------------------------------------------- pop-out

class ResultsWindow(QWidget):
    """Separate window: filterable results + job details, stays in sync with the main search."""

    apply_clicked = pyqtSignal(dict)
    bookmark_clicked = pyqtSignal(dict)
    optimize_cv_clicked = pyqtSignal(dict)
    closed = pyqtSignal(object)

    def __init__(self, jobs: List[Dict], user_skills: Optional[List[str]] = None, parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        from gui.widgets.job_details_panel import JobDetailsPanel
        c = Theme.get_colors()
        self.setWindowTitle("Search Results")
        self.resize(1380, 800)
        self.setStyleSheet(f"ResultsWindow {{ background-color: {c.bg_primary}; }}")
        self._skills = user_skills or []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)
        title = QLabel("Search Results")
        title.setStyleSheet(f"font-size: 20px; font-weight: 700; color: {c.text_primary};")
        root.addWidget(title)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        left = QFrame()
        left.setObjectName("rw_left")
        left.setStyleSheet(f"QFrame#rw_left {{ background-color: {c.bg_secondary}; "
                           f"border: 1px solid {c.border_light}; border-radius: 16px; }}")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 16, 16)
        self.view = ResultsView()
        left_layout.addWidget(self.view)
        splitter.addWidget(left)

        self.details = JobDetailsPanel()
        self.details.apply_clicked.connect(self.apply_clicked)
        self.details.bookmark_clicked.connect(self.bookmark_clicked)
        self.details.optimize_cv_clicked.connect(self.optimize_cv_clicked)
        splitter.addWidget(self.details)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([740, 600])
        root.addWidget(splitter, 1)

        self.view.job_selected.connect(self._show_job)
        self.view.job_double_clicked.connect(self._open_in_browser)
        self.view.set_jobs(jobs)

    def _show_job(self, job: Dict):
        self.details.set_job(job)
        if self._skills:
            self.details.set_user_skills(self._skills)

    @staticmethod
    def _open_in_browser(job: Dict):
        import webbrowser
        if job.get('url'):
            webbrowser.open(posting_url(job))

    def sync(self, jobs: List[Dict]):
        """Push the main window's current results (keeps filters/selection)."""
        self.view.set_jobs(jobs)

    def closeEvent(self, event):
        self.closed.emit(self)
        super().closeEvent(event)
