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
    "bad_company": "Don't like the company (hide it from now on)",
    "other": "Just skip",
}


class InboxStore:
    def __init__(self, path: Path = DECISIONS_FILE):
        self.path = Path(path)
        try:
            self.data: Dict[str, Dict] = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {}
        self._undo: List[List[str]] = []

    @staticmethod
    def key(job: Dict) -> str:
        return SeenStore.key(job)

    def _keys(self, job: Dict) -> List[str]:
        """The job's own key plus the links of duplicates merged into it."""
        keys = [self.key(job)]
        for url in (job.get("extra_data") or {}).get("all_urls") or []:
            if url:
                keys.append(self.key({"url": url}))
        return list(dict.fromkeys(keys))

    def status(self, job: Dict) -> Optional[str]:
        return next((self.data[k].get("status") for k in self._keys(job) if k in self.data), None)

    def decide(self, job: Dict, status: str, reason: str = ""):
        assert status in STATUSES
        company = job.get("company", {})
        keys = self._keys(job)
        for i, key in enumerate(keys):        # a decision covers every copy of the posting
            self.data[key] = {"alias": i > 0, "status": status, "reason": reason, "ts": int(time.time()),
                              "title": job.get("title", ""),
                              "company": company.get("name", "") if isinstance(company, dict) else str(company)}
        self._undo.append(keys)
        self._save()

    def undo(self) -> Optional[str]:
        """Revert the most recent decision; returns the job key."""
        while self._undo:
            keys = self._undo.pop()
            removed = [self.data.pop(k, None) for k in keys]
            if any(r is not None for r in removed):
                self._save()
                return keys[0]
        return None

    def counts(self) -> Dict[str, int]:
        out = {s: 0 for s in STATUSES}
        for entry in self.data.values():
            if entry.get("alias"):
                continue
            out[entry.get("status", "")] = out.get(entry.get("status", ""), 0) + 1
        return out

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False))
        tmp.replace(self.path)
