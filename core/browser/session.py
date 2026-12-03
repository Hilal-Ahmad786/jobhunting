#!/usr/bin/env python3
"""Persistent, user-logged-in Chrome session.

Design rules (deliberate):
- The USER logs in, in a normal visible Chrome window (2FA included). The app never
  sees, asks for or stores passwords; Chrome keeps the session in its own profile dir.
- Plain Chrome: no user-agent spoofing, no stealth/anti-detection flags.
- Read-only: the code only navigates to search pages and reads the page.
- Stops (never works around) login walls, CAPTCHAs and "unusual activity" checks.
- Chrome allows one process per profile, so access is serialized with a lock.
"""

import json
import logging
import random
import threading
import time
from pathlib import Path
from typing import Optional

from core.browser.sites import BY_KEY, SiteDef

logger = logging.getLogger(__name__)

PROFILE_DIR = Path("data/browser_profile").resolve()
STATE_FILE = Path("data/browser_connections.json")

_BLOCK_MARKERS = ("captcha", "are you a robot", "unusual activity", "unusual traffic",
                  "verify you are human", "security check", "access denied", "checkpoint/challenge",
                  "robot olmadığınızı", "güvenlik doğrulaması")
_LOGIN_URL_MARKERS = ("/login", "/signin", "/authwall", "/uas/login", "/uyegirisi", "/giris")


class SessionBlocked(Exception):
    """Site asked for login/CAPTCHA/verification; the user must act in the browser."""


# ---------------------------------------------------------------- connection state
def _load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def _save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def is_connected(site_key: str) -> bool:
    """Cheap check (no browser): did the user complete the connect flow for this site?"""
    site = BY_KEY.get(site_key)
    if site and not site.login_required:
        return True   # public search; login only improves results
    return bool(_load_state().get(site_key))


def mark_connected(site_key: str, connected: bool = True):
    state = _load_state()
    if connected:
        state[site_key] = int(time.time())
    else:
        state.pop(site_key, None)
    _save_state(state)


# ------------------------------------------------------------------- browser session
class BrowserSession:
    """One Chrome driver bound to the persistent profile."""

    _lock = threading.RLock()
    _instance: Optional["BrowserSession"] = None

    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver = None

    # --- singleton helpers -------------------------------------------------------
    @classmethod
    def acquire(cls, headless: bool = False) -> "BrowserSession":
        cls._lock.acquire()
        try:
            if cls._instance is None or cls._instance.driver is None:
                cls._instance = cls(headless)
                cls._instance._start()
            return cls._instance
        except Exception:
            cls._lock.release()
            raise

    @classmethod
    def release(cls, close: bool = True):
        try:
            if close and cls._instance is not None:
                cls._instance.close()
                cls._instance = None
        finally:
            try:
                cls._lock.release()
            except RuntimeError:
                pass

    @classmethod
    def close_all(cls):
        """Close Chrome if a search left it open (call when a search run ends)."""
        with cls._lock:
            if cls._instance is not None:
                cls._instance.close()
                cls._instance = None

    # --- lifecycle --------------------------------------------------------------
    def _start(self):
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        options = Options()
        options.add_argument(f"--user-data-dir={PROFILE_DIR}")
        options.add_argument("--window-size=1280,900")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        if self.headless:
            options.add_argument("--headless=new")
        self.driver = webdriver.Chrome(options=options)
        self.driver.set_page_load_timeout(45)
        logger.info("Browser session started (profile: %s)", PROFILE_DIR)

    def close(self):
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception:   # noqa: BLE001 - best effort
                pass
            self.driver = None

    # --- actions ----------------------------------------------------------------
    def open_login(self, site: SiteDef):
        self.driver.get(site.login_url)

    def has_auth_cookie(self, site: SiteDef) -> Optional[bool]:
        """True/False if we know the site's auth cookie, None if unknown."""
        if not site.auth_cookies:
            return None
        names = {c["name"] for c in self.driver.get_cookies()}
        return any(n in names for n in site.auth_cookies)

    def clear_site(self, site: SiteDef):
        """Delete cookies for the site's domains (disconnect)."""
        for domain in site.domains:
            self.driver.get(f"https://{domain}/")
            self.driver.delete_all_cookies()

    def pause(self, low: float = 2.0, high: float = 5.0):
        time.sleep(random.uniform(low, high))

    def check_blocked(self):
        """Raise SessionBlocked on login walls / CAPTCHAs. We never try to bypass them."""
        from urllib.parse import urlparse
        path = urlparse(self.driver.current_url or "").path.lower()
        if any(m in path for m in _LOGIN_URL_MARKERS):
            raise SessionBlocked("login required - reconnect this account")
        try:
            text = (self.driver.find_element("tag name", "body").text or "")[:3000].lower()
        except Exception:   # noqa: BLE001
            text = ""
        title = (self.driver.title or "").lower()
        if any(m in text or m in title for m in _BLOCK_MARKERS):
            raise SessionBlocked("site is asking for verification/CAPTCHA - open the browser and complete it, "
                                 "then try again later")

    def scroll_page(self, steps: int = 4):
        """Scroll like a reader so lazy-loaded results appear."""
        for _ in range(steps):
            self.driver.execute_script("window.scrollBy(0, Math.round(window.innerHeight * 0.8));")
            self.pause(0.8, 1.8)
