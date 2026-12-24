#!/usr/bin/env python3
"""Market view: what the jobs you've collected say about roles, cities, skills and pay."""
from typing import Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QHBoxLayout, QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
                             QWidget)

from core.utils.market import snapshot
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


def _table(headers: List[str], rows: List[List[str]]) -> QTableWidget:
    table = QTableWidget(len(rows), len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setStyleSheet(StyleSheets.get_table_style())
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    header = table.horizontalHeader()
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    for col in range(1, len(headers)):
        header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
    for r, row in enumerate(rows):
        for col, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            if col:
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            table.setItem(r, col, item)
    return table


class MarketDialog(BaseDialog):
    def __init__(self, jobs: List[Dict], matcher=None, parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Market view", width=820, height=640)
        data = snapshot(jobs, matcher)
        self.snapshot = data
        self.add_header("Market view", f"Based on the {data['total']} jobs you've collected \u2013 not the whole market.")
        layout = self.get_content_layout()
        c = Theme.get_colors()
        tabs = QTabWidget()
        tabs.addTab(_table(["Role", "Openings"], [[r, n] for r, n in data["roles"]]), "Roles")
        tabs.addTab(_table(["City", "Openings"], [[r, n] for r, n in data["cities"]]), "Cities")
        tabs.addTab(_table(["Skill", "Mentioned in"], [[r, f"{n} jobs"] for r, n in data["skills"]]), "Skills")
        tabs.addTab(_table(["Company", "Openings"], [[r, n] for r, n in data["companies"]]), "Companies")
        tabs.addTab(_table(["Source", "Jobs"], [[r, n] for r, n in data["sources"]]), "Sources")
        tabs.addTab(_table(["Week starting", "Jobs posted"], [[w["week"], w["count"]] for w in data["weekly"]]), "Trend")
        salary_rows = [[f"{g['currency']} per {g['period']}", f"{g['median']:,}", f"{g['low']:,} \u2013 {g['high']:,}", g["n"]]
                       for g in data["salaries"]]
        tabs.addTab(_table(["Currency / period", "Median", "Range", "Jobs"], salary_rows), "Salaries")
        layout.addWidget(tabs, 1)
        note = QLabel(f"Only {data['with_salary']} of {data['total']} jobs list a salary, and currencies are never mixed, "
                      "so treat pay figures as a rough hint. Jobs without a date appear under \u201cundated\u201d in Trend.")
        note.setWordWrap(True)
        note.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        layout.addWidget(note)
        self.add_custom_button("Close", style="secondary", callback=self.accept)
