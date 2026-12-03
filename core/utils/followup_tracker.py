#!/usr/bin/env python3
"""
Follow-up Cadence Tracker — adapted from career-ops followup mode.

Tracks when to follow up on applications and calculates optimal
follow-up timing based on application date and company response patterns.
"""

import sqlite3
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any

log = logging.getLogger(__name__)

DB_PATH = Path("data/followup.db")

# Standard follow-up cadence (in business days)
FOLLOWUP_CADENCE = {
    "applied": 7,          # Follow up 7 days after applying
    "interviewed": 3,      # Follow up 3 days after interview
    "offer": 2,            # Respond to offer within 2 days
    "no_response": 14,     # Second follow-up after 14 days of silence
}


@dataclass
class FollowUpEntry:
    application_id: int
    company: str
    role: str
    url: str = ""
    applied_date: Optional[str] = None
    last_action_date: Optional[str] = None
    current_status: str = "applied"
    next_followup_date: Optional[str] = None
    followup_count: int = 0
    notes: str = ""
    id: Optional[int] = None

    @property
    def days_since_last_action(self) -> int:
        if not self.last_action_date:
            return 0
        last = datetime.fromisoformat(self.last_action_date)
        return (datetime.now() - last).days

    @property
    def is_overdue(self) -> bool:
        if not self.next_followup_date:
            return False
        due = datetime.fromisoformat(self.next_followup_date)
        return datetime.now() >= due

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "application_id": self.application_id,
            "company": self.company,
            "role": self.role,
            "url": self.url,
            "applied_date": self.applied_date,
            "last_action_date": self.last_action_date,
            "current_status": self.current_status,
            "next_followup_date": self.next_followup_date,
            "followup_count": self.followup_count,
            "days_since_last_action": self.days_since_last_action,
            "is_overdue": self.is_overdue,
        }


