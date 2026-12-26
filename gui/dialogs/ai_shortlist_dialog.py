#!/usr/bin/env python3
"""AI shortlist: the jobs OpenAI judged worth applying to, with its reason, red flags and the CV to attach."""
from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


def _btn(text: str, kind: str = "secondary") -> QPushButton:
    b = QPushButton(text)
    b.setStyleSheet(StyleSheets.get_button_style(kind) + "QPushButton { min-width: 0; padding: 0 16px; min-height: 36px; max-height: 36px; }")
    return b


class AIShortlistDialog(BaseDialog):
    """Non-modal so the search keeps running; `refresh()` redraws after a run finishes."""

    def __init__(self, get_rows: Callable[[], List[Dict]], run_now: Callable[[], None], approve: Callable[[Dict], None],
                 open_posting: Callable[[Dict], None], open_kit: Callable[[Dict], None], daily: bool,
                 set_daily: Callable[[bool], None], parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="AI shortlist", width=860, height=760)
        self._get_rows, self._approve, self._open, self._kit = get_rows, approve, open_posting, open_kit
        c = Theme.get_colors()
        self.add_header("AI shortlist", "OpenAI reads the best-scoring jobs and keeps the ones worth your time. "
                                        "It never applies \u2013 you do.")
        layout = self.get_content_layout()
        top = QHBoxLayout()
        self._run = _btn("Run now", "primary")
        self._run.clicked.connect(lambda: (self._run.setEnabled(False), self._status.setText("Asking OpenAI\u2026"), run_now()))
        self._status = QLabel("")
        self._status.setWordWrap(True)
        self._status.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        self._daily = QCheckBox("Run every morning (about 08:30) and send the picks to Telegram")
        self._daily.setStyleSheet(f"color: {c.text_primary}; font-size: 13px;")
        self._daily.setChecked(daily)
        self._daily.toggled.connect(set_daily)
        top.addWidget(self._run)
        top.addWidget(self._status, 1)
        layout.addLayout(top)
        layout.addWidget(self._daily)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        layout.addWidget(self._scroll, 1)
        note = QLabel("Uses your OpenAI key (a few cents per run). Job text and CV headlines are sent to OpenAI. "
                      "Scores are advice \u2013 read the ad before you apply.")
        note.setWordWrap(True)
        note.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        layout.addWidget(note)
        close = self.add_custom_button("Close", style="secondary", callback=self.close)
        close.setStyleSheet(StyleSheets.get_button_style("secondary") + "QPushButton { min-width: 0; padding: 0 24px; min-height: 40px; max-height: 40px; }")
        self.refresh()

    def set_status(self, text: str, done: bool = True):
        self._status.setText(text)
        if done:
            self._run.setEnabled(True)

    def refresh(self):
        c = Theme.get_colors()
        inner, lay = QWidget(), QVBoxLayout()
        lay.setSpacing(10)
        inner.setLayout(lay)
        rows = self._get_rows()
        if not rows:
            empty = QLabel("No picks yet. Press \u201cRun now\u201d to have OpenAI judge today\u2019s best jobs.")
            empty.setStyleSheet(f"color: {c.text_muted};")
            lay.addWidget(empty)
        for row in rows:
            lay.addWidget(self._card(row))
        lay.addStretch()
        self._scroll.setWidget(inner)

    def _card(self, row: Dict) -> QFrame:
        c = Theme.get_colors()
        card = QFrame()
        card.setObjectName("shortlistCard")
        card.setStyleSheet(f"QFrame#shortlistCard {{ background: {c.bg_secondary}; border: 1px solid {c.border_light}; border-radius: 12px; }}")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)
        head = QLabel(f"<b>{row['fit']}%</b>  \u00b7  {_esc(row['title'])} \u2013 {_esc(row['company'])}")
        head.setWordWrap(True)
        head.setStyleSheet(f"font-size: 14px; color: {c.text_primary}; border: none; background: transparent;")
        lay.addWidget(head)
        reason = QLabel(_esc(row.get("reason", "")))
        reason.setWordWrap(True)
        reason.setStyleSheet(f"font-size: 13px; color: {c.text_primary}; border: none; background: transparent;")
        lay.addWidget(reason)
        meta = [f"Source: {row.get('source') or 'unknown'}"]
        if row.get("cv_label"):
            meta.append(f"Attach CV: {row['cv_label']}")
        info = QLabel("  \u00b7  ".join(meta))
        info.setWordWrap(True)
        info.setStyleSheet(f"font-size: 12px; color: {c.text_muted}; border: none; background: transparent;")
        lay.addWidget(info)
        if row.get("flags"):
            flags = QLabel("\u26a0 " + "; ".join(_esc(f) for f in row["flags"]))
            flags.setWordWrap(True)
            flags.setStyleSheet(f"font-size: 12px; color: {c.warning}; border: none; background: transparent;")
            lay.addWidget(flags)
        buttons = QHBoxLayout()
        job = row.get("job")
        if job:
            for text, fn, kind in (("Approve and open", self._approve, "primary"), ("Open posting", self._open, "secondary"),
                                   ("Cover letter", self._kit, "secondary")):
                b = _btn(text, kind)
                b.clicked.connect(lambda _=False, f=fn, j=job: f(j))
                buttons.addWidget(b)
        else:
            gone = QLabel("This job is no longer in your list (already decided or removed).")
            gone.setStyleSheet(f"font-size: 12px; color: {c.text_muted}; border: none; background: transparent;")
            buttons.addWidget(gone)
        buttons.addStretch()
        lay.addLayout(buttons)
        return card


def _esc(text: str) -> str:
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
