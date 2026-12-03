#!/usr/bin/env python3
"""Read job-alert emails (LinkedIn, Kariyer.net, Upwork, Indeed, ...) from your mailbox over IMAP.

Privacy / safety (deliberate):
- READ-ONLY: mailbox opened read-only and bodies fetched with BODY.PEEK, so nothing is marked as read,
  moved or deleted.
- Only messages whose sender belongs to a known job site are opened; everything else is never downloaded.
- Email text is not stored: only the extracted job links and processed Message-IDs (data/email_seen.json).
- Works with an app password (Gmail: myaccount.google.com/apppasswords), never your main password.
"""

import email
import imaplib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email import policy
from email.utils import parseaddr
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlsplit

from bs4 import BeautifulSoup

from core.browser.sites import SITES
from core.scrapers.browser_sources import _NOISE, clean_url

EMAIL_SEEN_FILE = Path("data/email_seen.json")
MAX_SEEN = 3000

# sender domain -> (display name, job-link regex)
_EXTRA = {
    "upwork.com": ("Upwork", r"upwork\.com/(jobs/|freelance-jobs/|nx/)"),
    "wellfound.com": ("Wellfound", r"wellfound\.com/(jobs|company)/"),
    "jooble.org": ("Jooble", r"jooble\.org/(desc|jdp)/"),
    "himalayas.app": ("Himalayas", r"himalayas\.app/(companies|jobs)/"),
    "remotive.com": ("Remotive", r"remotive\.com/remote-jobs/"),
    "weworkremotely.com": ("We Work Remotely", r"weworkremotely\.com/remote-jobs/"),
    "workingnomads.com": ("Working Nomads", r"workingnomads\.com/job"),
}
SENDERS: Dict[str, Tuple[str, str]] = {d: (s.name, s.job_href) for s in SITES for d in s.domains}
SENDERS.update(_EXTRA)

_SKIP_TEXT = re.compile(r"unsubscribe|view (all|more)|see (all|more)|manage|settings|preferences|privacy|"
                        r"help|download|app store|google play|edit alert|create alert|abonelikten|tümünü", re.I)


@dataclass
class AlertResult:
    site: str
    subject: str
    jobs: List[Dict] = field(default_factory=list)

    @property
    def label(self) -> str:
        return f"✉ {self.site}: {self.subject[:60]}"


def sender_site(from_header: str) -> Optional[Tuple[str, str, str]]:
    """(domain, site name, job regex) when the sender belongs to a known job site."""
    address = parseaddr(from_header or "")[1].lower()
    host = address.rsplit("@", 1)[-1] if "@" in address else ""
    for domain, (name, pattern) in SENDERS.items():
        if host == domain or host.endswith("." + domain):
            return domain, name, pattern
    return None


def _real_url(href: str, domain: str) -> Optional[str]:
    """The job-site URL for a link. Click-tracking redirects (even on the site's own subdomains, like
    click.linkedin.com) embed the real URL as a query value, so look inside first."""
    href = (href or "").strip()
    if not href.lower().startswith(("http://", "https://")):
        return None
    for values in parse_qs(urlsplit(href).query).values():
        for value in values:
            candidate = unquote(value)
            if candidate.lower().startswith("http"):
                chost = (urlsplit(candidate).hostname or "").lower()
                if chost == domain or chost.endswith("." + domain):
                    return candidate
    host = (urlsplit(href).hostname or "").lower()
    return href if host == domain or host.endswith("." + domain) else None


def parse_alert_html(html: str, domain: str, pattern: str, limit: int = 60) -> List[Dict]:
    """Job links inside one alert email, with company/location read from the text around each link."""
    soup = BeautifulSoup(html or "", "html.parser")
    job_re = re.compile(pattern, re.I)
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        url = _real_url(a["href"], domain)
        if not url or not job_re.search(url):
            continue
        title = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if not (4 <= len(title) <= 160) or _SKIP_TEXT.search(title) or _NOISE.match(title):
            continue
        key = clean_url(url)
        if key in seen:
            continue
        seen.add(key)
        card = a
        for _ in range(6):
            parent = card.parent
            if parent is None:
                break
            card = parent
            if len([t for t in card.get_text("\n", strip=True).split("\n") if t]) >= 3:
                break
        lines, known = [], {title.lower()}
        for raw in card.get_text("\n", strip=True).split("\n"):
            line = re.sub(r"\s+", " ", raw).strip()
            if line and len(line) < 120 and line.lower() not in known and not _NOISE.match(line) \
                    and not _SKIP_TEXT.search(line):
                known.add(line.lower())
                lines.append(line)
        company = lines[0] if lines else ""
        place = next((l for l in lines[1:] if "," in l or re.search(r"remote|uzaktan|hybrid|hibrit", l, re.I)),
                     lines[1] if len(lines) > 1 else "")
        out.append({"title": title, "company": company, "location": place, "url": url,
                    "description": " • ".join(lines[:8])})
        if len(out) >= limit:
            break
    return out


