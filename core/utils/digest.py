#!/usr/bin/env python3
"""Daily digest: one Telegram message with the best new matches and what needs doing today."""

import html
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from core.utils.telegram_notifier import MAX_MESSAGE, _job_line

DIGEST_STATE_FILE = Path("data/digest_state.json")
APPLY_WITHIN_DAYS = 2          # an approved job should be applied to within this many days


def apply_by_date(today: Optional[date] = None, days: int = APPLY_WITHIN_DAYS) -> str:
    return ((today or date.today()) + timedelta(days=days)).isoformat()


def apply_reminders(applications: List[Dict], today: Optional[date] = None) -> List[Dict]:
    """Approved-but-not-yet-applied drafts whose apply-by date is today or past."""
    today = today or date.today()
    out = []
    for app in applications:
        if app.get("status", "draft") != "draft" or not app.get("apply_by"):
            continue
        try:
            due = date.fromisoformat(str(app["apply_by"])[:10])
        except ValueError:
            continue
        if due <= today:
            out.append({"title": app.get("job_title", ""), "company": app.get("company", ""),
                        "url": app.get("url", ""), "days_late": (today - due).days})
    out.sort(key=lambda r: -r["days_late"])
    return out


def is_due(now: datetime, hhmm: str, last_sent: Optional[str]) -> bool:
    """True once per day, from the chosen time onward."""
    try:
        hour, minute = (int(part) for part in hhmm.split(":"))
    except ValueError:
        hour, minute = 9, 0
    if last_sent == now.date().isoformat():
        return False
    return (now.hour, now.minute) >= (hour, minute)


def format_digest(top: List[Tuple[Dict, int]], waiting: int, apply_due: List[Dict],
                  followups_due: List[Tuple[str, str]], today: Optional[date] = None, max_jobs: int = 10) -> str:
    """`top` is [(job, score)] best first; `waiting` the total in the Review Inbox;
    `followups_due` is [(company, role)]. Returns "" when there is nothing worth sending."""
    if not top and not apply_due and not followups_due:
        return ""
    today = today or date.today()
    lines = [f"☀️ <b>Good morning — your job digest</b> <i>({today.strftime('%a %d %b')})</i>", ""]
    if apply_due:
        lines.append(f"\U0001F4DD <b>Apply today ({len(apply_due)})</b>")
        for item in apply_due[:5]:
            label = html.escape(f"{item['title']} — {item['company']}")
            link = html.escape(item["url"], quote=True)
            late = f" <i>({item['days_late']}d overdue)</i>" if item["days_late"] else ""
            lines.append(f'• <a href="{link}">{label}</a>{late}' if link else f"• {label}{late}")
        lines.append("")
    if followups_due:
        lines.append(f"\U0001F4E8 <b>Follow up ({len(followups_due)})</b>")
        for company, role in followups_due[:5]:
            lines.append(f"• {html.escape(company)} — {html.escape(role)}")
        lines.append("")
    if top:
        lines.append(f"\U0001F3AF <b>Top matches</b> ({waiting} waiting in your Review Inbox)")
        for i, (job, score) in enumerate(top[:max_jobs], start=1):
            lines.append(_job_line(i, job, score))
        lines.append("\nDecide in the app → <b>Review Inbox</b>.")
    return "\n".join(lines).rstrip()[:MAX_MESSAGE]


def load_last_sent(path: Path = DIGEST_STATE_FILE) -> Optional[str]:
    try:
        return json.loads(Path(path).read_text()).get("last_sent")
    except (OSError, ValueError):
        return None


def save_last_sent(day: str, path: Path = DIGEST_STATE_FILE) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"last_sent": day}))
