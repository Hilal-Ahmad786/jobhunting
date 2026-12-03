#!/usr/bin/env python3
"""The auto-search plan: which keywords the Chrome extension searches, where, and when.

The app owns the plan (edit it in Tools -> Auto-search plan); the extension only executes it.
The extension asks for ready-made URLs, so site-specific URL building and Turkish/English keyword
handling stay in Python (one place, tested).
"""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List

from core.browser.sites import BY_KEY
from core.utils.role_catalog import english_for, turkish_for

PLAN_FILE = Path("data/autosearch.json")

# Sites the extension is allowed to open by itself, with the risk note shown in the dialog.
AUTO_SITES = {
    "kariyer": {"name": "Kariyer.net", "default_on": True, "default_cap": 12, "turkish": True,
                "risk": "Lower risk at a few visits a day."},
    "linkedin": {"name": "LinkedIn", "default_on": False, "default_cap": 4, "turkish": False,
                 "risk": "LinkedIn prohibits automation - can restrict your account. Keep the cap small, or use email alerts."},
    "upwork": {"name": "Upwork", "default_on": False, "default_cap": 3, "turkish": False,
               "risk": "Upwork prohibits automation - can restrict your account. Keep the cap small, or use email alerts."},
}
TURKISH_BOARDS = {"kariyer", "yenibiris", "secretcv", "bionluk"}
DEFAULT_KEYWORDS = ["Civil Engineer", "Site Engineer", "Frontend Developer", "Full Stack Developer",
                    "SEO Specialist", "Technical SEO Specialist"]


@dataclass
class AutoSearchPlan:
    enabled: bool = False
    times: List[str] = field(default_factory=lambda: ["09:00", "18:00"])
    keywords: List[str] = field(default_factory=lambda: list(DEFAULT_KEYWORDS))
    places: List[str] = field(default_factory=lambda: ["Istanbul, Turkey"])
    sites: Dict[str, Dict] = field(default_factory=lambda: {
        key: {"enabled": meta["default_on"], "max_loads_per_day": meta["default_cap"]}
        for key, meta in AUTO_SITES.items()})
    max_keywords_per_run: int = 6

    @classmethod
    def load(cls, path: Path = PLAN_FILE) -> "AutoSearchPlan":
        plan = cls()
        try:
            raw = json.loads(Path(path).read_text())
            for key in ("enabled", "times", "keywords", "places", "max_keywords_per_run"):
                if key in raw:
                    setattr(plan, key, raw[key])
            for key, cfg in (raw.get("sites") or {}).items():
                if key in AUTO_SITES and isinstance(cfg, dict):
                    plan.sites[key] = {**plan.sites.get(key, {}), **cfg}
        except (OSError, ValueError, TypeError):
            pass
        plan.times = [t for t in (plan.times or []) if _valid_time(t)] or ["09:00"]
        return plan

    def save(self, path: Path = PLAN_FILE):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False))
        tmp.replace(path)

    # ---------------------------------------------------------------- for the extension
    def keyword_for(self, site_key: str, keyword: str) -> str:
        """Turkish boards get Turkish titles, everything else English (when we know the equivalent)."""
        if site_key in TURKISH_BOARDS:
            return turkish_for(keyword) or keyword
        return english_for(keyword) or keyword

    def for_extension(self) -> Dict:
        place = (self.places[0] if self.places else "")
        visits = []
        for key, cfg in self.sites.items():
            site = BY_KEY.get(key)
            if not (cfg.get("enabled") and site and key in AUTO_SITES):
                continue
            for kw in self.keywords[: max(1, int(self.max_keywords_per_run))]:
                term = self.keyword_for(key, kw)
                visits.append({"site": key, "name": site.name, "keyword": kw, "term": term,
                               "url": site.search(term, place), "domains": list(site.domains)})
        return {
            "enabled": bool(self.enabled),
            "times": list(self.times),
            "caps": {k: int(c.get("max_loads_per_day", 4)) for k, c in self.sites.items() if c.get("enabled")},
            "visits": visits,
            "gap_seconds": [45, 120],       # polite spacing between page loads
        }


def _valid_time(value) -> bool:
    try:
        hh, mm = str(value).split(":")
        return 0 <= int(hh) < 24 and 0 <= int(mm) < 60
    except (ValueError, TypeError):
        return False
