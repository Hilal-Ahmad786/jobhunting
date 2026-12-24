#!/usr/bin/env python3
"""Manage the companies and title keywords that are hidden everywhere."""
from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout, QWidget

from core.utils.blocklist import Blocklist
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


class BlocklistDialog(BaseDialog):
    changed = pyqtSignal()

    def __init__(self, blocklist: Blocklist, parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Blocklist", width=760, height=640)
        self._bl = blocklist
        self.add_header("Blocklist", "Jobs from these companies, or with these words in the title, are hidden "
                                     "from results, the Review Inbox, the digest and Telegram alerts.")
        layout = self.get_content_layout()
        row = QHBoxLayout()
        row.setSpacing(16)
        self._company_list = self._column(row, "Companies", "Company name", "company")
        self._keyword_list = self._column(row, "Title keywords", "e.g. intern", "keyword")
        layout.addLayout(row, 1)
        note = QLabel("Keywords match whole words only: \u201cintern\u201d hides \u201cIntern \u2013 Marketing\u201d "
                      "but not \u201cInternal Tools Developer\u201d. Placeholder employers such as \u201cUnknown\u201d "
                      "can't be blocked.")
        note.setWordWrap(True)
        note.setStyleSheet(f"font-size: 12px; color: {Theme.get_colors().text_muted};")
        layout.addWidget(note)
        self.add_custom_button("Done", callback=self.accept)
        self._fill()

    def _column(self, parent_layout, title, placeholder, kind) -> QListWidget:
        c = Theme.get_colors()
        box = QVBoxLayout()
        box.setSpacing(8)
        head = QLabel(title)
        head.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {c.text_primary};")
        box.addWidget(head)
        add_row = QHBoxLayout()
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        edit.setStyleSheet(StyleSheets.get_input_style())
        add = QPushButton("Add")
        add.setStyleSheet(StyleSheets.get_button_style("primary") + "QPushButton { min-width: 0; padding: 0 18px; min-height: 40px; max-height: 40px; }")
        add_row.addWidget(edit, 1)
        add_row.addWidget(add)
        box.addLayout(add_row)
        lst = QListWidget()
        lst.setStyleSheet(StyleSheets.get_input_style())
        lst.setMinimumHeight(200)
        box.addWidget(lst, 1)
        remove = QPushButton("Remove selected")
        remove.setStyleSheet(StyleSheets.get_button_style("secondary") + "QPushButton { min-height: 40px; max-height: 40px; }")
        box.addWidget(remove)
        feedback = QLabel("")
        feedback.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        box.addWidget(feedback)

        def do_add():
            text = edit.text().strip()
            if not text:
                feedback.setText("Type something first")
                return
            ok = self._bl.add_company(text) if kind == "company" else self._bl.add_keyword(text)
            feedback.setText("Added" if ok else "Already in the list (or not allowed)")
            edit.clear()
            self._fill()
            self.changed.emit()

        def do_remove():
            item = lst.currentItem()
            if item:
                self._bl.remove(kind, item.text())
                self._fill()
                self.changed.emit()

        add.clicked.connect(do_add)
        edit.returnPressed.connect(do_add)
        remove.clicked.connect(do_remove)
        parent_layout.addLayout(box, 1)
        return lst

    def _fill(self):
        for lst, items in ((self._company_list, self._bl.companies), (self._keyword_list, self._bl.keywords)):
            lst.clear()
            lst.addItems(sorted(items, key=str.lower))
