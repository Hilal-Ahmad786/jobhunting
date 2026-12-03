#!/usr/bin/env python3
"""Site definitions for browser-session job sources.

Each site: where the user logs in, how a search URL is built, and what a job
link looks like. Extraction is generic (job-link based), so adding a platform is
one entry. `auth_cookies` (if known) lets us verify a login actually happened.
"""

import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

from core.utils.location_data import country_of, normalize


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalize(text)).strip("-")


@dataclass(frozen=True)
class SiteDef:
    key: str                                   # stable id, e.g. "linkedin"
    name: str                                  # display name
    region: str                                # grouping in the UI
    login_url: str
    search: Callable[[str, str], str]          # (keywords, location) -> URL
    job_href: str                              # regex that identifies a job link
    auth_cookies: Tuple[str, ...] = ()         # any one present => logged in
    domains: Tuple[str, ...] = ()              # for clearing cookies on disconnect
    login_required: bool = True                # False: public search works without login
    note: str = ""


# Indeed uses a country subdomain
_INDEED_HOSTS = {
    "Turkey": "tr.indeed.com", "United Kingdom": "uk.indeed.com", "Germany": "de.indeed.com",
    "France": "fr.indeed.com", "Canada": "ca.indeed.com", "Australia": "au.indeed.com",
    "India": "in.indeed.com", "United Arab Emirates": "ae.indeed.com", "Saudi Arabia": "sa.indeed.com",
    "Netherlands": "nl.indeed.com", "Spain": "es.indeed.com", "Italy": "it.indeed.com",
    "Egypt": "eg.indeed.com", "Pakistan": "pk.indeed.com", "Singapore": "sg.indeed.com",
}


def _indeed(kw: str, loc: str) -> str:
    host = _INDEED_HOSTS.get(country_of(loc) or "", "www.indeed.com")
    return f"https://{host}/jobs?q={quote_plus(kw)}&l={quote_plus(loc)}&sort=date"


