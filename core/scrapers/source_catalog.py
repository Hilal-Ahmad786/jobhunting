#!/usr/bin/env python3
"""Single source of truth for job sources shown in the UI.

`status` reflects measured behaviour (searched "civil engineer" / "developer"):
  live     returns real jobs with no setup
  key      official API, works after adding a free key (env vars listed)
  limited  works but results are narrow (e.g. remote-only boards ignore location)
  blocked  site blocks automated access; usually returns nothing
  account  runs in YOUR logged-in Chrome profile (Tools > Connect Accounts); read-only
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class SourceInfo:
    id: str                      # must normalize to a registered ScraperManager name
    name: str
    category: str
    status: str                  # live | key | limited | blocked
    note: str = ""
    env_vars: tuple = ()         # required environment variables (key sources)
    key_url: str = ""
    default: bool = False
    site_key: str = ""           # browser-session sources: key in core.browser.sites

    @property
    def configured(self) -> bool:
        return all(os.environ.get(v, "").strip() for v in self.env_vars)

    @property
    def available(self) -> bool:
        if self.status == "account":
            from core.browser.session import is_connected
            return is_connected(self.site_key)
        return self.status != "key" or self.configured


ACCOUNT_CATEGORY = "Your accounts (browser login)"
CATEGORIES = [ACCOUNT_CATEGORY, "Aggregators", "Remote jobs", "Europe", "Freelance & startups",
              "Major boards (often blocked)"]

SOURCES: List[SourceInfo] = [
    SourceInfo("jooble", "Jooble", CATEGORIES[1], "key",
               "Works well for US searches. Weak abroad, and no Turkey results (tested).",
               ("JOOBLE_API_KEY",), "https://jooble.org/api/about", True),
    SourceInfo("adzuna", "Adzuna", CATEGORIES[1], "key",
               "UK, US, DE, FR, NL, AU, CA, IN, ... (no Turkey index).",
               ("ADZUNA_APP_ID", "ADZUNA_APP_KEY"), "https://developer.adzuna.com", True),

    SourceInfo("remotive", "Remotive", CATEGORIES[2], "limited", "Remote only; worldwide roles.", default=True),
    SourceInfo("remoteok", "RemoteOK", CATEGORIES[2], "limited", "Remote only; tech-heavy.", default=True),
    SourceInfo("weworkremotely", "We Work Remotely", CATEGORIES[2], "limited", "Remote only.", default=True),
    SourceInfo("jobicy", "Jobicy", CATEGORIES[2], "limited", "Remote only; salary data often included.", default=True),
    SourceInfo("himalayas", "Himalayas", CATEGORIES[2], "limited", "Remote only; shows country restrictions.", default=True),
    SourceInfo("workingnomads", "Working Nomads", CATEGORIES[2], "limited", "Remote only.", default=True),

    SourceInfo("reliefweb", "ReliefWeb (NGO / UN)", CATEGORIES[1], "key",
               "Humanitarian, NGO and UN jobs, incl. Turkey (Gaziantep, Hatay\u2026). Needs a free approved app name.",
               ("RELIEFWEB_APPNAME",), "https://apidoc.reliefweb.int/#appname", True),
    SourceInfo("arbeitnow", "Arbeitnow", CATEGORIES[3], "live",
               "Germany/Europe incl. visa & relocation-friendly roles.", default=True),

    SourceInfo("freelancer", "Freelancer.com", CATEGORIES[4], "live", "Freelance projects.", default=True),
    SourceInfo("arcdev", "Arc.dev", CATEGORIES[4], "live", "Remote developer roles.", default=True),
    SourceInfo("angellist", "Wellfound (AngelList)", CATEGORIES[4], "blocked", "Startup jobs."),
    SourceInfo("upwork", "Upwork", CATEGORIES[4], "blocked", "Freelance projects."),

    SourceInfo("linkedin", "LinkedIn", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("indeed", "Indeed", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("glassdoor", "Glassdoor", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("dice", "Dice", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("monster", "Monster", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("ziprecruiter", "ZipRecruiter", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("bayt", "Bayt (Middle East)", CATEGORIES[5], "blocked", "Blocks automated access."),
    SourceInfo("stepstone", "StepStone", CATEGORIES[5], "blocked", "No verified live results."),
    SourceInfo("seek", "Seek", CATEGORIES[5], "blocked", "No verified live results."),
    SourceInfo("reed", "Reed", CATEGORIES[5], "blocked", "No verified live results."),
]

def _account_sources() -> List[SourceInfo]:
    from core.browser.sites import SITES
    out = []
    for site in SITES:
        note = f"{site.region}. " + ("Public search; login improves results. " if not site.login_required
                                      else "Needs login. ") + site.note
        out.append(SourceInfo(f"{site.key}_session", site.name, ACCOUNT_CATEGORY, "account",
                              note.strip(), site_key=site.key))
    return out


SOURCES.extend(_account_sources())
BY_ID: Dict[str, SourceInfo] = {s.id: s for s in SOURCES}


def default_selection() -> List[str]:
    return [s.id for s in SOURCES if s.default and s.available]
