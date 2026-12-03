#!/usr/bin/env python3
"""Connect Accounts: log in to job platforms in a real Chrome window.

The app never sees or stores your password. You log in (including 2FA) in the
window we open; Chrome keeps the session in data/browser_profile. The app only
records that you finished, and verifies the login cookie where the site's is known.
"""

import threading
from typing import Dict, Optional

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget
)

from core.browser.session import BrowserSession, is_connected, mark_connected
from core.browser.sites import BY_KEY, REGIONS, SITES, SiteDef
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import Theme, StyleSheets


class ConnectThread(QThread):
    """Opens the login page and keeps Chrome open until the user says they're done."""

    opened = pyqtSignal()
    finished_with = pyqtSignal(str, object)   # message, verified (True/False/None)

    def __init__(self, site: SiteDef, parent=None):
        super().__init__(parent)
        self.site = site
        self._done = threading.Event()
        self._cancel = False

    def finish(self):
        self._done.set()

    def cancel(self):
        self._cancel = True
        self._done.set()

    def run(self):
        try:
            session = BrowserSession.acquire(headless=False)
        except Exception as exc:   # noqa: BLE001
            self.finished_with.emit(f"Could not start Chrome: {exc!s:.160}", False)
            return
        try:
            session.open_login(self.site)
            self.opened.emit()
            self._done.wait()
            if self._cancel:
                self.finished_with.emit("Cancelled", None)
                return
            verified = session.has_auth_cookie(self.site)
            if verified is False:
                self.finished_with.emit(
                    f"Couldn't confirm a {self.site.name} login. Log in in the Chrome window, "
                    f"then press “I've logged in” again.", False)
                return
            mark_connected(self.site.key, True)
            self.finished_with.emit("Connected", verified)
        except Exception as exc:   # noqa: BLE001
            self.finished_with.emit(f"Browser error: {exc!s:.160}", False)
        finally:
            BrowserSession.release(close=True)


