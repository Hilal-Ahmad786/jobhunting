#!/usr/bin/env python3
"""Tune what counts as a good match: fields, places, words to avoid, minimum score."""

from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from core.utils.job_matcher import AVOID_DEFAULT, MatchProfile
from core.utils.role_catalog import ROLE_GROUPS
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


def _csv(text: str):
    return [p.strip() for p in text.replace("\n", ",").split(",") if p.strip()]


class MatchSettingsDialog(BaseDialog):
    saved = pyqtSignal(object)   # MatchProfile

    def __init__(self, profile: MatchProfile, parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Match settings", width=700, height=680)
        self._profile = profile
        self.add_header("Match settings", "Decides how jobs are scored in the Review Inbox and Telegram alerts.")
        c = Theme.get_colors()
        layout = self.get_content_layout()
        layout.setSpacing(10)

        def heading(text):
            label = QLabel(text)
            label.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {c.text_primary}; padding-top: 6px;")
            layout.addWidget(label)

        def note(text):
            label = QLabel(text)
            label.setWordWrap(True)
            label.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
            layout.addWidget(label)

        heading("Fields I'm looking in")
        note("Only roles from ticked fields count toward the match.")
        self._field_boxes = {}
        for group in ROLE_GROUPS:
            cb = QCheckBox(f"{group}  ({len(ROLE_GROUPS[group])} roles)")
            cb.setChecked(group in profile.fields)
            cb.setStyleSheet(StyleSheets.get_checkbox_style())
            layout.addWidget(cb)
            self._field_boxes[group] = cb

        heading("Places I'd work")
        note("Comma-separated. Add “Remote” to accept remote jobs, e.g.  Turkey, Istanbul, Germany, Remote")
        self._locations = QLineEdit(", ".join(profile.locations))
        self._locations.setStyleSheet(StyleSheets.get_input_style())
        layout.addWidget(self._locations)

        heading("Skills to look for (extra)")
        note("Added to the built-in list (React, SEO, AutoCAD, ...). Comma-separated.")
        self._skills = QLineEdit(", ".join(profile.extra_skills))
        self._skills.setStyleSheet(StyleSheets.get_input_style())
        layout.addWidget(self._skills)

        heading("Words that lower the score")
        note("Seniority or anything you don't want. Comma-separated.")
        self._avoid = QLineEdit(", ".join(profile.avoid))
        self._avoid.setStyleSheet(StyleSheets.get_input_style())
        layout.addWidget(self._avoid)

        row = QHBoxLayout()
        row.addWidget(QLabel("Ignore jobs older than"))
        self._age = QComboBox()
        for days in (14, 30, 45, 90, 365):
            self._age.addItem(f"{days} days", days)
        self._age.setCurrentIndex(max(0, self._age.findData(profile.max_age_days)))
        self._age.setStyleSheet(StyleSheets.get_combobox_style())
        row.addWidget(self._age)
        row.addStretch()
        layout.addLayout(row)

        buttons = QHBoxLayout()
        reset = QPushButton("Reset avoid-words")
        reset.setStyleSheet(StyleSheets.get_button_style("secondary"))
        reset.clicked.connect(lambda: self._avoid.setText(", ".join(AVOID_DEFAULT)))
        save = QPushButton("Save")
        save.setStyleSheet(StyleSheets.get_button_style("primary"))
        save.clicked.connect(self._save)
        buttons.addWidget(reset)
        buttons.addStretch()
        buttons.addWidget(save)
        layout.addLayout(buttons)
        layout.addStretch()

    def _save(self):
        p = self._profile
        chosen = [g for g, cb in self._field_boxes.items() if cb.isChecked()]
        p.fields = chosen or list(ROLE_GROUPS)
        p.locations = _csv(self._locations.text())
        p.extra_skills = _csv(self._skills.text())
        p.avoid = _csv(self._avoid.text())
        p.max_age_days = self._age.currentData()
        p.save()
        self.saved.emit(p)
        self.accept()
