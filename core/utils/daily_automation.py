"""Hands-free background jobs, shared by the app (timer) and tools/daily_run.py (launchd, app closed).

 * project hunt  : once a day from 08:40 - free feeds -> data/projects.db -> Telegram digest of new leads
 * job feeds    : once a day from 08:50 - Adzuna/Remotive/Jobicy/Himalayas/Arbeitnow -> jobs DB (new, well-scored only)
 * reply check   : every 2 hours - read-only mailbox scan for interview / offer / rejection replies
Each task records its own last-run in data/automation_state.json, so running both the app and the scheduler
never doubles up. Nothing here submits an application or sends an email.
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

STATE_FILE = Path("data/automation_state.json")
TRACKER_FILE = Path("data/application_tracker.json")
HUNT_HOUR_MIN = 8 * 60 + 40
REPLY_EVERY_S = 2 * 3600


def _state() -> Dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def _save(state: Dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(STATE_FILE)


def hunt_due(now: datetime, state: Dict) -> bool:
    return now.hour * 60 + now.minute >= HUNT_HOUR_MIN and state.get("hunt_day") != now.date().isoformat()


def feeds_due(now: datetime, state: Dict) -> bool:
    return now.hour * 60 + now.minute >= HUNT_HOUR_MIN + 10 and state.get("feeds_day") != now.date().isoformat()


def replies_due(now_ts: float, state: Dict) -> bool:
    return now_ts - float(state.get("replies_ts", 0)) >= REPLY_EVERY_S


def mail_accounts() -> List[Dict]:
    """Mailboxes to watch: EMAIL_USERNAME/EMAIL_PASSWORD, plus optional EMAIL_USERNAME_2/EMAIL_PASSWORD_2 (and _3...)."""
    out = []
    for suffix in ("", "_2", "_3"):
        user, password = os.getenv(f"EMAIL_USERNAME{suffix}", "").strip(), os.getenv(f"EMAIL_PASSWORD{suffix}", "")
        if user and password and not user.startswith("your-"):
            out.append({"host": os.getenv(f"EMAIL_IMAP_HOST{suffix}", "imap.gmail.com"), "user": user,
                        "password": password, "seen": Path(f"data/reply_seen{suffix}.json")})
    return out


def mail_credentials() -> Optional[Dict]:
    accounts = mail_accounts()
    return accounts[0] if accounts else None


def load_applications() -> List[Dict]:
    try:
        return json.loads(TRACKER_FILE.read_text())
    except (OSError, ValueError):
        return []


def run_due(applications: Optional[List[Dict]] = None, now: Optional[datetime] = None,
            send: Optional[Callable] = None, force: bool = False, log: Callable[[str], None] = print) -> Dict:
    """Run whichever background tasks are due. Returns a small report. Never raises."""
    from core.utils import telegram_notifier
    now = now or datetime.now()
    send = send or (telegram_notifier.send_message if telegram_notifier.configured() else (lambda _t: (False, "telegram not set up")))
    state, report = _state(), {"hunt": None, "feeds": None, "replies": None}
    applications = applications if applications is not None else load_applications()

    if force or hunt_due(now, state):
        try:
            from core.projects import runner
            from core.projects.profile import ProjectProfile
            from core.projects.store import ProjectStore
            store, profile = ProjectStore(), ProjectProfile.load()
            summary = runner.run(store, profile)
            sent = runner.alert(store, profile.min_score, send=send) if telegram_notifier.configured() else 0
            report["hunt"] = {"new": summary["new"], "alerted": sent}
            state["hunt_day"] = now.date().isoformat()
            log(f"project hunt: {summary['new']} new, {sent} alerted")
        except Exception as exc:     # noqa: BLE001
            report["hunt"] = {"error": type(exc).__name__}
            log(f"project hunt failed: {type(exc).__name__}")

    if force or feeds_due(now, state):
        try:
            from core.utils import job_feeds
            res = job_feeds.run(log=log)
            report["feeds"] = res
            state["feeds_day"] = now.date().isoformat()
            log(f"job feeds: {res['saved']} new of {res['fetched']} fetched {res['by_source']}")
            if res["saved"]:
                send(f"\U0001F4E5 Job feeds: {res['saved']} new matching jobs added to your Review Inbox.")
        except Exception as exc:     # noqa: BLE001
            report["feeds"] = {"error": type(exc).__name__}
            log(f"job feeds failed: {type(exc).__name__}")

    if force or replies_due(now.timestamp(), state):
        accounts = mail_accounts()
        if accounts:
            from core.ingest.reply_tracker import ReplyChecker, telegram_text
            total, errors = 0, []
            for acc in accounts:
                try:
                    events = ReplyChecker(acc["host"], acc["user"], acc["password"], seen_path=acc["seen"]).check(applications)
                    total += len(events)
                    text = telegram_text(events)
                    if text:
                        send(text)
                except Exception as exc:   # noqa: BLE001 - e.g. login refused; retry next interval, no crash
                    errors.append(str(exc).replace(acc["password"], "***")[:140])
            report["replies"] = {"events": total, "mailboxes": len(accounts)}
            state["replies_ts"] = now.timestamp()
            if errors:
                report["replies"]["error"] = "; ".join(errors)
                state["replies_error"] = report["replies"]["error"]
                log(f"reply check problems: {report['replies']['error']}")
            else:
                state.pop("replies_error", None)
            log(f"reply check: {total} event(s) from {len(accounts)} mailbox(es)")
        else:
            report["replies"] = {"error": "mailbox not configured (EMAIL_USERNAME / EMAIL_PASSWORD)"}
    _save(state)
    return report
