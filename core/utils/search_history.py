#!/usr/bin/env python3
"""Which jobs came from which search, so results can be filtered by search."""

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from core.utils.saved_searches import SeenStore

HISTORY_FILE = Path("data/search_history.json")
MAX_SEARCHES = 40
MAX_URLS = 800


@dataclass
class SearchRecord:
    label: str
    ts: float
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    kind: str = "manual"            # manual | alert
    keys: List[str] = field(default_factory=list)   # job keys (url) found by this search

    def when(self) -> str:
        return time.strftime("%d %b %H:%M", time.localtime(self.ts))


class SearchHistory:
    def __init__(self, path: Path = HISTORY_FILE):
        self.path = Path(path)
        self.records: List[SearchRecord] = []
        try:
            for entry in json.loads(self.path.read_text()):
                self.records.append(SearchRecord(**entry))
        except (OSError, ValueError, TypeError):
            self.records = []
        self._index: Dict[str, set] = {r.id: set(r.keys) for r in self.records}

    def begin(self, label: str, kind: str = "manual") -> str:
        record = SearchRecord(label=label, ts=time.time(), kind=kind)
        self.records.insert(0, record)
        self._index[record.id] = set()
        del self.records[MAX_SEARCHES:]
        self._save()
        return record.id

    def add(self, search_id: str, job: Dict):
        keys = self._index.get(search_id)
        if keys is None or len(keys) >= MAX_URLS:
            return
        key = SeenStore.key(job)
        if key not in keys:
            keys.add(key)
            next(r for r in self.records if r.id == search_id).keys.append(key)

    def finish(self, search_id: str):
        self._save()

    def keys_for(self, search_id: str) -> set:
        """The live set (adding a job to the search updates it), so views stay current while a search runs."""
        return self._index.setdefault(search_id, set())

    def latest(self, kind: Optional[str] = None) -> Optional[SearchRecord]:
        return next((r for r in self.records if kind is None or r.kind == kind), None)

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(r) for r in self.records], ensure_ascii=False))
        tmp.replace(self.path)