class ConnectAccountsDialog(BaseDialog):
    connections_changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent=parent, title="Connect Accounts", width=760, height=640)
        self._thread: Optional[ConnectThread] = None
        self._rows: Dict[str, Dict[str, QWidget]] = {}
        self.add_header("Connect your accounts",
                        "Log in once in a real Chrome window. Read-only job search; your password is never stored by the app.")
        self._build()

    # ---------------------------------------------------------------- UI
    def _build(self):
        c = Theme.get_colors()
        layout = self.get_content_layout()
        layout.setSpacing(12)

        self._banner = QLabel("")
        self._banner.setWordWrap(True)
        self._banner.setVisible(False)
        self._banner.setStyleSheet(
            f"background: {c.primary}25; color: {c.text_primary}; border: 1px solid {c.primary}; "
            f"border-radius: 10px; padding: 12px 14px; font-size: 13px;")
        layout.addWidget(self._banner)

        self._done_btn = QPushButton("I've logged in")
        self._done_btn.setStyleSheet(StyleSheets.get_button_style("primary"))
        self._done_btn.setVisible(False)
        self._done_btn.clicked.connect(self._on_done)
        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setStyleSheet(StyleSheets.get_button_style("secondary"))
        self._cancel_btn.setVisible(False)
        self._cancel_btn.clicked.connect(self._on_cancel)
        action_row = QHBoxLayout()
        action_row.addWidget(self._done_btn)
        action_row.addWidget(self._cancel_btn)
        action_row.addStretch()
        layout.addLayout(action_row)

        note = QLabel("Risk: LinkedIn and Upwork prohibit automation and may restrict accounts. "
                      "The app keeps volume low, never applies or messages for you, and stops at "
                      "CAPTCHAs/verification (then pauses that site for 24h). Prefer not to automate a site? "
                      "Use the Chrome extension there instead (Tools → Browser Extension).")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {c.text_muted}; font-size: 12px;")
        layout.addWidget(note)

        for region in REGIONS:
            sites = [s for s in SITES if s.region == region]
            if not sites:
                continue
            heading = QLabel(region.upper())
            heading.setStyleSheet(f"color: {c.text_muted}; font-size: 11px; font-weight: 700; "
                                  f"letter-spacing: 1px; padding-top: 8px;")
            layout.addWidget(heading)
            for site in sites:
                layout.addWidget(self._make_row(site, c))
        layout.addStretch()
        self._refresh_all()

    def _make_row(self, site: SiteDef, c) -> QWidget:
        row = QFrame()
        row.setObjectName("acct_row")
        row.setStyleSheet(f"QFrame#acct_row {{ background: {c.bg_secondary}; border: 1px solid {c.border_light}; "
                          f"border-radius: 10px; }}")
        h = QHBoxLayout(row)
        h.setContentsMargins(14, 10, 14, 10)
        h.setSpacing(12)
        name = QLabel(site.name)
        name.setMinimumWidth(140)
        name.setStyleSheet("font-size: 14px; font-weight: 600; background: transparent; border: none;")
        status = QLabel("")
        status.setMinimumWidth(120)
        status.setStyleSheet("background: transparent; border: none; font-size: 12px; font-weight: 600;")
        hint = QLabel(site.note or ("Public search works without login" if not site.login_required else ""))
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {c.text_muted}; font-size: 11px; background: transparent; border: none;")
        button = QPushButton("Connect")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFixedWidth(110)
        button.clicked.connect(lambda _=False, s=site: self._on_button(s))
        h.addWidget(name)
        h.addWidget(status)
        h.addWidget(hint, 1)
        h.addWidget(button)
        self._rows[site.key] = {"status": status, "button": button}
        return row

    # ------------------------------------------------------------- state
    def _refresh_all(self):
        c = Theme.get_colors()
        busy = self._thread is not None and self._thread.isRunning()
        for key, widgets in self._rows.items():
            site = BY_KEY[key]
            connected = is_connected(key)
            status, button = widgets["status"], widgets["button"]
            if site.login_required:
                status.setText("✓ Connected" if connected else "Not connected")
                status.setStyleSheet(f"background: transparent; border: none; font-size: 12px; font-weight: 600; "
                                     f"color: {c.success if connected else c.text_muted};")
                button.setText("Disconnect" if connected else "Connect")
            else:
                status.setText("Public")
                status.setStyleSheet(f"background: transparent; border: none; font-size: 12px; font-weight: 600; "
                                     f"color: {c.info};")
                button.setText("Log in")
            button.setStyleSheet(StyleSheets.get_button_style("secondary" if connected else "primary"))
            button.setEnabled(not busy)

    def _on_button(self, site: SiteDef):
        if site.login_required and is_connected(site.key):
            self._disconnect(site)
        else:
            self._connect(site)

    def _connect(self, site: SiteDef):
        self._thread = ConnectThread(site, self)
        self._thread.opened.connect(lambda: self._show_banner(
            f"A Chrome window opened for {site.name}. Log in there (2FA included), then come back "
            f"and press “I've logged in”."))
        self._thread.finished_with.connect(self._on_finished)
        self._thread.finished.connect(self._refresh_all)
        self._show_banner(f"Opening Chrome for {site.name}…")
        self._done_btn.setVisible(True)
        self._cancel_btn.setVisible(True)
        self._thread.start()
        self._refresh_all()

    def _disconnect(self, site: SiteDef):
        def work():
            try:
                session = BrowserSession.acquire(headless=True)
                try:
                    session.clear_site(site)
                finally:
                    BrowserSession.release(close=True)
            except Exception:   # noqa: BLE001 - still mark disconnected
                pass
        threading.Thread(target=work, daemon=True).start()
        mark_connected(site.key, False)
        self.connections_changed.emit()
        self._refresh_all()

    def _on_done(self):
        if self._thread:
            self._done_btn.setEnabled(False)
            self._thread.finish()

    def _on_cancel(self):
        if self._thread:
            self._thread.cancel()

    def _on_finished(self, message: str, verified):
        self._done_btn.setVisible(False)
        self._done_btn.setEnabled(True)
        self._cancel_btn.setVisible(False)
        ok = message == "Connected"
        self._show_banner(message if not ok else f"{message}. You can now enable it under Job Sources.")
        if ok:
            self.connections_changed.emit()
        self._refresh_all()

    def _show_banner(self, text: str):
        self._banner.setText(text)
        self._banner.setVisible(True)

    def reject(self):
        if self._thread and self._thread.isRunning():
            self._thread.cancel()
            self._thread.wait(5000)
        super().reject()
