"""SQLite store for project leads (separate file from the job database: data/projects.db)."""
import json
import sqlite3
import time
from pathlib import Path
from typing import Dict, List, Optional

DB_FILE = Path("data/projects.db")
STATUSES = ("new", "saved", "pitched", "won", "lost", "skipped")


class ProjectStore:
    def __init__(self, path: Path = DB_FILE):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, ext_id TEXT NOT NULL,
                title TEXT, description TEXT, url TEXT, budget_min REAL, budget_max REAL, currency TEXT,
                budget_type TEXT, country TEXT, bids INTEGER, posted_ts REAL, score INTEGER DEFAULT 0,
                services TEXT, reasons TEXT, status TEXT DEFAULT 'new', notes TEXT DEFAULT '', pitch TEXT DEFAULT '',
                first_seen REAL, alerted INTEGER DEFAULT 0, UNIQUE(source, ext_id))""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_leads_score ON leads(status, score DESC)")

    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=20)
        conn.row_factory = sqlite3.Row
        return conn

    def upsert(self, lead: Dict, score: int, services: List[str], reasons: List[str]) -> bool:
        """Insert a new lead (True) or refresh score/bids of a known one (False). Status is never reset."""
        with self._conn() as c:
            row = c.execute("SELECT id FROM leads WHERE source=? AND ext_id=?", (lead["source"], str(lead["ext_id"]))).fetchone()
            if row:
                c.execute("UPDATE leads SET score=?, services=?, reasons=?, bids=? WHERE id=?",
                          (score, json.dumps(services), json.dumps(reasons, ensure_ascii=False), lead.get("bids"), row["id"]))
                return False
            c.execute("""INSERT INTO leads (source, ext_id, title, description, url, budget_min, budget_max, currency,
                         budget_type, country, bids, posted_ts, score, services, reasons, first_seen)
                         VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (lead["source"], str(lead["ext_id"]), lead.get("title"), (lead.get("description") or "")[:6000],
                       lead.get("url"), lead.get("budget_min"), lead.get("budget_max"), lead.get("currency"),
                       lead.get("budget_type"), lead.get("country"), lead.get("bids"), lead.get("posted_ts"), score,
                       json.dumps(services), json.dumps(reasons, ensure_ascii=False), time.time()))
            return True

    def top(self, min_score: int = 0, status: str = "new", limit: int = 20, only_unalerted: bool = False) -> List[Dict]:
        q = "SELECT * FROM leads WHERE score>=? AND status=?" + (" AND alerted=0" if only_unalerted else "")
        with self._conn() as c:
            return [dict(r) for r in c.execute(q + " ORDER BY score DESC, first_seen DESC LIMIT ?", (min_score, status, limit))]

    def mark_alerted(self, ids: List[int]):
        with self._conn() as c:
            c.executemany("UPDATE leads SET alerted=1 WHERE id=?", [(i,) for i in ids])

    def set_status(self, lead_id: int, status: str, notes: Optional[str] = None) -> bool:
        assert status in STATUSES
        with self._conn() as c:
            n = c.execute("UPDATE leads SET status=?, notes=COALESCE(?, notes) WHERE id=?", (status, notes, lead_id)).rowcount
            return n > 0

    def set_pitch(self, lead_id: int, pitch: str):
        with self._conn() as c:
            c.execute("UPDATE leads SET pitch=? WHERE id=?", (pitch, lead_id))

    def get(self, lead_id: int) -> Optional[Dict]:
        with self._conn() as c:
            r = c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
            return dict(r) if r else None

    def counts(self) -> Dict[str, int]:
        with self._conn() as c:
            return {r["status"]: r["n"] for r in c.execute("SELECT status, COUNT(*) n FROM leads GROUP BY status")}
