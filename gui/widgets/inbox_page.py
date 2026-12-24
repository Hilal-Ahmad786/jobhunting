#!/usr/bin/env python3
"""Review Inbox: new jobs ranked by match, one decision at a time (approve / skip / save)."""

from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QSizePolicy, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QMenu, QPushButton, QScrollArea,
    QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
)

from core.utils.inbox_store import SKIP_REASONS
from core.utils.job_matcher import MatchResult
from gui.widgets.brand_widgets import PageHeader, IconChip
from gui.styles import icons
from gui.styles.theme import StyleSheets, Theme
from gui.widgets.job_details_panel import JobDetailsPanel
from gui.widgets.results_view import _company_name, _location_text


def _age_text(job: Dict) -> str:
    from datetime import datetime
    posted = job.get('posted_date')
    if not posted:
        return "--"
    if not isinstance(posted, datetime):
        try:
            posted = datetime.fromisoformat(str(posted)[:19])
        except ValueError:
            return "--"
    days = (datetime.now() - posted.replace(tzinfo=None)).days
    return "today" if days <= 0 else f"{days}d"


class InboxPage(QWidget):
    approve_requested = pyqtSignal(dict)
    skip_requested = pyqtSignal(dict, str)
    save_requested = pyqtSignal(dict)
    open_requested = pyqtSignal(dict)
    prepare_cv_requested = pyqtSignal(dict)
    cover_letter_requested = pyqtSignal(dict)
    undo_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    min_score_changed = pyqtSignal(int)

    COLUMNS = ["Match", "Title", "Company", "Location", "Source", "Age"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: List[Tuple[Dict, MatchResult]] = []
        self._c = c = Theme.get_colors()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        # ---- header
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = PageHeader("Decide", "Review Inbox")
        self._subtitle = QLabel("")
        self._subtitle.setStyleSheet(f"font-size: 13px; color: {c.text_secondary};")
        title_box.addWidget(title)
        title_box.addWidget(self._subtitle)
        header.addLayout(title_box)
        header.addStretch()

        min_label = QLabel("Min match")
        min_label.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        header.addWidget(min_label)
        self._min = QComboBox()
        for value in (0, 30, 40, 45, 50, 60, 70, 80):
            self._min.addItem("Any" if value == 0 else f"{value}%+", value)
        self._min.setStyleSheet(StyleSheets.get_combobox_style() +
                                "QComboBox { padding: 4px 10px; padding-right: 28px; min-height: 22px; min-width: 70px; font-size: 12px; }")
        self._min.setFixedHeight(34)
        self._min.currentIndexChanged.connect(lambda _i: self.min_score_changed.emit(self._min.currentData()))
        header.addWidget(self._min)

        self._undo_btn = QPushButton("  Undo")
        self._undo_btn.setIcon(icons.icon("ArrowUturnLeft", Theme.get_colors().text_primary, 18, 1.7))
        self._undo_btn.setIconSize(QSize(18, 18))
        self._undo_btn.setToolTip("Undo the last decision (Ctrl+Z)")
        self._undo_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        self._undo_btn.clicked.connect(self.undo_requested)
        header.addWidget(self._undo_btn)
        settings_btn = QPushButton("  Match settings")
        settings_btn.setIcon(icons.icon("AdjustmentsHorizontal", Theme.get_colors().text_primary, 18, 1.7))
        settings_btn.setIconSize(QSize(18, 18))
        settings_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        settings_btn.clicked.connect(self.settings_requested)
        header.addWidget(settings_btn)
        root.addLayout(header)

        # ---- empty state
        self._empty = QFrame()
        self._empty.setObjectName("inbox_empty")
        self._empty.setStyleSheet(f"QFrame#inbox_empty {{ background: {c.bg_secondary}; "
                                  f"border: 1px dashed {c.border_light}; border-radius: 16px; }}")
        empty_layout = QVBoxLayout(self._empty)
        empty_layout.setContentsMargins(24, 60, 24, 60)
        self._empty_title = QLabel("Inbox zero \U0001F389")
        self._empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_title.setStyleSheet(f"font-size: 20px; font-weight: 700; color: {c.text_primary};")
        self._empty_hint = QLabel("")
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_hint.setWordWrap(True)
        self._empty_hint.setStyleSheet(f"font-size: 13px; color: {c.text_muted};")
        empty_layout.addWidget(self._empty_title)
        empty_layout.addWidget(self._empty_hint)
        root.addWidget(self._empty, 1)

        # ---- queue + detail
        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setChildrenCollapsible(False)

        left = QFrame()
        left.setObjectName("inbox_left")
        left.setStyleSheet(f"QFrame#inbox_left {{ background: {c.bg_secondary}; "
                           f"border: 1px solid {c.border_light}; border-radius: 16px; }}")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(14, 14, 14, 14)
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setStyleSheet(StyleSheets.get_table_style() + f"""
            QTableWidget {{ background: transparent; border: none; }}
            QTableWidget::item {{ padding: 10px 8px; border-bottom: 1px solid {c.border_light}; }}
            QTableWidget::item:selected {{ background-color: rgba(14, 124, 123, 0.20); color: {c.text_primary}; }}
        """)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(False)
        self.table.setShowGrid(False)
        header_view = self.table.horizontalHeader()
        header_view.setMinimumSectionSize(60)
        for col, width in enumerate((84, 250, 130, 110, 90, 56)):
            header_view.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            header_view.resizeSection(col, width)
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)     # title takes the spare room
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.table.currentCellChanged.connect(lambda row, *_: self._show(row))
        left_layout.addWidget(self.table)
        self._splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        self._match_card = QFrame()
        self._match_card.setObjectName("match_card")
        self._match_card.setStyleSheet(f"QFrame#match_card {{ background: {c.bg_secondary}; "
                                       f"border: 1px solid {c.border_light}; border-radius: 16px; }}")
        self._match_card.setMinimumHeight(150)
        self._match_card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        card_layout = QHBoxLayout(self._match_card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(16)
        self._score_label = QLabel("")
        self._score_label.setFixedWidth(104)
        self._score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self._score_label)
        self._why = QLabel("")
        self._why.setWordWrap(True)
        self._why.setTextFormat(Qt.TextFormat.RichText)
        self._why.setStyleSheet(f"color: {c.text_secondary}; font-size: 13px;")
        self._why.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        card_layout.addWidget(self._why, 1)
        right_layout.addWidget(self._match_card)

        self.details = JobDetailsPanel()
        self.details.apply_clicked.connect(self.approve_requested)
        self.details.bookmark_clicked.connect(self.save_requested)
        self.details.optimize_cv_clicked.connect(self.prepare_cv_requested)
        self.details.cover_letter_clicked.connect(self.cover_letter_requested)
        right_layout.addWidget(self.details, 1)
        self._splitter.addWidget(right)
        self._splitter.setStretchFactor(0, 3)
        self._splitter.setStretchFactor(1, 2)
        self._splitter.setSizes([600, 560])
        left.setMinimumWidth(420)
        right.setMinimumWidth(430)
        root.addWidget(self._splitter, 1)

        # ---- action bar
        self._bar = QFrame()
        self._bar.setObjectName("inbox_bar")
        self._bar.setStyleSheet(f"QFrame#inbox_bar {{ background: {c.bg_secondary}; "
                                f"border: 1px solid {c.border_light}; border-radius: 14px; }}")
        bar = QHBoxLayout(self._bar)
        bar.setContentsMargins(14, 10, 14, 10)
        bar.setSpacing(10)
        approve = QPushButton("  Approve  (A)")
        approve.setIcon(icons.icon("Check", "#ffffff", 18, 1.7))
        approve.setIconSize(QSize(18, 18))
        approve.setToolTip("Add to Applications as a draft and open the posting so you can apply")
        approve.setStyleSheet(StyleSheets.get_button_style("primary"))
        approve.clicked.connect(lambda: self._emit_current(self.approve_requested))
        self._skip_btn = QPushButton("  Skip  (S)")
        self._skip_btn.setIcon(icons.icon("XMark", Theme.get_colors().text_primary, 18, 1.7))
        self._skip_btn.setIconSize(QSize(18, 18))
        self._skip_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        self._skip_btn.clicked.connect(lambda: self._emit_skip("other"))
        skip_menu = QPushButton("")
        skip_menu.setIcon(icons.icon("ChevronDown", Theme.get_colors().text_primary, 16, 1.8))
        skip_menu.setToolTip("Skip with a reason")
        skip_menu.setFixedWidth(44)
        skip_menu.setStyleSheet(StyleSheets.get_button_style("secondary") +
                                "QPushButton { min-width: 0; padding: 8px 0; } QPushButton::menu-indicator { image: none; width: 0; }")
        menu = QMenu(skip_menu)
        for reason_id, label in SKIP_REASONS.items():
            menu.addAction(label).triggered.connect(lambda _=False, r=reason_id: self._emit_skip(r))
        skip_menu.setMenu(menu)
        save = QPushButton("  Save  (B)")
        save.setIcon(icons.icon("Bookmark", Theme.get_colors().text_primary, 18, 1.7))
        save.setIconSize(QSize(18, 18))
        save.setToolTip("Bookmark for later")
        save.setStyleSheet(StyleSheets.get_button_style("secondary"))
        save.clicked.connect(lambda: self._emit_current(self.save_requested))
        open_btn = QPushButton("  Open  (O)")
        open_btn.setIcon(icons.icon("ArrowTopRightOnSquare", Theme.get_colors().text_primary, 18, 1.7))
        open_btn.setIconSize(QSize(18, 18))
        open_btn.setToolTip("Open the posting in your browser without deciding")
        open_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        open_btn.clicked.connect(lambda: self._emit_current(self.open_requested, advance=False))
        cv = QPushButton("  Prepare CV  (C)")
        cv.setIcon(icons.icon("Sparkles", Theme.get_colors().text_primary, 18, 1.7))
        cv.setIconSize(QSize(18, 18))
        cv.setToolTip("Tailor your CV and cover letter for this job")
        cv.setStyleSheet(StyleSheets.get_button_style("secondary"))
        cv.clicked.connect(lambda: self._emit_current(self.prepare_cv_requested, advance=False))
        for w in (approve, self._skip_btn, skip_menu, save, open_btn, cv):
            bar.addWidget(w)
        bar.addStretch()
        hint = QLabel("↑↓ to browse")
        hint.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        bar.addWidget(hint)
        root.addWidget(self._bar)

        # ---- keyboard
        for key, action in (("A", lambda: self._emit_current(self.approve_requested)),
                            ("S", lambda: self._emit_skip("other")),
                            ("B", lambda: self._emit_current(self.save_requested)),
                            ("O", lambda: self._emit_current(self.open_requested, advance=False)),
                            ("C", lambda: self._emit_current(self.prepare_cv_requested, advance=False)),
                            ("Ctrl+Z", self.undo_requested.emit)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(action)

        self.set_items([])

    # ---------------------------------------------------------------- data
    def set_min_score(self, value: int):
        self._min.blockSignals(True)
        index = self._min.findData(value)
        self._min.setCurrentIndex(index if index >= 0 else 0)
        self._min.blockSignals(False)

    def set_user_skills(self, skills: List[str]):
        self._skills = skills

    def set_items(self, items: List[Tuple[Dict, MatchResult]], hint: str = ""):
        """Replace the queue; keeps the current selection when that job is still there."""
        keep = (self.current_job() or {}).get('url')
        self._items = list(items)
        self.table.blockSignals(True)
        self.table.setRowCount(len(self._items))
        c = self._c
        for row, (job, match) in enumerate(self._items):
            color = QColor(c.success if match.tier == "strong" else c.warning if match.tier == "good" else c.text_muted)
            score_item = QTableWidgetItem(f"{match.score}%")
            score_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            score_item.setForeground(QBrush(color))
            font = score_item.font()
            font.setBold(True)
            score_item.setFont(font)
            self.table.setItem(row, 0, score_item)
            for col, value in enumerate((job.get('title', 'Untitled'), _company_name(job), _location_text(job),
                                         job.get('source', ''), _age_text(job)), start=1):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, col, item)
        self.table.blockSignals(False)

        has = bool(self._items)
        self._empty.setVisible(not has)
        self._splitter.setVisible(has)
        self._bar.setVisible(has)
        self._undo_btn.setEnabled(True)
        self._subtitle.setText(f"{len(self._items)} to review · best match first" if has
                               else "Nothing waiting for a decision")
        self._empty_hint.setText(hint or "New jobs from your searches will appear here, best match first.")
        if has:
            row = next((i for i, (j, _m) in enumerate(self._items) if j.get('url') == keep), 0)
            self.table.selectRow(row)
            self._show(row)
            self.table.setFocus()

    def remove_job(self, job: Dict):
        """Drop a decided job and move to the next one."""
        row = next((i for i, (j, _m) in enumerate(self._items) if j.get('url') == job.get('url')), -1)
        if row < 0:
            return
        self._items.pop(row)
        self.table.blockSignals(True)
        self.table.removeRow(row)
        self.table.blockSignals(False)
        self._subtitle.setText(f"{len(self._items)} to review · best match first" if self._items
                               else "Nothing waiting for a decision")
        if not self._items:
            self._empty.setVisible(True)
            self._splitter.setVisible(False)
            self._bar.setVisible(False)
            self._empty_hint.setText("You've reviewed everything. New matches will show up here.")
            return
        nxt = min(row, len(self._items) - 1)
        self.table.selectRow(nxt)
        self._show(nxt)
        self.table.setFocus()

    def count(self) -> int:
        return len(self._items)

    def current_job(self) -> Optional[Dict]:
        row = self.table.currentRow()
        return self._items[row][0] if 0 <= row < len(self._items) else None

    # ------------------------------------------------------------- internals
    def _show(self, row: int):
        if not (0 <= row < len(self._items)):
            return
        job, match = self._items[row]
        c = self._c
        color = c.success if match.tier == "strong" else c.warning if match.tier == "good" else c.text_muted
        self._score_label.setText(f"<span style='font-size:30px;font-weight:700;color:{color}'>{match.score}%</span>"
                                  f"<br><span style='font-size:11px;color:{c.text_muted}'>{match.tier.upper()} MATCH</span>")
        lines = [f"<span style='color:{c.success}'>✓</span> {r}" for r in match.reasons]
        lines += [f"<span style='color:{c.warning}'>⚠</span> {w}" for w in match.warnings]
        self._why.setText("<br>".join(lines) or "No strong signals.")
        job['match_score'] = match.score      # the details ring shows the same number as the list
        self.details.set_job(job)
        if getattr(self, '_skills', None):
            self.details.set_user_skills(self._skills)

    def _emit_current(self, signal, advance: bool = True):
        job = self.current_job()
        if job:
            signal.emit(job)

    def _emit_skip(self, reason: str):
        job = self.current_job()
        if job:
            self.skip_requested.emit(job, reason)