SITES: List[SiteDef] = [
    # --- Global ---
    SiteDef("linkedin", "LinkedIn", "Global", "https://www.linkedin.com/login",
            lambda kw, loc: f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(kw)}"
                            f"&location={quote_plus(loc)}&sortBy=DD",
            r"linkedin\.com/(comm/)?jobs/view/", ("li_at",), ("linkedin.com",),
            note="Strict about automation: low volume only."),
    SiteDef("indeed", "Indeed", "Global", "https://secure.indeed.com/auth", _indeed,
            r"indeed\.com/(viewjob|rc/clk|pagead/clk)|indeed\.com/.*[?&]jk=", ("CTK", "SHARED_INDEED_CSRF_TOKEN"),
            ("indeed.com",), login_required=False),
    SiteDef("glassdoor", "Glassdoor", "Global", "https://www.glassdoor.com/profile/login_input.htm",
            lambda kw, loc: f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={quote_plus(kw)}"
                            f"&locKeyword={quote_plus(loc)}",
            r"glassdoor\.[a-z.]+/(job-listing|partner/jobListing)", (), ("glassdoor.com",)),
    SiteDef("ziprecruiter", "ZipRecruiter", "Global", "https://www.ziprecruiter.com/authn/login",
            lambda kw, loc: f"https://www.ziprecruiter.com/jobs-search?search={quote_plus(kw)}"
                            f"&location={quote_plus(loc)}",
            r"ziprecruiter\.com/(c|jobs|k)/", (), ("ziprecruiter.com",), login_required=False),
    SiteDef("monster", "Monster", "Global", "https://www.monster.com/profile/login",
            lambda kw, loc: f"https://www.monster.com/jobs/search?q={quote_plus(kw)}&where={quote_plus(loc)}",
            r"monster\.com/job-openings/", (), ("monster.com",), login_required=False),

    # --- Freelance ---
    SiteDef("upwork", "Upwork", "Freelance", "https://www.upwork.com/ab/account-security/login",
            lambda kw, loc: f"https://www.upwork.com/nx/search/jobs/?q={quote_plus(kw)}&sort=recency",
            r"upwork\.com/(jobs/[^/?#]*(~|%7E)0|freelance-jobs/apply/)", ("master_access_token", "oauth2_global_js_token"),
            ("upwork.com",), note="Strict about automation: low volume only."),
    SiteDef("peopleperhour", "PeoplePerHour", "Freelance", "https://www.peopleperhour.com/site/login",
            lambda kw, loc: f"https://www.peopleperhour.com/freelance-jobs?q={quote_plus(kw)}",
            r"peopleperhour\.com/freelance-jobs/.+\d{5,}", (), ("peopleperhour.com",), login_required=False),
    SiteDef("bionluk", "Bionluk", "Freelance", "https://bionluk.com/giris",
            lambda kw, loc: f"https://bionluk.com/is-ilanlari?q={quote_plus(kw)}",
            r"bionluk\.com/(is-ilani|is-ilanlari/|alici-talepleri/)", (), ("bionluk.com",),
            note="Turkish freelance marketplace."),

    # --- Turkey ---
    SiteDef("kariyer", "Kariyer.net", "Turkey", "https://www.kariyer.net/uye-girisi",
            lambda kw, loc: f"https://www.kariyer.net/is-ilanlari?kw={quote_plus(kw)}"
                            + (f"&cities={quote_plus(loc.split(',')[0])}" if loc and normalize(loc).startswith(
                                ("ist", "ank", "izm")) else ""),
            r"kariyer\.net/is-ilani/", (), ("kariyer.net",), login_required=False),
    SiteDef("yenibiris", "Yenibiris", "Turkey", "https://www.yenibiris.com/uyegirisi",
            lambda kw, loc: f"https://www.yenibiris.com/is-ilanlari?q={quote_plus(kw)}",
            r"yenibiris\.com/is-ilani/", (), ("yenibiris.com",), login_required=False),
    SiteDef("secretcv", "SecretCV", "Turkey", "https://www.secretcv.com/giris",
            lambda kw, loc: f"https://www.secretcv.com/is-ilanlari?q={quote_plus(kw)}",
            r"secretcv\.com/(is-ilani|ilan)/", (), ("secretcv.com",), login_required=False),

    # --- Middle East / Africa ---
    SiteDef("bayt", "Bayt", "Middle East", "https://www.bayt.com/en/login/",
            lambda kw, loc: f"https://www.bayt.com/en/international/jobs/{_slug(kw)}-jobs/",
            r"bayt\.com/en/[a-z-]+/jobs/[^/]+-\d+", (), ("bayt.com",), login_required=False),
    SiteDef("naukrigulf", "NaukriGulf", "Middle East", "https://www.naukrigulf.com/login",
            lambda kw, loc: f"https://www.naukrigulf.com/{_slug(kw)}-jobs",
            r"naukrigulf\.com/.*-jobs-", (), ("naukrigulf.com",), login_required=False),
    SiteDef("wuzzuf", "Wuzzuf", "Middle East", "https://wuzzuf.net/login",
            lambda kw, loc: f"https://wuzzuf.net/search/jobs/?q={quote_plus(kw)}",
            r"wuzzuf\.net/jobs/p/", (), ("wuzzuf.net",), login_required=False),

    # --- Europe ---
    SiteDef("xing", "XING", "Europe", "https://login.xing.com/",
            lambda kw, loc: f"https://www.xing.com/jobs/search?keywords={quote_plus(kw)}&location={quote_plus(loc)}",
            r"xing\.com/jobs/[^/]+-\d+", (), ("xing.com",)),
    SiteDef("stepstone", "StepStone", "Europe", "https://www.stepstone.de/login",
            lambda kw, loc: f"https://www.stepstone.de/jobs/{_slug(kw)}/in-{_slug(loc) or 'deutschland'}",
            r"stepstone\.de/(stellenangebote|jobs)--", (), ("stepstone.de",), login_required=False),
    SiteDef("reed", "Reed (UK)", "Europe", "https://www.reed.co.uk/account/signin",
            lambda kw, loc: f"https://www.reed.co.uk/jobs/{_slug(kw)}-jobs" + (f"-in-{_slug(loc)}" if loc else ""),
            r"reed\.co\.uk/jobs/[^/]+/\d+", (), ("reed.co.uk",), login_required=False),
    SiteDef("totaljobs", "Totaljobs (UK)", "Europe", "https://www.totaljobs.com/account/signin",
            lambda kw, loc: f"https://www.totaljobs.com/jobs/{_slug(kw)}" + (f"/in-{_slug(loc)}" if loc else ""),
            r"totaljobs\.com/job/", (), ("totaljobs.com",), login_required=False),

    # --- Asia-Pacific ---
    SiteDef("naukri", "Naukri (India)", "Asia-Pacific", "https://www.naukri.com/nlogin/login",
            lambda kw, loc: f"https://www.naukri.com/{_slug(kw)}-jobs" + (f"-in-{_slug(loc)}" if loc else ""),
            r"naukri\.com/job-listings-", (), ("naukri.com",), login_required=False),
    SiteDef("seek", "Seek (AU/NZ)", "Asia-Pacific", "https://www.seek.com.au/oauth/login",
            lambda kw, loc: f"https://www.seek.com.au/{_slug(kw)}-jobs" + (f"/in-{_slug(loc)}" if loc else ""),
            r"seek\.com\.au/job/\d+", (), ("seek.com.au",), login_required=False),
    SiteDef("jobstreet", "JobStreet (SEA)", "Asia-Pacific", "https://www.jobstreet.com/",
            lambda kw, loc: f"https://www.jobstreet.com.my/{_slug(kw)}-jobs",
            r"jobstreet\.[a-z.]+/(job|jobs)/\d+", (), ("jobstreet.com",), login_required=False),
]

BY_KEY: Dict[str, SiteDef] = {s.key: s for s in SITES}
REGIONS = ["Global", "Freelance", "Turkey", "Middle East", "Europe", "Asia-Pacific"]
