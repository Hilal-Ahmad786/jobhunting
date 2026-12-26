"""Freelance-platform alert emails -> project leads. Upwork, PeoplePerHour, Guru and Freelancer.com only offer
saved-search alerts by email, so the mailbox (opened READ-ONLY, BODY.PEEK) is the legitimate feed. Nothing is
marked read, moved or deleted, and nothing is ever sent."""
import email
import hashlib
import imaplib
import re
import time
from datetime import date, timedelta
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime
from typing import Callable, Dict, List, Optional

from core.projects.feeds import Result, _strip

SENDERS = {"upwork.com": "Upwork alert", "peopleperhour.com": "PeoplePerHour alert", "guru.com": "Guru alert",
           "freelancer.com": "Freelancer alert", "bionluk.com": "Bionluk alert", "freelancermap.com": "Freelancermap alert",
           "malt.com": "Malt alert", "workana.com": "Workana alert", "codeable.io": "Codeable alert"}
_URL = re.compile(r"https?://[^\s<>\"')\]]+")


def _header(msg, name: str) -> str:
    try:
        return str(make_header(decode_header(msg.get(name, ""))))
    except Exception:       # noqa: BLE001
        return msg.get(name, "") or ""


def _body(msg) -> str:
    parts = msg.walk() if msg.is_multipart() else [msg]
    plain = html_ = ""
    for p in parts:
        ctype = p.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        try:
            text = p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "replace")
        except Exception:    # noqa: BLE001
            continue
        if ctype == "text/plain" and not plain:
            plain = text
        elif ctype == "text/html" and not html_:
            html_ = text
    return plain or html_


def parse_alert(raw: bytes, domain_names: Optional[Dict[str, str]] = None) -> Optional[Dict]:
    names = domain_names or SENDERS
    msg = email.message_from_bytes(raw)
    sender = _header(msg, "From").lower()
    source = next((label for dom, label in names.items() if dom in sender), None)
    if not source:
        return None
    body = _body(msg)
    domain = next(d for d in names if d in sender)
    link = next((u for u in _URL.findall(body) if domain in u.lower()), None) or next(iter(_URL.findall(body)), "")
    mid = _header(msg, "Message-ID") or hashlib.sha1(raw[:2000]).hexdigest()
    try:
        ts = parsedate_to_datetime(msg.get("Date")).timestamp()
    except (TypeError, ValueError):
        ts = time.time()
    return {"source": source, "ext_id": hashlib.sha1(mid.encode()).hexdigest()[:20],
            "title": _strip(_header(msg, "Subject"), 220), "description": _strip(body, 3000), "url": link.rstrip(".,"),
            "budget_min": None, "budget_max": None, "currency": "USD", "budget_type": "fixed", "country": "",
            "bids": None, "posted_ts": ts, "tags": ""}


def read_alerts(host: str, user: str, password: str, days: int = 4, imap_factory: Optional[Callable] = None,
                max_messages: int = 60) -> Result:
    factory = imap_factory or (lambda h: imaplib.IMAP4_SSL(h, 993, timeout=30))
    leads: List[Dict] = []
    try:
        conn = factory(host)
        conn.login(user, password)
        if conn.select("INBOX", readonly=True)[0] != "OK":
            return [], "alert mailbox: cannot open INBOX"
        since = (date.today() - timedelta(days=days)).strftime("%d-%b-%Y")
        ids: List[bytes] = []
        for dom in SENDERS:
            status, data = conn.search(None, f'(SINCE {since} FROM "{dom}")')
            if status == "OK" and data and data[0]:
                ids.extend(data[0].split())
        for mid in list(dict.fromkeys(ids))[:max_messages]:
            status, parts = conn.fetch(mid, "(BODY.PEEK[])")
            if status != "OK" or not parts or not isinstance(parts[0], tuple):
                continue
            lead = parse_alert(parts[0][1])
            if lead:
                leads.append(lead)
        conn.logout()
    except Exception as exc:     # noqa: BLE001 - never raise; the other feeds must still run
        return leads, f"alert mailbox: {str(exc).replace(password, '***')[:100]}"
    return leads, None


def alert_emails() -> Result:
    from core.utils.daily_automation import mail_accounts
    leads: List[Dict] = []
    errors: List[str] = []
    for acc in mail_accounts():
        got, err = read_alerts(acc["host"], acc["user"], acc["password"])
        leads.extend(got)
        if err:
            errors.append(err)
    return leads, "; ".join(errors) or None
