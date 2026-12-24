"""Weekly Telegram report: what you did this week and which sources work best for you."""
import html
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

WEEKLY_STATE_FILE = Path("data/weekly_state.json")
RESPONDED = ("interview", "offer", "rejected", "responded", "screening", "accepted")
APPLIED = ("applied",) + RESPONDED


def _d(value) -> Optional[date]:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def build_stats(applications: List[Dict], inbox: Dict[str, Dict], today: Optional[date] = None) -> Dict:
    today = today or date.today()
    start = today - timedelta(days=7)
    applied_week = [a for a in applications if (d := _d(a.get("applied_date"))) and d > start]
    applied_all = [a for a in applications if a.get("status") in APPLIED or a.get("applied_date")]
    responded = [a for a in applied_all if any(r in str(a.get("status", "")).lower() for r in RESPONDED)]
    by_source: Dict[str, List[int]] = {}
    for a in applied_all:
        src = a.get("source") or "unknown"
        slot = by_source.setdefault(src, [0, 0])
        slot[0] += 1
        slot[1] += a in responded
    decisions = [e for e in inbox.values() if not e.get("alias") and e.get("ts", 0) >= datetime.combine(start, datetime.min.time()).timestamp()]
    return {
        "applied_week": len(applied_week), "applied_total": len(applied_all), "responded": len(responded),
        "response_rate": round(100 * len(responded) / len(applied_all)) if applied_all else None,
        "drafts_waiting": sum(1 for a in applications if a.get("status", "draft") == "draft"),
        "approved_week": sum(1 for e in decisions if e.get("status") == "approved"),
        "skipped_week": sum(1 for e in decisions if e.get("status") == "skipped"),
        "by_source": sorted(((s, n, r) for s, (n, r) in by_source.items()), key=lambda t: (-t[2], -t[1])),
        "interviews": sum(1 for a in applications if "interview" in str(a.get("status", "")).lower()),
    }


def format_report(stats: Dict) -> str:
    e = html.escape
    lines = ["\U0001F4CA <b>Your week in job hunting</b>", ""]
    lines.append(f"Applications sent this week: <b>{stats['applied_week']}</b> (all time: {stats['applied_total']})")
    lines.append(f"Inbox: {stats['approved_week']} approved, {stats['skipped_week']} skipped")
    lines.append(f"Drafts still to apply to: <b>{stats['drafts_waiting']}</b>")
    rate = stats["response_rate"]
    lines.append("Response rate: " + (f"<b>{rate}%</b> ({stats['responded']} of {stats['applied_total']})"
                                      if rate is not None else "not enough data yet"))
    if stats["interviews"]:
        lines.append(f"Interviews: {stats['interviews']}")
    if stats["by_source"]:
        lines += ["", "<b>Sources you applied through</b>"]
        for src, n, r in stats["by_source"][:5]:
            lines.append(f"\u2022 {e(src)}: {n} applied, {r} responded" + (" (source not recorded for older entries)" if src == "unknown" else ""))
    if stats["drafts_waiting"]:
        lines += ["", "Tip: open Applications and finish the drafts before they go stale."]
    return "\n".join(lines)[:3900]


def load_last_sent(path: Path = WEEKLY_STATE_FILE) -> str:
    try:
        return json.loads(Path(path).read_text()).get("last_sent", "")
    except (OSError, ValueError):
        return ""


def save_last_sent(day: str, path: Path = WEEKLY_STATE_FILE):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"last_sent": day}))


def is_due(now: datetime, last_sent: str, weekday: int = 0, hour_time: str = "09:30") -> bool:
    """Due on `weekday` (Mon=0) at/after the time, once per week."""
    if now.weekday() != weekday:
        return False
    hh, mm = (int(x) for x in hour_time.split(":"))
    if (now.hour, now.minute) < (hh, mm):
        return False
    return last_sent != now.date().isoformat()
