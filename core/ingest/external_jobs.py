#!/usr/bin/env python3
"""Turn jobs reported by the Chrome extension or found in alert emails into normal Job objects."""

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit

from core.browser.sites import SITES
from core.database.models import Company, Job, Location
from core.scrapers.api_sources import infer_job_type, parse_date, strip_html
from core.scrapers.browser_sources import clean_url
from core.ingest.card_parser import parse_card

_DOMAIN_TO_NAME = {d: s.name for s in SITES for d in s.domains}
_EXTRA_NAMES = {"upwork.com": "Upwork", "wellfound.com": "Wellfound", "jooble.org": "Jooble",
                "remotive.com": "Remotive", "himalayas.app": "Himalayas", "weworkremotely.com": "We Work Remotely",
                "workable.com": "Workable", "lever.co": "Lever", "greenhouse.io": "Greenhouse"}


def source_for_url(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    for domain, name in {**_EXTRA_NAMES, **_DOMAIN_TO_NAME}.items():
        if host == domain or host.endswith("." + domain):
            return name
    return host or "Web"


def to_job(item: Dict[str, Any], source: Optional[str] = None, via: str = "extension") -> Optional[Job]:
    """Validate one reported job. Returns None for anything that doesn't look like a real posting."""
    title = clean_title(strip_html(item.get("title"), 200).strip())
    url = str(item.get("url") or "").strip()
    if not (3 <= len(title) <= 200) or urlsplit(url).scheme not in ("http", "https"):
        return None
    location_text = strip_html(item.get("location"), 120).strip()
    company_name = strip_html(item.get("company"), 120).strip()
    description = strip_html(item.get("description"), 3000)
    mode = None
    if "kariyer.net" in url:                    # the card text carries clean title/company/city/mode
        card = parse_card(description)
        title = card["title"] or title
        company_name = card["company"] or company_name
        location_text = card["location_text"] or location_text
        mode = card["mode"]
    remote = bool(item.get("remote")) or mode == "remote" or bool(re.search(r"remote|uzaktan|anywhere", f"{location_text} {title}", re.I))
    return Job(
        title=title,
        company=Company(name=company_name or "Unknown"),
        location=Location(city=None if (remote and not location_text) else (location_text or None), is_remote=remote,
                          is_hybrid=(mode == "hybrid")),
        description=description,
        url=clean_url(url),
        source=source or source_for_url(url),
        job_type=infer_job_type(title),
        posted_date=parse_date(item.get("postedDate")),
        extra_data={"via": via, "source_platform": (source or source_for_url(url)).lower()},
    )


_ICON_NAMES = re.compile(r"\b(bookmark_border|bookmark_added|bookmark_add|more_vert|more_horiz|favorite_border|location_on)\b", re.I)
_CARD_TAIL = re.compile(r"\s+(update\s+\d+\s*(saat|g\u00fcn|dakika|hafta|ay)\b|(Tam|Yar\u0131) zamanl\u0131\b).*$", re.I)


def clean_title(title: str) -> str:
    """Titles scraped from listing cards can carry icon names ("bookmark_border more_vert") and card text
    ("Tam zamanl\u0131 2 g\u00fcn"). Keep just the job title."""
    text = _ICON_NAMES.sub(" ", title or "")
    text = _CARD_TAIL.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def to_jobs(items: List[Dict[str, Any]], via: str = "extension", limit: int = 300) -> List[Job]:
    seen, out = set(), []
    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        job = to_job(item, via=via)
        if job and job.url not in seen:
            seen.add(job.url)
            out.append(job)
    return out
