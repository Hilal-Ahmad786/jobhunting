#!/usr/bin/env python3
"""Auto-search plan: what the Chrome extension searches by itself, where, and when."""

from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QPlainTextEdit, QPushButton, QSpinBox, QWidget
)

from core.ingest.autosearch_plan import AUTO_SITES, AutoSearchPlan
from core.utils.role_catalog import ROLE_GROUPS
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


class AutoSearchDialog(BaseDialog):
    saved = pyqtSignal(object)

    def __init__(self, plan: AutoSearchPlan, parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Auto-search plan", width=720, height=760)
        self._plan = plan
        self.add_header("Auto-search plan",
                        "Your Chrome extension opens these searches by itself, reads the results and sends the jobs here.")
        c = Theme.get_colors()
        layout = self.get_content_layout()
        layout.setSpacing(8)

        def heading(text):
            label = QLabel(text)
            label.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {c.text_primary}; padding-top: 8px;")
            layout.addWidget(label)

        def note(text, color=None):
            label = QLabel(text)
            label.setWordWrap(True)
            label.setStyleSheet(f"font-size: 12px; color: {color or c.text_muted};")
            layout.addWidget(label)

        self._enabled = QCheckBox("Turn auto-search on")
        self._enabled.setChecked(plan.enabled)
        self._enabled.setStyleSheet(StyleSheets.get_checkbox_style() + "QCheckBox { font-size: 14px; font-weight: 600; }")
        layout.addWidget(self._enabled)
        note("It only runs while Chrome is open and you're logged in to the site. It stops and tells you on Telegram "
             "if a site asks for a CAPTCHA or login – it never tries to get past one.")

        heading("When")
        note("Times each day, 24-hour format, comma-separated. Two a day is plenty.")
        self._times = QLineEdit(", ".join(plan.times))
        self._times.setStyleSheet(StyleSheets.get_input_style())
        layout.addWidget(self._times)

        heading("What to search")
        note("One keyword per line. Each site gets the right language automatically "
             "(Turkish titles on Kariyer.net, English elsewhere).")
        self._keywords = QPlainTextEdit("\n".join(plan.keywords))
        self._keywords.setStyleSheet(StyleSheets.get_input_style())
        self._keywords.setMinimumHeight(130)
        layout.addWidget(self._keywords)
        row = QHBoxLayout()
        add_roles = QPushButton("Add roles ▾")
        add_roles.setStyleSheet(StyleSheets.get_button_style("secondary"))
        menu = QMenu(add_roles)
        for group, roles in ROLE_GROUPS.items():
            sub = menu.addMenu(group)
            for role in roles:
                sub.addAction(role).triggered.connect(lambda _=False, r=role: self._add_keyword(r))
        add_roles.setMenu(menu)
        row.addWidget(add_roles)
        row.addStretch()
        row.addWidget(QLabel("Max keywords per run"))
        self._max_kw = QSpinBox()
        self._max_kw.setRange(1, 20)
        self._max_kw.setValue(plan.max_keywords_per_run)
        self._max_kw.valueChanged.connect(self._update_preview)
        row.addWidget(self._max_kw)
        layout.addLayout(row)

        heading("Where")
        note("Place used on sites that take one, comma-separated if you like (the first is used).")
        self._places = QLineEdit(", ".join(plan.places))
        self._places.setStyleSheet(StyleSheets.get_input_style())
        layout.addWidget(self._places)

        heading("Sites")
        self._site_boxes = {}
        for key, meta in AUTO_SITES.items():
            cfg = plan.sites.get(key, {})
            line = QHBoxLayout()
            box = QCheckBox(meta["name"])
            box.setChecked(bool(cfg.get("enabled")))
            box.setStyleSheet(StyleSheets.get_checkbox_style())
            box.toggled.connect(self._update_preview)
            cap = QSpinBox()
            cap.setRange(1, 40)
            cap.setValue(int(cfg.get("max_loads_per_day", meta["default_cap"])))
            cap.setSuffix(" loads/day")
            cap.valueChanged.connect(self._update_preview)
            line.addWidget(box, 1)
            line.addWidget(cap)
            layout.addLayout(line)
            note(meta["risk"], c.warning if not meta["default_on"] else c.text_muted)
            self._site_boxes[key] = (box, cap)

        self._preview = QLabel("")
        self._preview.setWordWrap(True)
        self._preview.setStyleSheet(f"color: {c.text_secondary}; font-size: 12px; padding-top: 6px;")
        layout.addWidget(self._preview)

        buttons = QHBoxLayout()
        buttons.addStretch()
        save = QPushButton("Save plan")
        save.setStyleSheet(StyleSheets.get_button_style("primary"))
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        layout.addLayout(buttons)
        note("After saving, open the extension's Options page and press “Run now” to test it once.")
        layout.addStretch()
        self._update_preview()

    def _add_keyword(self, role: str):
        existing = [l.strip() for l in self._keywords.toPlainText().splitlines() if l.strip()]
        if role not in existing:
            self._keywords.setPlainText("\n".join(existing + [role]))
        self._update_preview()

    def _lines(self):
        return [l.strip() for l in self._keywords.toPlainText().splitlines() if l.strip()]

    def _update_preview(self):
        per_run = min(len(self._lines()), self._max_kw.value())
        parts = [f"{meta['name']} {per_run}" for key, meta in AUTO_SITES.items() if self._site_boxes[key][0].isChecked()]
        runs = len([t for t in self._times.text().split(",") if t.strip()]) or 1
        self._preview.setText("Per run: " + (", ".join(parts) if parts else "no sites selected") +
                              f" page loads. {runs} run(s) a day.")

    def _save(self):
        p = self._plan
        p.enabled = self._enabled.isChecked()
        p.times = [t.strip() for t in self._times.text().split(",") if t.strip()]
        p.keywords = self._lines()
        p.places = [t.strip() for t in self._places.text().split(",") if t.strip()]
        p.max_keywords_per_run = self._max_kw.value()
        for key, (box, cap) in self._site_boxes.items():
            p.sites[key] = {"enabled": box.isChecked(), "max_loads_per_day": cap.value()}
        p.save()
        self.saved.emit(p)
        self.accept()
