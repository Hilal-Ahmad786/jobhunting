#!/usr/bin/env python3
"""
Pipeline Manager — URL queue/inbox for batch job processing.

Inspired by career-ops pipeline.md concept but implemented as a proper
Python class with SQLite persistence (fits the existing DB architecture).

Users add job URLs to the queue; the pipeline processes them in order,
evaluating each job and storing results. Supports deduplication and
batch parallel processing.
"""

import json
import logging
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Callable, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

log = logging.getLogger(__name__)

DB_PATH = Path("data/pipeline.db")


class PipelineStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"       # URL already seen / deduped
    EXPIRED = "expired"       # Liveness check failed


@dataclass
class PipelineEntry:
    url: str
    company: str = ""
    title: str = ""
    source: str = ""
    status: PipelineStatus = PipelineStatus.PENDING
    added_at: str = field(default_factory=lambda: datetime.now().isoformat())
    processed_at: Optional[str] = None
    evaluation_score: Optional[float] = None
    evaluation_report: Optional[str] = None  # JSON blob
    notes: str = ""
    id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "url": self.url,
            "company": self.company,
            "title": self.title,
            "source": self.source,
            "status": self.status.value,
            "added_at": self.added_at,
            "processed_at": self.processed_at,
            "evaluation_score": self.evaluation_score,
            "notes": self.notes,
        }


