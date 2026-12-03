#!/usr/bin/env python3
"""Job search through the user's own logged-in browser session (read-only).

Generic extraction: find links that look like job postings (per-site regex), then read
the surrounding card text. Works without per-site CSS selectors, so site redesigns
degrade gracefully instead of breaking outright.
Never fabricates jobs; stops at login walls / CAPTCHAs.
"""

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit, urlunsplit

from core.browser.guard import EXTENSION_HINT, RunGuard
from core.browser.session import BrowserSession, SessionBlocked, is_connected
from core.browser.sites import BY_KEY, SiteDef
from core.database.models import Company, Job, Location
from core.scrapers.api_sources import infer_job_type, keywords_match
from core.utils.role_catalog import turkish_for

logger = logging.getLogger(__name__)

_EXTRACT_JS = """
const re = new RegExp(arguments[0], 'i');
const out = [];
for (const a of document.querySelectorAll('a[href]')) {
  const href = a.href;
  if (!re.test(href)) continue;
  let title = (a.getAttribute('aria-label') || a.innerText || a.textContent || '').trim().split('\\n')[0].trim();
  if (title.length < 4) continue;
  let card = a;
  for (let i = 0; i < 7 && card.parentElement; i++) {
    card = card.parentElement;
    const txt = card.innerText || '';
    const marker = card.tagName === 'LI' || card.tagName === 'ARTICLE' ||
      /card|job|result|listing|posting|item/i.test((card.className || '') + ' ' + (card.getAttribute('data-test') || ''));
    if (txt.length >= 40 && marker) break;
  }
  const lines = (card.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean).slice(0, 14);
  out.push({href: href, title: title, lines: lines});
}
return out;
"""

_NOISE = re.compile(r"^(promoted|easy apply|viewed|actively (hiring|recruiting)|new|ago|save|saved|apply|"
                    r"be an early applicant|\d+ (applicants?|clicks)|reposted|with verification|hot|ilan|başvur)",
                    re.IGNORECASE)


def clean_url(url: str) -> str:
    """Strip tracking params but keep the ones that identify the job (jk, currentJobId)."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        # One canonical form per LinkedIn job (regional host, /comm/ prefix and title slug all vary by channel)
        match = re.search(r"/jobs/view/(?:[^/?#]*-)?(\d{6,})", parts.path)
        if match:
            return f"https://www.linkedin.com/jobs/view/{match.group(1)}"
    keep = [p for p in parts.query.split("&") if p.split("=")[0] in ("jk", "currentJobId", "id", "jobId")]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "&".join(keep), ""))


def parse_card(site: SiteDef, item: Dict[str, Any]) -> Optional[Job]:
    title = item["title"].strip()
    lines = [l for l in item.get("lines", []) if l and not _NOISE.match(l)]
    # titles are often repeated twice in the card; drop duplicates and the title itself
    rest, seen = [], {title.lower()}
    for line in lines:
        if line.lower() not in seen and len(line) < 120:
            seen.add(line.lower())
            rest.append(line)
    company = rest[0] if rest else "Unknown"
    location_text = next((l for l in rest[1:] if "," in l or re.search(r"remote|uzaktan|hybrid|hibrit|on-?site", l, re.I)),
                         rest[1] if len(rest) > 1 else "")
    remote = bool(re.search(r"remote|uzaktan|anywhere", f"{location_text} {title}", re.I))
    return Job(
        title=title[:200],
        company=Company(name=company[:120]),
        location=Location(city=None if remote else (location_text[:80] or None), is_remote=remote),
        description=" • ".join(rest[:8]),
        url=clean_url(item["href"]),
        source=site.name,
        job_type=infer_job_type(title),
        extra_data={"source_platform": site.key, "via": "browser_session"},
    )


class BrowserSourceScraper:
    """Not a BaseScraper subclass on purpose: no HTTP session, no WebDriver of its own.
    Implements the small interface SearchWorker/ScraperManager use."""

    MAX_PAGES = 2

    def __init__(self, config=None, site_key: str = ""):
        self.config = config or {}
        self.site: SiteDef = BY_KEY[site_key]
        self.stats = {"jobs_scraped": 0, "errors": [], "requests_made": 0}
        self.logger = logging.getLogger(f"BrowserSource.{site_key}")

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 25) -> List[Job]:
        if self.site.login_required and not is_connected(self.site.key):
            self.stats["errors"].append(
                f"{self.site.name}: not connected (Tools → Connect Accounts), or {EXTENSION_HINT}")
            return []
        guard = RunGuard()
        allowed, why = guard.check(self.site.key)
        if not allowed:
            self.stats["errors"].append(f"{self.site.name}: {why}")
            return []
        guard.record_run(self.site.key)           # counts even if it fails: a failed attempt is still traffic
        session = BrowserSession.acquire(headless=bool(self.config.get("headless", False)))
        try:
            jobs = self._search(session, keywords, location, limit)
            if not jobs:
                self.stats["errors"].append(
                    f"{self.site.name}: page loaded but no job links found ({getattr(self, '_page_info', '?')})")
            return jobs
        except SessionBlocked as exc:
            guard.record_block(self.site.key)     # never push through a challenge: pause this site for 24h
            self.stats["errors"].append(f"{self.site.name}: {exc}; paused 24h – {EXTENSION_HINT}")
            return []
        except Exception as exc:   # noqa: BLE001
            self.stats["errors"].append(f"{self.site.name}: {exc!s:.120}")
            return []
        finally:
            BrowserSession.release(close=False)   # keep Chrome open for the next source in this search

    def _search(self, session: BrowserSession, keywords: str, location: str, limit: int) -> List[Job]:
        driver = session.driver
        jobs: List[Job] = []
        seen = set()
        if self.site.region == "Turkey" or self.site.key == "bionluk":
            turkish = turkish_for(keywords)
            if turkish:   # Turkish boards are searched with Turkish titles
                self.logger.info("Using Turkish title %r for %r", turkish, keywords)
                keywords = turkish
        url = self.site.search(keywords, location)
        for page in range(self.MAX_PAGES):
            self.logger.info("Opening %s (page %d)", url, page + 1)
            driver.get(url)
            self.stats["requests_made"] += 1
            session.pause(3.0, 6.0)
            session.check_blocked()
            session.scroll_page()
            if page == 0:
                self._page_info = f"title={driver.title[:60]!r} url={driver.current_url[:80]}"
            for item in driver.execute_script(_EXTRACT_JS, self.site.job_href):
                job = parse_card(self.site, item)
                if not job or job.url in seen:
                    continue
                seen.add(job.url)
                if not keywords_match(keywords, job.title, job.description) and self.site.key in ("upwork",):
                    continue
                jobs.append(job)
                self.stats["jobs_scraped"] += 1
                if len(jobs) >= limit:
                    return jobs
            nxt = self._next_page_url(url, page + 1)
            if not nxt or len(jobs) == 0:
                break
            url = nxt
            session.pause(4.0, 8.0)   # human-like gap between pages
        return jobs

    @staticmethod
    def _next_page_url(url: str, page_index: int) -> Optional[str]:
        # Conservative: only sites with an obvious `page`/`start` parameter get a 2nd page
        if "linkedin.com" in url:
            return f"{url}&start={25 * (page_index)}"
        if "indeed." in url:
            return f"{url}&start={10 * page_index}"
        return None

    def get_job_details(self, job_url: str):
        return None

    def close(self):
        pass