class FollowUpTracker:
    """
    Manages follow-up cadence for job applications.

    Tracks when each application needs a follow-up and generates
    reminder messages.
    """

    def __init__(self, db_path: Path = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS followups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    application_id INTEGER NOT NULL,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    url TEXT DEFAULT '',
                    applied_date TEXT,
                    last_action_date TEXT,
                    current_status TEXT DEFAULT 'applied',
                    next_followup_date TEXT,
                    followup_count INTEGER DEFAULT 0,
                    notes TEXT DEFAULT '',
                    UNIQUE(application_id)
                )
            """)

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def add_application(self, application_id: int, company: str, role: str,
                        applied_date: str = None, url: str = "") -> FollowUpEntry:
        """Register an application for follow-up tracking."""
        applied = applied_date or datetime.now().isoformat()
        next_followup = self._calc_next_followup(applied, "applied")

        entry = FollowUpEntry(
            application_id=application_id,
            company=company,
            role=role,
            url=url,
            applied_date=applied,
            last_action_date=applied,
            current_status="applied",
            next_followup_date=next_followup,
        )

        with self._conn() as conn:
            cursor = conn.execute(
                """INSERT OR IGNORE INTO followups
                   (application_id, company, role, url, applied_date,
                    last_action_date, current_status, next_followup_date)
                   VALUES (?, ?, ?, ?, ?, ?, 'applied', ?)""",
                (application_id, company, role, url, applied, applied, next_followup)
            )
            entry.id = cursor.lastrowid
        return entry

    def retain_applications(self, application_ids):
        """Remove reminders for deleted applications or applications reset to draft."""
        ids = tuple(application_ids)
        with self._conn() as conn:
            if ids:
                placeholders = ','.join('?' for _ in ids)
                conn.execute(f'DELETE FROM followups WHERE application_id NOT IN ({placeholders})', ids)
            else:
                conn.execute('DELETE FROM followups')

    def update_status(self, application_id: int, new_status: str, notes: str = "") -> Optional[FollowUpEntry]:
        """Update status and recalculate next follow-up."""
        now = datetime.now().isoformat()
        next_followup = self._calc_next_followup(now, new_status)

        with self._conn() as conn:
            conn.execute(
                """UPDATE followups SET
                   current_status=?, last_action_date=?, next_followup_date=?,
                   notes=?
                   WHERE application_id=?""",
                (new_status, now, next_followup, notes, application_id)
            )
        return self.get(application_id)

    def record_followup_sent(self, application_id: int, notes: str = ""):
        """Record that a follow-up was sent and update cadence."""
        now = datetime.now().isoformat()
        next_followup = self._calc_next_followup(now, "no_response")

        with self._conn() as conn:
            conn.execute(
                """UPDATE followups SET
                   last_action_date=?, next_followup_date=?,
                   followup_count=followup_count+1, notes=?
                   WHERE application_id=?""",
                (now, next_followup, notes, application_id)
            )

    def get_due_followups(self) -> List[FollowUpEntry]:
        """Get applications due for follow-up, ordered by urgency."""
        now = datetime.now().isoformat()
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT * FROM followups
                   WHERE next_followup_date <= ?
                   AND current_status NOT IN ('rejected', 'accepted', 'withdrawn', 'skip')
                   ORDER BY next_followup_date ASC""",
                (now,)
            ).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def get_all_active(self) -> List[FollowUpEntry]:
        """Get all active (not closed) applications being tracked."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT * FROM followups
                   WHERE current_status NOT IN ('rejected', 'accepted', 'withdrawn', 'skip')
                   ORDER BY next_followup_date ASC"""
            ).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def get(self, application_id: int) -> Optional[FollowUpEntry]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM followups WHERE application_id=?", (application_id,)
            ).fetchone()
        return self._row_to_entry(row) if row else None

    def generate_followup_message(self, entry: FollowUpEntry,
                                  your_name: str = "Your Name") -> str:
        """Generate a follow-up email template."""
        if entry.current_status == "applied":
            return (
                f"Subject: Following Up — {entry.role} Application\n\n"
                f"Hi [Hiring Manager's Name],\n\n"
                f"I wanted to follow up on my application for the {entry.role} role at {entry.company}. "
                f"I submitted it on {entry.applied_date[:10] if entry.applied_date else 'recently'} and remain very interested in the opportunity.\n\n"
                f"Happy to provide any additional information you might need. "
                f"Looking forward to hearing from you.\n\n"
                f"Best,\n{your_name}"
            )
        elif entry.current_status in ("interviewed", "interview"):
            return (
                f"Subject: Thank You — {entry.role} Interview\n\n"
                f"Hi [Interviewer Name],\n\n"
                f"Thank you for taking the time to speak with me about the {entry.role} role. "
                f"I enjoyed learning more about the team and the challenges you're working on.\n\n"
                f"I'm very excited about the opportunity and look forward to next steps.\n\n"
                f"Best,\n{your_name}"
            )
        else:
            return (
                f"Subject: Checking In — {entry.role}\n\n"
                f"Hi [Name],\n\n"
                f"I wanted to check in on the {entry.role} position at {entry.company}. "
                f"I remain very interested and wanted to see if there's any update on the timeline.\n\n"
                f"Best,\n{your_name}"
            )

    def get_summary(self) -> Dict[str, Any]:
        """Get follow-up tracking summary."""
        all_active = self.get_all_active()
        due = [e for e in all_active if e.is_overdue]
        return {
            "total_tracked": len(all_active),
            "overdue": len(due),
            "due_this_week": len([e for e in all_active if e.next_followup_date and
                                  datetime.fromisoformat(e.next_followup_date) <= datetime.now() + timedelta(days=7)]),
            "overdue_entries": [e.to_dict() for e in due],
        }

    @staticmethod
    def _calc_next_followup(from_date: str, status: str) -> str:
        """Calculate next follow-up date based on status and cadence."""
        dt = datetime.fromisoformat(from_date[:19])
        days = FOLLOWUP_CADENCE.get(status, FOLLOWUP_CADENCE["applied"])

        # Skip weekends (rough business day approximation)
        target = dt + timedelta(days=days)
        if target.weekday() == 5:  # Saturday
            target += timedelta(days=2)
        elif target.weekday() == 6:  # Sunday
            target += timedelta(days=1)

        return target.isoformat()

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> FollowUpEntry:
        return FollowUpEntry(
            id=row["id"],
            application_id=row["application_id"],
            company=row["company"],
            role=row["role"],
            url=row["url"] or "",
            applied_date=row["applied_date"],
            last_action_date=row["last_action_date"],
            current_status=row["current_status"] or "applied",
            next_followup_date=row["next_followup_date"],
            followup_count=row["followup_count"] or 0,
            notes=row["notes"] or "",
        )
