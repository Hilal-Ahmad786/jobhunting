#!/usr/bin/env python3
"""Notice interview invitations, offers and rejections in your mailbox and update the tracker.

Safety (deliberate):
- READ-ONLY: INBOX opened read-only, bodies fetched with BODY.PEEK (nothing is marked read, moved or deleted).
- A message body is opened only when its sender/subject names a company you applied to, or the subject itself
  looks like a hiring reply. Everything else is never downloaded.
- Email text is NOT stored. Only: company, detected status, the subject line and the Message-ID go into
  data/application_events.jsonl; the app merges those into the tracker.
- Works with an app password (Gmail: myaccount.google.com/apppasswords). Never uses your main password.
"""
import email
import imaplib
import json
import re
import time
from datetime import datetime, timedelta
from email import policy
from email.utils import parseaddr
from pathlib import Path
from typing import Callable, Dict, List, Optional

EVENTS_FILE = Path("data/application_events.jsonl")
SEEN_FILE = Path("data/reply_seen.json")
MAX_SEEN = 3000

# Turkish + English phrases. Order matters: offer > interview > rejection (a rejection can mention "mülakat").
_OFFER = re.compile(r"\b(job offer|offer letter|pleased to offer|iş teklifi|teklif mektubu|size .{0,30}teklif)\b", re.I)
_INTERVIEW = re.compile(
    r"(mülakat|mulakat|görüşme(ye)? davet|görüşme planla|görüşme tarih|ön görüşme|telefon görüşmesi|online görüşme|"
    r"interview|schedule a (call|chat|meeting)|invite you to|would like to (speak|meet|talk)|next step.{0,30}call|"
    r"availability for a (call|chat)|book a (time|slot)|calendly\.com|cal\.com)", re.I)
_REJECT = re.compile(
    r"(olumsuz|uygun (bulmad|görmed)|maalesef|diğer adaylar|başka (bir )?aday|değerlendirme(miz)? sonucu|"
    r"süreç(te)? devam (etmeyece|edemeyece)|unfortunately|regret to inform|not (be )?moving forward|"
    r"will not be (moving|proceeding)|decided to (move forward|proceed) with (other|another)|position has been filled|"
    r"other candidates|not selected|no longer (being )?considered)", re.I)
_ACK = re.compile(r"(başvurunuz (alınd|ulaş|iletil)|we (have )?received your application|thank you for applying|"
                  r"application (received|submitted)|başvurunuz için teşekkür)", re.I)
_HIRING_SUBJECT = re.compile(r"(başvuru|application|mülakat|interview|görüşme|candidate|aday|position|pozisyon|offer|teklif)", re.I)
_GENERIC = {"ltd", "şti", "sti", "a.ş", "aş", "as", "san", "tic", "ticaret", "sanayi", "anonim", "limited", "şirketi", "sirketi",
            "ve", "dış", "dis", "grup", "group", "holding", "inc", "llc", "gmbh", "co", "company", "turizm", "yapı", "yapi",
            "inşaat", "insaat", "mühendislik", "muhendislik", "danışmanlık", "danismanlik", "org", "com", "net", "the"}


def classify(subject: str, body: str = "") -> Optional[str]:
    """'offer_received' | 'interview_scheduled' | 'rejected' | 'received' | None."""
    text = f"{subject}\n{body}"
    if _REJECT.search(text) and not re.search(r"(görüşmeye davet|invite you to)", text, re.I):
        return "rejected"
    if _OFFER.search(text):
        return "offer_received"
    if _INTERVIEW.search(text):
        return "interview_scheduled"
    if _ACK.search(text):
        return "received"
    return None


def _tokens(name: str) -> List[str]:
    toks = re.findall(r"[0-9a-zçğıöşüİ]+", (name or "").lower().replace("i̇", "i"))
    return [t for t in toks if len(t) >= 3 and t not in _GENERIC]


def match_application(sender: str, subject: str, applications: List[Dict]) -> Optional[Dict]:
    """The application whose company is named in the sender (display name / domain) or subject."""
    display, address = parseaddr(sender or "")
    domain = address.rsplit("@", 1)[-1].lower() if "@" in address else ""
    hay = " ".join([display.lower(), domain.replace(".", " "), (subject or "").lower()])
    best, best_len = None, 0
    for app in applications:
        if app.get("status") in ("draft", "withdrawn"):
            continue
        toks = _tokens(app.get("company", ""))
        if not toks:
            continue
        primary = toks[0]            # the distinctive first word ("sultan" in "Sultan Kasrı ...")
        if re.search(r"(?<![0-9a-zçğıöşü])" + re.escape(primary), hay) and len(primary) > best_len:
            best, best_len = app, len(primary)
    return best


