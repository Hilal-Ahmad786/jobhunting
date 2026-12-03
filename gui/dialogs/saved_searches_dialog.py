#!/usr/bin/env python3
"""Manage saved searches: schedule, enable, run now, delete."""

import time
from typing import Dict, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget
)

from core.utils import telegram_notifier
from core.utils.saved_searches import INTERVALS, SavedSearch, SavedSearchStore, SeenStore, scheduled_sources
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


def _ago(ts: float) -> str:
    if not ts:
        return "never"
    secs = max(0, int(time.time() - ts))
    for limit, unit, div in ((90, "just now", 0), (3600, "min ago", 60), (86400, "h ago", 3600)):
        if secs < limit:
            return unit if div == 0 else f"{secs // div} {unit}"
    return f"{secs // 86400} d ago"


class SavedSearchesDialog(BaseDialog):
    run_requested = pyqtSignal(object)      # SavedSearch
    changed = pyqtSignal()

    def __init__(self, store: SavedSearchStore, seen: SeenStore, running_id: Optional[str] = None, parent=None):
        super().__init__(parent=parent, title="Saved Searches", width=820, height=600)
        self._store = store
        self._seen = seen
        self._running_id = running_id
        self.add_header("Saved searches",
                        "Searched automatically while the app is open; you're alerted only about new jobs.")
        self._build()

    def _build(self):
        c = Theme.get_colors()
        layout = self.get_content_layout()
        layout.setSpacing(10)
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if telegram_notifier.configured():
            tg_text, tg_color = "✓ Telegram alerts are on", c.success
        else:
            tg_text, tg_color = ("Telegram is not set up – you'll get desktop notifications only. "
                                 "Set it up in Settings → API → Telegram alerts."), c.warning
        banner = QLabel(tg_text)
        banner.setWordWrap(True)
        banner.setStyleSheet(f"color: {tg_color}; font-size: 12px; font-weight: 600;")
        layout.addWidget(banner)
        note = QLabel("Scheduled runs use API sources only (no browser windows pop up). "
                      "Alerts need the app to be open; closed or sleeping time is caught up with one run.")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        layout.addWidget(note)

        if not self._store.items:
            empty = QLabel("No saved searches yet.\n\nRun a search on the Job Search page, then press "
                           "“☆ Save search” to be alerted about new matches.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f"color: {c.text_muted}; font-size: 14px; padding: 40px;")
            layout.addWidget(empty)
        for search in self._store.items:
            layout.addWidget(self._row(search, c))
        layout.addStretch()

    def _row(self, search: SavedSearch, c) -> QWidget:
        row = QFrame()
        row.setObjectName("ss_row")
        row.setStyleSheet(f"QFrame#ss_row {{ background: {c.bg_secondary}; border: 1px solid {c.border_light}; "
                          f"border-radius: 12px; }}")
        outer = QVBoxLayout(row)
        outer.setContentsMargins(16, 12, 16, 12)
        outer.setSpacing(8)

        top = QHBoxLayout()
        enabled = QCheckBox(search.name)
        enabled.setChecked(search.enabled)
        enabled.setStyleSheet(StyleSheets.get_checkbox_style() + "QCheckBox { font-size: 14px; font-weight: 600; }")
        enabled.toggled.connect(lambda on, s=search: self._update(s, enabled=on))
        top.addWidget(enabled, 1)

        interval = QComboBox()
        for minutes, label in INTERVALS:
            interval.addItem(label, minutes)
        interval.setCurrentIndex(max(0, interval.findData(search.interval_minutes)))
        interval.setStyleSheet(StyleSheets.get_combobox_style() +
                               "QComboBox { padding: 4px 10px; padding-right: 28px; min-height: 22px; font-size: 12px; }")
        interval.setFixedHeight(34)
        interval.currentIndexChanged.connect(lambda _i, s=search, w=interval: self._update(s, interval_minutes=w.currentData()))
        top.addWidget(interval)

        run = QPushButton("Running…" if search.id == self._running_id else "Run now")
        run.setEnabled(search.id != self._running_id)
        run.setStyleSheet(StyleSheets.get_button_style("secondary"))
        run.clicked.connect(lambda _=False, s=search: self._run_now(s))
        top.addWidget(run)
        delete = QPushButton("Delete")
        delete.setStyleSheet(StyleSheets.get_button_style("secondary"))
        delete.clicked.connect(lambda _=False, s=search: self._delete(s))
        top.addWidget(delete)
        outer.addLayout(top)

        sources = scheduled_sources(search.query)
        detail = QLabel(f"{search.summary()}  ·  {len(sources)} API source{'s' if len(sources) != 1 else ''}")
        detail.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px;")
        outer.addWidget(detail)

        if search.last_error:
            status = f"Last run {_ago(search.last_run)}: {search.last_error}"
            color = c.warning
        elif search.last_run:
            status = f"Last run {_ago(search.last_run)} · {search.last_total} matches · {search.last_new} new"
            color = c.text_muted
        else:
            status = "Not run yet"
            color = c.text_muted
        if not sources:
            status, color = "No API sources selected – this search can't run on a schedule.", c.warning
        stat = QLabel(status)
        stat.setWordWrap(True)
        stat.setStyleSheet(f"color: {color}; font-size: 12px;")
        outer.addWidget(stat)
        return row

    def _update(self, search: SavedSearch, **changes):
        for key, value in changes.items():
            setattr(search, key, value)
        self._store.save()
        self.changed.emit()

    def _run_now(self, search: SavedSearch):
        self.run_requested.emit(search)
        self.accept()

    def _delete(self, search: SavedSearch):
        if QMessageBox.question(self, "Delete saved search", f"Delete “{search.name}”?") \
                == QMessageBox.StandardButton.Yes:
            self._store.remove(search.id)
            self._seen.forget(search.id)
            self.changed.emit()
            self._build()
