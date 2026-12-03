#!/usr/bin/env python3
"""Protects accounts from automated-browser overuse (hybrid mode: app-controlled browser OR the extension).

- minimum gap between automated searches on the same site, and a daily cap
- after a CAPTCHA/verification/login wall the site is paused (default 24h) - we never push through it
Everything here fails safe: if the state file is unreadable we allow the run but still record it.
"""

import json
import time
from pathlib import Path
from typing import Dict, Tuple

RUNS_FILE = Path("data/browser_runs.json")
BLOCK_HOURS = 24

# site -> (minimum minutes between runs, max runs per rolling 24h)
LIMITS: Dict[str, Tuple[int, int]] = {
    "linkedin": (20, 8),
    "upwork": (30, 5),
    "glassdoor": (20, 8),
    "indeed": (15, 10),
}
DEFAULT_LIMIT = (10, 20)
EXTENSION_HINT = "use the browser extension on this site instead (Tools → Browser Extension)"


class RunGuard:
    def __init__(self, path: Path = RUNS_FILE):
        self.path = Path(path)
        try:
            self.data: Dict[str, Dict] = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {}

    def _site(self, site: str) -> Dict:
        return self.data.setdefault(site, {"runs": [], "blocked_until": 0})

    def check(self, site: str, now: float = None) -> Tuple[bool, str]:
        now = now or time.time()
        entry = self._site(site)
        if entry["blocked_until"] > now:
            hours = (entry["blocked_until"] - now) / 3600
            return False, f"paused for {hours:.0f}h more because the site asked for verification; {EXTENSION_HINT}"
        gap_min, per_day = LIMITS.get(site, DEFAULT_LIMIT)
        runs = [t for t in entry["runs"] if now - t < 86400]
        if len(runs) >= per_day:
            return False, f"daily limit reached ({per_day} automated searches); {EXTENSION_HINT}"
        if runs and now - max(runs) < gap_min * 60:
            wait = int(gap_min - (now - max(runs)) / 60) + 1
            return False, f"too soon after the last automated search (wait ~{wait} min); {EXTENSION_HINT}"
        return True, ""

    def record_run(self, site: str, now: float = None):
        now = now or time.time()
        entry = self._site(site)
        entry["runs"] = [t for t in entry["runs"] if now - t < 86400] + [now]
        self._save()

    def record_block(self, site: str, hours: float = BLOCK_HOURS, now: float = None):
        entry = self._site(site)
        entry["blocked_until"] = (now or time.time()) + hours * 3600
        self._save()

    def clear_block(self, site: str):
        self._site(site)["blocked_until"] = 0
        self._save()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data))
        tmp.replace(self.path)