class ReplyChecker:
    def __init__(self, host: str, user: str, password: str, seen_path: Path = SEEN_FILE,
                 events_path: Path = EVENTS_FILE, imap_factory: Optional[Callable] = None):
        self.host, self.user, self.password = host.strip(), user.strip(), password
        self.seen_path, self.events_path = Path(seen_path), Path(events_path)
        self._factory = imap_factory or (lambda h: imaplib.IMAP4_SSL(h, 993, timeout=30))
        try:
            self._seen: List[str] = json.loads(self.seen_path.read_text())
        except (OSError, ValueError):
            self._seen = []

    def _err(self, exc) -> str:
        text = str(exc)
        return text.replace(self.password, "***") if self.password else text

    def _connect(self):
        conn = self._factory(self.host)
        conn.login(self.user, self.password)
        status, _ = conn.select("INBOX", readonly=True)
        if status != "OK":
            raise imaplib.IMAP4.error("could not open INBOX")
        return conn

    def _headers(self, conn, days: int, max_messages: int = 500) -> List[Dict]:
        since = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
        status, data = conn.search(None, "SINCE", since)
        if status != "OK" or not data or not data[0]:
            return []
        ids = data[0].split()[-max_messages:]
        status, rows = conn.fetch(b",".join(ids).decode(), "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT MESSAGE-ID DATE)])")
        out, it = [], iter(ids)
        for row in rows or []:
            if not isinstance(row, tuple):
                continue
            msg = email.message_from_bytes(row[1], policy=policy.default)
            out.append({"id": next(it, b"").decode(), "from": str(msg.get("From", "")),
                        "subject": str(msg.get("Subject", "")), "mid": str(msg.get("Message-ID", "")).strip(),
                        "date": str(msg.get("Date", ""))})
        return out

    def _snippet(self, conn, msg_id: str, limit: int = 3000) -> str:
        status, rows = conn.fetch(msg_id, "(BODY.PEEK[TEXT]<0.%d>)" % limit)
        for row in rows or []:
            if isinstance(row, tuple):
                raw = row[1].decode("utf-8", "ignore")
                raw = re.sub(r"<[^>]+>", " ", raw)
                return re.sub(r"\s+", " ", raw)[:limit]
        return ""

    def check(self, applications: List[Dict], days: int = 14) -> List[Dict]:
        """New events (dicts) found in the last `days`; also appended to the events file."""
        from core.ingest.email_alerts import sender_site
        try:
            conn = self._connect()
        except (imaplib.IMAP4.error, OSError) as exc:
            raise RuntimeError(f"Email check failed: {self._err(exc)[:140]}") from None
        events: List[Dict] = []
        try:
            for h in reversed(self._headers(conn, days)):
                if not h["mid"] or h["mid"] in self._seen or sender_site(h["from"]):
                    continue                                           # alerts are handled elsewhere
                app = match_application(h["from"], h["subject"], applications)
                from_subject = classify(h["subject"])
                if not app and not (from_subject and _HIRING_SUBJECT.search(h["subject"])):
                    continue
                status = from_subject
                if app and status in (None, "received"):
                    body_status = classify(h["subject"], self._snippet(conn, h["id"]))
                    status = body_status or status
                self._seen.append(h["mid"])
                if not status:
                    continue
                events.append({"mid": h["mid"], "company": (app or {}).get("company", parseaddr(h["from"])[0]),
                               "app_id": (app or {}).get("id"), "status": status, "subject": h["subject"][:160],
                               "matched": bool(app), "ts": time.strftime("%Y-%m-%d %H:%M")})
        finally:
            try:
                conn.logout()
            except Exception:   # noqa: BLE001
                pass
        self._seen = self._seen[-MAX_SEEN:]
        self.seen_path.parent.mkdir(parents=True, exist_ok=True)
        self.seen_path.write_text(json.dumps(self._seen))
        if events:
            with self.events_path.open("a", encoding="utf-8") as fh:
                for e in events:
                    fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        return events


def read_events(path: Path = EVENTS_FILE) -> List[Dict]:
    out = []
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


_RANK = {"draft": 0, "applied": 1, "reviewed": 2, "interview_scheduled": 3, "interviewed": 4, "offer_received": 5,
         "accepted": 6, "rejected": 7, "withdrawn": 8}


def merge_events(applications: List[Dict], path: Path = EVENTS_FILE) -> int:
    """Apply reply events to tracker entries (in place). Never overwrites a manual accepted/withdrawn/offer status.
    Returns number of entries changed."""
    by_id = {a.get("id"): a for a in applications}
    changed = 0
    for e in read_events(path):
        status = e.get("status")
        app = by_id.get(e.get("app_id"))
        if not app or status not in ("interview_scheduled", "rejected", "offer_received"):
            continue
        marker = f"mail:{e.get('mid')}"
        if any(t.get("note") == marker for t in app.get("timeline", [])):
            continue
        if app.get("status") in ("accepted", "withdrawn", "offer_received") and status != "offer_received":
            continue
        if status == "rejected" and _RANK.get(app.get("status"), 0) >= _RANK["interview_scheduled"] and app.get("status") != "rejected":
            pass                                           # a later rejection after an interview is real: allow
        app["status"] = status
        app.setdefault("timeline", []).append({"status": status, "date": e.get("ts"), "note": marker, "subject": e.get("subject")})
        changed += 1
    return changed


def telegram_text(events: List[Dict]) -> str:
    import html
    icon = {"interview_scheduled": "📅 Interview", "offer_received": "🎉 Offer", "rejected": "✖ Rejected", "received": "✓ Received"}
    lines = ["<b>📬 Application replies</b>"]
    for e in events:
        if e["status"] == "received":
            continue
        lines.append(f"{icon.get(e['status'], e['status'])} – {html.escape(e.get('company', ''))}\n<i>{html.escape(e.get('subject', ''))}</i>")
    return "\n".join(lines) if len(lines) > 1 else ""
