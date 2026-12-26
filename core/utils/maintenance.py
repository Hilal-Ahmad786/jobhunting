#!/usr/bin/env python3
"""Data hygiene + external-application sync for the Job Hunter workspace.

* repair_tracker      - strip scraped card noise ("Sponsorlu İlan ... bookmark_border") from tracker entries
* rescore_database    - persist the explainable match score into jobs.match_score
* find_fake_rows      - list demo / generated rows (never deletes; purge_rows needs an explicit id list)
* log_external_application / merge_external - applications sent outside the app (by a browser agent or by
  hand) are appended to data/external_applications.jsonl and merged into the tracker + review inbox so they are
  tracked, get follow-up reminders and are never suggested again.
"""
import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

EXTERNAL_FILE = Path("data/external_applications.jsonl")
_NOISE = re.compile(r"\b(sponsorlu\s+ilan|bookmark_border|more_vert|electric_bolt\w*|update)\b", re.I)


def _norm(text: str) -> str:
    return re.sub(r"\W+", " ", (text or "").lower()).strip()


def _write_json_atomic(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    tmp.replace(path)


# ---------------------------------------------------------------- tracker repair
def repair_tracker(applications: List[Dict], db_path: str = "data/job_hunter.db") -> int:
    """Replace noisy titles/companies with the clean values stored for the same job. Returns entries fixed."""
    fixed = 0
    conn = None
    try:
        conn = sqlite3.connect(db_path, timeout=10)
        for app in applications:
            title, company = app.get("job_title") or "", app.get("company") or ""
            if not (_NOISE.search(title) or _NOISE.search(company)):
                continue
            row = conn.execute("SELECT title, company_name FROM jobs WHERE id=?", (app.get("job_id"),)).fetchone() \
                if app.get("job_id") is not None else None
            if row and row[0] and not _NOISE.search(row[0]):
                app["job_title"], app["company"] = row[0], row[1]
            else:
                app["job_title"] = re.sub(r"\s{2,}", " ", _NOISE.sub(" ", title)).strip()
                if _NOISE.search(company):
                    app["company"] = re.sub(r"\s{2,}", " ", _NOISE.sub(" ", company)).strip() or "Unknown"
            fixed += 1
    except sqlite3.Error:
        pass
    finally:
        if conn:
            conn.close()
    return fixed


# ---------------------------------------------------------------- scores
def rescore_database(db_path: str = "data/job_hunter.db", matcher=None) -> int:
    """Compute the match score for every job and store it, so ORDER BY match_score is meaningful."""
    from core.database.database_manager import DatabaseManager
    from core.utils.job_matcher import Matcher, MatchProfile
    matcher = matcher or Matcher(MatchProfile.load())
    manager = DatabaseManager(db_path)
    updates: List[Tuple[float, int]] = []
    for job in manager.get_jobs(limit=100000):
        try:
            result = matcher.score(job.to_dict())
        except Exception:      # a malformed row must not stop the batch
            continue
        updates.append((float(result.score), job.id))
    conn = sqlite3.connect(db_path, timeout=20)
    try:
        conn.executemany("UPDATE jobs SET match_score=? WHERE id=?", updates)
        conn.commit()
    finally:
        conn.close()
    return len(updates)


# ---------------------------------------------------------------- fake / stale rows
def find_fake_rows(db_path: str = "data/job_hunter.db") -> List[Tuple[int, str, str, str, str]]:
    """Rows that are demo data: source 'Sample Data' or a placeholder URL containing 'sample' (old generators)."""
    conn = sqlite3.connect(db_path, timeout=10)
    try:
        return conn.execute(
            "SELECT id, source, title, company_name, scraped_date FROM jobs WHERE source='Sample Data' "
            "OR lower(url) LIKE '%sample-%' ORDER BY source, id").fetchall()
    finally:
        conn.close()


def purge_rows(ids: Iterable[int], db_path: str = "data/job_hunter.db", backup: bool = True) -> int:
    ids = list(ids)
    if not ids:
        return 0
    if backup:
        import shutil
        shutil.copy2(db_path, f"{db_path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    conn = sqlite3.connect(db_path, timeout=20)
    try:
        marks = ",".join("?" * len(ids))
        n = conn.execute(f"DELETE FROM jobs WHERE id IN ({marks})", ids).rowcount
        conn.commit()
        return n
    finally:
        conn.close()


# ---------------------------------------------------------------- external applications
def log_external_application(title: str, company: str, url: str = "", source: str = "", letter: bool = False,
                             applied_date: Optional[str] = None, path: Path = EXTERNAL_FILE) -> None:
    """Append one application made outside the app. Append-only, so it can't clobber the running app's files."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"title": title, "company": company, "url": url, "source": source, "letter": letter,
             "applied_date": applied_date or time.strftime("%Y-%m-%d")}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_external(path: Path = EXTERNAL_FILE) -> List[Dict]:
    out: List[Dict] = []
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return out


def merge_external(applications: List[Dict], inbox_store=None, path: Path = EXTERNAL_FILE) -> int:
    """Merge externally logged applications into the tracker list (in place) and hide them from the inbox.
    Returns how many were new."""
    have_urls = {(a.get("url") or "").split("#")[0] for a in applications if a.get("url")}
    have_text = {(_norm(a.get("job_title", "")), _norm(a.get("company", ""))) for a in applications}
    added = 0
    for ext in read_external(path):
        url = (ext.get("url") or "").split("#")[0]
        text = (_norm(ext.get("title", "")), _norm(ext.get("company", "")))
        if (url and url in have_urls) or text in have_text:
            continue
        applications.append({
            "id": max((a.get("id", 0) for a in applications), default=0) + 1,
            "job_id": None, "job_title": ext.get("title", ""), "company": ext.get("company", ""),
            "status": "applied", "applied_date": ext.get("applied_date"),
            "timeline": [{"status": "applied", "date": ext.get("applied_date"), "note": "applied outside the app"}],
            "notes": ("Cover letter tailored. " if ext.get("letter") else "") + f"Source: {ext.get('source', '')}".strip(),
            "url": ext.get("url", ""),
        })
        have_text.add(text)
        if url:
            have_urls.add(url)
        added += 1
        if inbox_store is not None:
            job = {"url": ext.get("url", ""), "title": ext.get("title", ""), "company": {"name": ext.get("company", "")}}
            if not inbox_store.status(job):
                inbox_store.decide(job, "approved", "applied outside the app")
    return added
