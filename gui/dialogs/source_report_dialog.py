#!/usr/bin/env python3
"""Why some sources returned nothing, and what to do about each."""
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QWidget

from core.utils.source_status import summarize
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets


class SourceReportDialog(BaseDialog):
    def __init__(self, errors: List[str], parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Source report", width=860, height=480)
        rows = summarize(errors)
        self.add_header("Source report", "What happened in the last search" if rows else "Every source answered normally")
        layout = self.get_content_layout()
        table = QTableWidget(len(rows), 3)
        table.setHorizontalHeaderLabels(["Source", "Problem", "What to do"])
        table.setStyleSheet(StyleSheets.get_table_style())
        table.verticalHeader().setVisible(False)
        table.setWordWrap(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for r, row in enumerate(rows):
            for c, text in enumerate((row["source"], row["problem"], row["advice"])):
                item = QTableWidgetItem(text)
                item.setToolTip(row["detail"])
                table.setItem(r, c, item)
        table.resizeRowsToContents()
        layout.addWidget(table, 1)
        if not rows:
            layout.addWidget(QLabel("Nothing to report."))
        self.add_custom_button("Close", style="secondary", callback=self.accept)
