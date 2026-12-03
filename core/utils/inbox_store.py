#!/usr/bin/env python3
"""Remembers what the user decided about each job in the review inbox."""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional

from core.utils.saved_searches import SeenStore

DECISIONS_FILE = Path("data/inbox_decisions.json")
STATUSES = ("approved", "skipped", "saved")
SKIP_REASONS = {
    "not_my_field": "Not my field",
    "too_senior": "Too senior / wrong level",
    "wrong_location": "Wrong location",
    "bad_company": "Don't like the company",
    "other": "Just skip",
}


class InboxStore:
    def __init__(self, path: Path = DECISIONS_FILE):
        self.path = Path(path)
        try:
            self.data: Dict[str, Dict] = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {}
        self._undo: List[str] = []

    @staticmethod
    def key(job: Dict) -> str:
        return SeenStore.key(job)

    def status(self, job: Dict) -> Optional[str]:
        return self.data.get(self.key(job), {}).get("status")

    def decide(self, job: Dict, status: str, reason: str = ""):
        assert status in STATUSES
        company = job.get("company", {})
        key = self.key(job)
        self.data[key] = {"status": status, "reason": reason, "ts": int(time.time()),
                          "title": job.get("title", ""),
                          "company": company.get("name", "") if isinstance(company, dict) else str(company)}
        self._undo.append(key)
        self._save()

    def undo(self) -> Optional[str]:
        """Revert the most recent decision; returns the job key."""
        while self._undo:
            key = self._undo.pop()
            if self.data.pop(key, None) is not None:
                self._save()
                return key
        return None

    def counts(self) -> Dict[str, int]:
        out = {s: 0 for s in STATUSES}
        for entry in self.data.values():
            out[entry.get("status", "")] = out.get(entry.get("status", ""), 0) + 1
        return out

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False))
        tmp.replace(self.path)
