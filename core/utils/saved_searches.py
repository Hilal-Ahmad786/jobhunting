#!/usr/bin/env python3
"""Saved searches + 'seen jobs' memory so only genuinely new jobs trigger alerts."""

import json
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

SEARCHES_FILE = Path("data/saved_searches.json")
SEEN_FILE = Path("data/seen_jobs.json")
MAX_SEEN_PER_SEARCH = 4000
INTERVALS = [(15, "Every 15 minutes"), (30, "Every 30 minutes"), (60, "Every hour"), (180, "Every 3 hours"),
             (360, "Every 6 hours"), (720, "Every 12 hours"), (1440, "Once a day")]


@dataclass
class SavedSearch:
    name: str
    query: Dict
    interval_minutes: int = 60
    enabled: bool = True
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    last_run: float = 0.0
    last_new: int = 0
    last_total: int = 0
    last_error: str = ""

    def summary(self) -> str:
        q = self.query
        parts = [q.get("keywords") or "any job"]
        if q.get("location"):
            parts.append(f"in {q['location']}")
        return " ".join(parts)

    def due(self, now: float = None) -> bool:
        now = now or time.time()
        return self.enabled and now - self.last_run >= self.interval_minutes * 60

    def next_run(self) -> float:
        return self.last_run + self.interval_minutes * 60


def scheduled_sources(query: Dict) -> List[str]:
    """Unattended runs use API sources only: no Chrome windows popping up, no account automation on a timer."""
    return [s for s in (query.get("sources") or []) if not s.endswith("_session")]


def _read(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def _write(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)


class SavedSearchStore:
    def __init__(self, path: Path = SEARCHES_FILE):
        self.path = Path(path)
        self._lock = threading.Lock()
        self.items: List[SavedSearch] = []
        self.load()

    def load(self):
        raw = _read(self.path, [])
        self.items = []
        for entry in raw:
            try:
                self.items.append(SavedSearch(**entry))
            except TypeError:
                continue

    def save(self):
        with self._lock:
            _write(self.path, [asdict(s) for s in self.items])

    def add(self, name: str, query: Dict, interval_minutes: int = 60) -> SavedSearch:
        search = SavedSearch(name=name, query=dict(query), interval_minutes=interval_minutes)
        self.items.append(search)
        self.save()
        return search

    def remove(self, search_id: str):
        self.items = [s for s in self.items if s.id != search_id]
        self.save()

    def get(self, search_id: str):
        return next((s for s in self.items if s.id == search_id), None)

    def due(self) -> List[SavedSearch]:
        return sorted((s for s in self.items if s.due()), key=lambda s: s.last_run)


class SeenStore:
    """Remembers which job URLs each saved search has already reported."""

    def __init__(self, path: Path = SEEN_FILE):
        self.path = Path(path)
        self.data: Dict[str, List[str]] = _read(self.path, {})

    @staticmethod
    def key(job: Dict) -> str:
        url = (job.get("url") or "").split("#")[0].strip()
        if url:
            return url
        company = job.get("company", {})
        company = company.get("name", "") if isinstance(company, dict) else str(company)
        return f"{job.get('title', '')}|{company}".lower()

    def filter_new(self, search_id: str, jobs: List[Dict]) -> Tuple[List[Dict], bool]:
        """Returns (new_jobs, first_run) and records everything as seen."""
        first_run = search_id not in self.data
        seen = list(self.data.get(search_id, []))
        seen_set = set(seen)
        new = []
        for job in jobs:
            k = self.key(job)
            if k not in seen_set:
                seen_set.add(k)
                seen.append(k)
                new.append(job)
        self.data[search_id] = seen[-MAX_SEEN_PER_SEARCH:]
        _write(self.path, self.data)
        return new, first_run

    def forget(self, search_id: str):
        if self.data.pop(search_id, None) is not None:
            _write(self.path, self.data)