class PipelineManager:
    """
    Manages the job URL processing pipeline:
    - Add URLs (with deduplication)
    - Process pending URLs (evaluate + store)
    - Track scan history
    - Batch processing with optional parallelism
    """

    def __init__(self, db_path: Path = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS pipeline (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    company TEXT DEFAULT '',
                    title TEXT DEFAULT '',
                    source TEXT DEFAULT '',
                    status TEXT DEFAULT 'pending',
                    added_at TEXT NOT NULL,
                    processed_at TEXT,
                    evaluation_score REAL,
                    evaluation_report TEXT,
                    notes TEXT DEFAULT ''
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scan_history (
                    url TEXT PRIMARY KEY,
                    first_seen TEXT NOT NULL,
                    source TEXT DEFAULT '',
                    title TEXT DEFAULT '',
                    company TEXT DEFAULT '',
                    scan_status TEXT DEFAULT 'added'
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pipeline_status ON pipeline(status)")

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    # ------------------------------------------------------------------
    # Adding URLs
    # ------------------------------------------------------------------

    def add_url(self, url: str, company: str = "", title: str = "",
                source: str = "") -> bool:
        """
        Add a job URL to the pipeline. Returns True if added, False if duplicate.
        """
        url = url.strip()
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname:
            return False

        try:
            with self._conn() as conn:
                conn.execute(
                    """INSERT OR IGNORE INTO pipeline
                       (url, company, title, source, status, added_at)
                       VALUES (?, ?, ?, ?, 'pending', ?)""",
                    (url, company, title, source, datetime.now().isoformat())
                )
                changes = conn.total_changes
            if changes > 0:
                self._record_scan_history(url, source, title, company, "added")
                log.info(f"Pipeline: added {url}")
                return True
            else:
                log.debug(f"Pipeline: duplicate, skipped {url}")
                return False
        except Exception as e:
            log.error(f"Failed to add URL to pipeline: {e}")
            return False

    def add_urls(self, urls: List[str], source: str = "") -> Dict[str, bool]:
        """Add multiple URLs. Returns {url: was_added}."""
        return {url: self.add_url(url, source=source) for url in urls}

    def add_from_scrape_results(self, jobs) -> int:
        """Add Job objects from scraper results. Returns count added."""
        added = 0
        for job in jobs:
            if self.add_url(job.url, company=job.company.name if job.company else "",
                           title=job.title, source=job.source):
                added += 1
        return added

    # ------------------------------------------------------------------
    # Processing
    # ------------------------------------------------------------------

    def get_pending(self, limit: int = 50) -> List[PipelineEntry]:
        """Get pending entries, oldest first."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM pipeline WHERE status='pending' ORDER BY added_at ASC LIMIT ?",
                (limit,)
            ).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def process_pipeline(self, user_profile, openai_api_key: str = None,
                         check_liveness: bool = True,
                         max_workers: int = 1,
                         progress_callback: Callable[[int, int, str], None] = None) -> List[Dict]:
        """
        Process all pending pipeline entries:
        1. Optionally check URL liveness
        2. Fetch job details
        3. Evaluate with JobEvaluator
        4. Store results
        """
        from core.ai.job_evaluator import JobEvaluator
        from core.scrapers.liveness_checker import PostingLivenessChecker

        pending = self.get_pending()
        if not pending:
            log.info("Pipeline: no pending entries")
            return []

        results = []
        evaluator = JobEvaluator(user_profile, openai_api_key)
        liveness = PostingLivenessChecker() if check_liveness else None

        for i, entry in enumerate(pending):
            if progress_callback:
                progress_callback(i + 1, len(pending), entry.title or entry.url)

            try:
                self._set_status(entry.url, PipelineStatus.PROCESSING)

                # 1. Liveness check
                if liveness:
                    result = liveness.check(entry.url)
                    if result.is_expired:
                        self._set_status(entry.url, PipelineStatus.EXPIRED,
                                        notes=f"Expired: {result.reason}")
                        results.append({"url": entry.url, "status": "expired", "reason": result.reason})
                        continue

                # 2. Fetch job details from URL
                job = self._fetch_job_from_url(entry)

                # 3. Evaluate
                eval_result = evaluator.evaluate(job)

                # 4. Store
                report_json = json.dumps(eval_result.to_dict())
                self._complete_entry(
                    entry.url,
                    score=eval_result.global_score,
                    report=report_json,
                )

                results.append({
                    "url": entry.url,
                    "title": eval_result.job_title,
                    "company": eval_result.company,
                    "score": eval_result.global_score,
                    "recommendation": eval_result.recommendation,
                    "status": "completed",
                })

            except Exception as e:
                log.error(f"Pipeline error for {entry.url}: {e}")
                self._set_status(entry.url, PipelineStatus.FAILED, notes=str(e))
                results.append({"url": entry.url, "status": "failed", "error": str(e)})

        return results

    def _fetch_job_from_url(self, entry: PipelineEntry):
        """
        Fetch job details from a URL using requests.
        Creates a Job object with whatever we can extract.
        """
        from core.database.models import Job, Company, Location, JobType
        import requests
        from bs4 import BeautifulSoup

        try:
            resp = requests.get(entry.url, timeout=12, headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
            })
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            # Remove nav/footer noise
            for tag in soup.find_all(["nav", "header", "footer", "script", "style"]):
                tag.decompose()

            title = entry.title or soup.find("h1") and soup.find("h1").get_text(strip=True) or "Unknown Role"
            description = soup.get_text(separator="\n", strip=True)[:5000]

        except Exception as exc:
            raise ValueError(f"Could not fetch job details: {exc}") from exc

        return Job(
            title=title,
            company=Company(name=entry.company or "Unknown"),
            location=Location(),
            description=description,
            url=entry.url,
            source=entry.source or "Pipeline",
            job_type=JobType.IT_PROGRAMMING,
        )

    # ------------------------------------------------------------------
    # Status management
    # ------------------------------------------------------------------

    def _set_status(self, url: str, status: PipelineStatus, notes: str = ""):
        with self._conn() as conn:
            conn.execute(
                "UPDATE pipeline SET status=?, notes=? WHERE url=?",
                (status.value, notes, url)
            )

    def _complete_entry(self, url: str, score: float, report: str):
        with self._conn() as conn:
            conn.execute(
                """UPDATE pipeline
                   SET status='completed', processed_at=?, evaluation_score=?, evaluation_report=?
                   WHERE url=?""",
                (datetime.now().isoformat(), score, report, url)
            )

    def _record_scan_history(self, url: str, source: str, title: str,
                              company: str, scan_status: str):
        with self._conn() as conn:
            conn.execute(
                """INSERT OR IGNORE INTO scan_history
                   (url, first_seen, source, title, company, scan_status)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (url, datetime.now().isoformat(), source, title, company, scan_status)
            )

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get_entries(self):
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM pipeline ORDER BY added_at DESC").fetchall()
            return [self._row_to_entry(row) for row in rows]

    def get_completed(self, min_score: float = 0.0) -> List[PipelineEntry]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT * FROM pipeline
                   WHERE status='completed' AND (evaluation_score IS NULL OR evaluation_score >= ?)
                   ORDER BY evaluation_score DESC""",
                (min_score,)
            ).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def get_stats(self) -> Dict[str, Any]:
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM pipeline").fetchone()[0]
            by_status = conn.execute(
                "SELECT status, COUNT(*) as cnt FROM pipeline GROUP BY status"
            ).fetchall()
            avg_score = conn.execute(
                "SELECT AVG(evaluation_score) FROM pipeline WHERE status='completed'"
            ).fetchone()[0]
            history_count = conn.execute("SELECT COUNT(*) FROM scan_history").fetchone()[0]

        return {
            "total": total,
            "by_status": {row["status"]: row["cnt"] for row in by_status},
            "avg_score": round(avg_score or 0, 2),
            "scan_history_count": history_count,
        }

    def is_duplicate(self, url: str) -> bool:
        """Check if URL is already in pipeline or scan history."""
        with self._conn() as conn:
            in_pipeline = conn.execute(
                "SELECT 1 FROM pipeline WHERE url=? LIMIT 1", (url,)
            ).fetchone()
            in_history = conn.execute(
                "SELECT 1 FROM scan_history WHERE url=? LIMIT 1", (url,)
            ).fetchone()
        return bool(in_pipeline or in_history)

    def clear_failed(self) -> int:
        """Reset failed entries back to pending for retry."""
        with self._conn() as conn:
            conn.execute("UPDATE pipeline SET status='pending', notes='' WHERE status='failed'")
            return conn.total_changes

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> PipelineEntry:
        return PipelineEntry(
            id=row["id"],
            url=row["url"],
            company=row["company"] or "",
            title=row["title"] or "",
            source=row["source"] or "",
            status=PipelineStatus(row["status"]),
            added_at=row["added_at"],
            processed_at=row["processed_at"],
            evaluation_score=row["evaluation_score"],
            evaluation_report=row["evaluation_report"],
            notes=row["notes"] or "",
        )