class EmailAlertReader:
    def __init__(self, host: str, user: str, password: str, seen_path: Path = EMAIL_SEEN_FILE,
                 imap_factory: Optional[Callable] = None):
        self.host, self.user, self.password = host.strip(), user.strip(), password
        self.seen_path = Path(seen_path)
        self._factory = imap_factory or (lambda h: imaplib.IMAP4_SSL(h, 993, timeout=30))
        try:
            self._seen: List[str] = json.loads(self.seen_path.read_text())
        except (OSError, ValueError):
            self._seen = []

    # ---------------------------------------------------------------- connection
    def _connect(self):
        conn = self._factory(self.host)
        conn.login(self.user, self.password)
        status, _ = conn.select("INBOX", readonly=True)     # read-only: cannot change anything
        if status != "OK":
            raise imaplib.IMAP4.error("could not open INBOX")
        return conn

    def test(self) -> Tuple[bool, str, int]:
        """Log in and count recent job-site emails. Never returns the password in the message."""
        try:
            conn = self._connect()
            try:
                headers = self._recent_headers(conn, days=14)
            finally:
                self._close(conn)
        except imaplib.IMAP4.error as exc:
            text = str(exc).replace(self.password, "***") if self.password else str(exc)
            return False, f"Login failed: {text[:140]}. Gmail needs an app password (2-Step Verification on).", 0
        except (OSError, TimeoutError) as exc:
            return False, f"Can't reach {self.host}: {exc!s:.100}", 0
        matching = sum(1 for h in headers if sender_site(h["from"]))
        return True, f"Connected. {matching} job-alert emails in the last 14 days.", matching

    @staticmethod
    def _close(conn):
        try:
            conn.logout()
        except Exception:   # noqa: BLE001
            pass

    # ------------------------------------------------------------------- reading
    def _recent_headers(self, conn, days: int, max_messages: int = 400) -> List[Dict]:
        since = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
        status, data = conn.search(None, "SINCE", since)
        if status != "OK" or not data or not data[0]:
            return []
        ids = data[0].split()[-max_messages:]
        status, rows = conn.fetch(b",".join(ids).decode(),
                                  "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT MESSAGE-ID DATE)])")
        headers, id_iter = [], iter(ids)
        for row in rows or []:
            if not isinstance(row, tuple):
                continue
            msg = email.message_from_bytes(row[1], policy=policy.default)
            headers.append({"id": next(id_iter, b"").decode(), "from": str(msg.get("From", "")),
                            "subject": str(msg.get("Subject", "")), "mid": str(msg.get("Message-ID", "")).strip()})
        return headers

    def check(self, days: int = 7, max_bodies: int = 30) -> List[AlertResult]:
        """New job-alert emails since the last check, parsed into jobs (read-only)."""
        try:
            conn = self._connect()
        except (imaplib.IMAP4.error, OSError) as exc:
            text = str(exc).replace(self.password, "***") if self.password else str(exc)
            raise RuntimeError(f"Email check failed: {text[:140]}") from None
        results: List[AlertResult] = []
        try:
            fresh = [h for h in self._recent_headers(conn, days)
                     if h["mid"] and h["mid"] not in self._seen and sender_site(h["from"])]
            for header in reversed(fresh[-max_bodies:]):              # newest first
                domain, site, pattern = sender_site(header["from"])
                status, rows = conn.fetch(header["id"], "(BODY.PEEK[])")
                if status != "OK":
                    continue
                raw = next((r[1] for r in rows if isinstance(r, tuple)), b"")
                msg = email.message_from_bytes(raw, policy=policy.default)
                body = msg.get_body(preferencelist=("html", "plain"))
                html = body.get_content() if body is not None else ""
                jobs = parse_alert_html(html, domain, pattern) if body is not None and body.get_content_type() == "text/html" else []
                results.append(AlertResult(site=site, subject=header["subject"], jobs=jobs))
                self._seen.append(header["mid"])
        finally:
            self._close(conn)
        self._seen = self._seen[-MAX_SEEN:]
        self.seen_path.parent.mkdir(parents=True, exist_ok=True)
        self.seen_path.write_text(json.dumps(self._seen))
        return results
