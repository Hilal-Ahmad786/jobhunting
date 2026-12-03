#!/usr/bin/env python3
"""Setup + status for the "Send to Job Hunter" Chrome extension."""

import time
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices, QGuiApplication
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from core.ingest.extension_server import ExtensionServer, new_token
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme

EXTENSION_DIR = Path(__file__).resolve().parent.parent.parent / "browser_extension"


class ExtensionDialog(BaseDialog):
    def __init__(self, server: Optional[ExtensionServer], parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Browser extension", width=720, height=640)
        self._server = server
        self.add_header("Send to Job Hunter (Chrome extension)",
                        "Browse job sites yourself, solve any CAPTCHA yourself, then send what you see to the app.")
        c = Theme.get_colors()
        layout = self.get_content_layout()
        layout.setSpacing(10)

        self._status = QLabel("")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

        def heading(text):
            label = QLabel(text)
            label.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {c.text_primary}; padding-top: 8px;")
            layout.addWidget(label)

        def body(text):
            label = QLabel(text)
            label.setWordWrap(True)
            label.setTextFormat(__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.TextFormat.RichText)
            label.setStyleSheet(f"font-size: 13px; color: {c.text_secondary};")
            layout.addWidget(label)

        heading("1. Install it in Chrome (once)")
        body("Open <b>chrome://extensions</b> → turn on <b>Developer mode</b> (top right) → "
             "<b>Load unpacked</b> → choose the folder below. Pin the extension from the puzzle-piece menu.")
        folder_row = QHBoxLayout()
        folder = QLineEdit(str(EXTENSION_DIR))
        folder.setReadOnly(True)
        folder.setStyleSheet(StyleSheets.get_input_style())
        open_btn = QPushButton("Open folder")
        open_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        open_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(EXTENSION_DIR))))
        copy_folder = QPushButton("Copy path")
        copy_folder.setStyleSheet(StyleSheets.get_button_style("secondary"))
        copy_folder.clicked.connect(lambda: QGuiApplication.clipboard().setText(str(EXTENSION_DIR)))
        folder_row.addWidget(folder, 1)
        folder_row.addWidget(open_btn)
        folder_row.addWidget(copy_folder)
        layout.addLayout(folder_row)

        heading("2. Connect it to this app")
        body("Click the extension → <b>Connection settings</b> → paste this token → Save. "
             "It only works while Job Hunter is open, and only on this computer.")
        token_row = QHBoxLayout()
        self._token = QLineEdit(server.token if server else "")
        self._token.setReadOnly(True)
        self._token.setStyleSheet(StyleSheets.get_input_style())
        copy_token = QPushButton("Copy token")
        copy_token.setStyleSheet(StyleSheets.get_button_style("primary"))
        copy_token.clicked.connect(lambda: QGuiApplication.clipboard().setText(self._token.text()))
        regen = QPushButton("New token")
        regen.setToolTip("Invalidate the old token (the extension will need the new one)")
        regen.setStyleSheet(StyleSheets.get_button_style("secondary"))
        regen.clicked.connect(self._regenerate)
        token_row.addWidget(self._token, 1)
        token_row.addWidget(copy_token)
        token_row.addWidget(regen)
        layout.addLayout(token_row)

        heading("3. Use it")
        body("Search on Kariyer.net, Upwork, Bionluk, LinkedIn… in your normal Chrome. When results are on screen, "
             "click the extension and press <b>Send</b>. The jobs appear in the app (Job Search → Search dropdown), "
             "get a match score and show up in the Review Inbox. Nothing is sent unless you press the button.")
        layout.addStretch()
        self._refresh()

    def _refresh(self):
        c = Theme.get_colors()
        s = self._server
        if s is None:
            self._status.setText("The extension server isn't running.")
            self._status.setStyleSheet(f"color: {c.error}; font-weight: 600;")
            return
        last = "nothing received yet" if not s.last_received else \
            f"last received {int(time.time() - s.last_received)}s ago ({s.total_received} jobs this session)"
        self._status.setText(f"✓ Listening on 127.0.0.1:{s.port} – {last}")
        self._status.setStyleSheet(f"color: {c.success}; font-weight: 600; font-size: 13px;")

    def _regenerate(self):
        if self._server:
            self._server.token = new_token()
            self._token.setText(self._server.token)
