"""Run all feeds, score, store, and (optionally) alert. Used by tools/hunt_projects.py and the scheduler."""
import html
import time
from typing import Dict, List, Optional

from core.projects import feeds as feeds_mod
from core.projects.profile import ProjectProfile, score_lead
from core.projects.store import ProjectStore


def run(store: Optional[ProjectStore] = None, profile: Optional[ProjectProfile] = None,
        only: Optional[List[str]] = None, feeds: Optional[Dict] = None) -> Dict:
    store = store or ProjectStore()
    profile = profile or ProjectProfile.load()
    feeds = feeds if feeds is not None else feeds_mod.FEEDS
    summary: Dict = {"feeds": {}, "new": 0, "kept": 0, "skipped": {}}
    for name, fn in feeds.items():
        if only and name not in only:
            continue
        try:
            leads, error = fn()
        except Exception as exc:       # a feed bug must not stop the others
            leads, error = [], f"{name}: {type(exc).__name__}"
        new = kept = 0
        for lead in leads:
            result = score_lead(lead, profile)
            if result.skip:
                reason = "too many bids" if "bids already" in result.skip else "budget too low" if "below" in result.skip \
                    else "too old" if "days old" in result.skip else result.skip.split(":")[0]
                summary["skipped"][reason] = summary["skipped"].get(reason, 0) + 1
                continue
            kept += 1
            if store.upsert(lead, result.score, result.services, result.reasons):
                new += 1
        summary["feeds"][name] = {"fetched": len(leads), "kept": kept, "new": new, "error": error}
        summary["new"] += new
        summary["kept"] += kept
    summary["finished"] = time.strftime("%Y-%m-%d %H:%M")
    return summary


def format_digest(leads: List[Dict], limit: int = 8) -> str:
    if not leads:
        return ""
    lines = [f"<b>🎯 {len(leads)} new project lead{'s' if len(leads) != 1 else ''}</b>"]
    for l in leads[:limit]:
        budget = ""
        if l.get("budget_max") or l.get("budget_min"):
            budget = f" · {l.get('currency') or ''} {int(l.get('budget_min') or 0)}-{int(l.get('budget_max') or 0)}"
        lines.append(f"{l['score']}% <a href=\"{html.escape(l.get('url') or '')}\">{html.escape((l.get('title') or '')[:70])}</a>"
                     f"{budget}{' · ' + html.escape(l['country']) if l.get('country') else ''}")
    if len(leads) > limit:
        lines.append(f"… and {len(leads) - limit} more (python tools/hunt_projects.py list)")
    return "\n".join(lines)


def alert(store: ProjectStore, min_score: int, send=None) -> int:
    """Telegram digest of high-scoring leads not yet alerted. Returns how many were sent."""
    from core.utils import telegram_notifier
    send = send or telegram_notifier.send_message
    if send is telegram_notifier.send_message and not telegram_notifier.configured():
        return 0
    leads = store.top(min_score=min_score, only_unalerted=True, limit=50)
    if not leads:
        return 0
    ok, _err = send(format_digest(leads))
    if ok:
        store.mark_alerted([l["id"] for l in leads])
        return len(leads)
    return 0
