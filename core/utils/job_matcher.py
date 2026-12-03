#!/usr/bin/env python3
"""Explainable job-to-profile match scoring (0-100). No AI calls, no cost, instant.

score = role fit (55) + skills (20) + location (15) + freshness (10) - seniority/avoid penalties
Every point comes with a human-readable reason, so the inbox can say *why* a job ranks high.
The profile starts from the user's role catalog and is editable (data/match_profile.json).
"""

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from core.scrapers.api_sources import _location_terms
from core.utils.location_data import normalize
from core.utils.role_catalog import ROLE_GROUPS, TURKISH

PROFILE_FILE = Path("data/match_profile.json")

# Words that appear in many titles and say little about fit
GENERIC = {"developer", "engineer", "specialist", "manager", "assistant", "consultant", "analyst", "senior",
           "junior", "lead", "officer", "coordinator", "executive", "and", "the", "of", "for", "in", "at", "to",
           "a", "an", "or", "with", "software", "digital", "technical", "project"}

# Concrete skills/tools searched in the description. Extended with the user's profile skills.
SKILLS = [
    "react", "next.js", "nextjs", "node.js", "nodejs", "express", "mongodb", "mern", "typescript", "javascript",
    "python", "django", "flask", "fastapi", "php", "wordpress", "woocommerce", "shopify", "opencart", "webflow",
    "react native", "expo", "tailwind", "graphql", "rest api", "api", "docker", "aws", "git", "sql", "postgresql",
    "selenium", "playwright", "puppeteer", "scraping", "automation", "n8n", "zapier", "make.com", "openai", "llm",
    "langchain", "chatbot", "ai agent", "prompt engineering", "rag",
    "seo", "technical seo", "google ads", "meta ads", "ppc", "ga4", "google analytics", "search console",
    "tag manager", "gtm", "conversion", "cro", "hubspot", "email marketing", "social media", "content marketing",
    "autocad", "revit", "bim", "etabs", "sap2000", "tekla", "primavera", "ms project", "concrete", "structural",
    "seismic", "earthquake", "quantity surveying", "site supervision", "quality control", "dynamo",
    "turkish", "urdu", "arabic", "german", "translation", "localization", "interpreter",
]

AVOID_DEFAULT = ["director", "vice president", "vp of", "head of", "chief", "principal", "staff engineer",
                 "distinguished", "10+ years", "12+ years", "15+ years", "phd required"]


@dataclass
class MatchProfile:
    fields: List[str] = field(default_factory=lambda: list(ROLE_GROUPS))
    locations: List[str] = field(default_factory=lambda: ["Turkey", "Remote"])
    avoid: List[str] = field(default_factory=lambda: list(AVOID_DEFAULT))
    extra_skills: List[str] = field(default_factory=list)
    min_score: int = 45
    max_age_days: int = 45

    @classmethod
    def load(cls, path: Path = PROFILE_FILE) -> "MatchProfile":
        try:
            raw = json.loads(Path(path).read_text())
            known = {k: v for k, v in raw.items() if k in cls.__dataclass_fields__}
            return cls(**known)
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self, path: Path = PROFILE_FILE):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False))
        tmp.replace(path)


@dataclass
class MatchResult:
    score: int
    reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    role: str = ""

    @property
    def tier(self) -> str:
        return "strong" if self.score >= 70 else "good" if self.score >= 50 else "weak"


# -------------------------------------------------------------------- helpers

def _tokens(text: str) -> List[str]:
    return [t for t in re.split(r"[^a-z0-9+#.]+", normalize(text)) if len(t) > 1]


def _company(job: Dict) -> str:
    c = job.get("company", {})
    return c.get("name", "") if isinstance(c, dict) else str(c or "")


def _location_text(job: Dict) -> str:
    loc = job.get("location", {})
    if isinstance(loc, dict):
        return loc.get("city") or ("Remote" if loc.get("is_remote") else "")
    return str(loc or "")


def _is_remote(job: Dict) -> bool:
    loc = job.get("location", {})
    if isinstance(loc, dict) and loc.get("is_remote"):
        return True
    return "remote" in normalize(f"{_location_text(job)} {job.get('title', '')}")


def _age_days(job: Dict) -> Optional[float]:
    posted = job.get("posted_date")
    if not posted:
        return None
    if not isinstance(posted, datetime):
        try:
            posted = datetime.fromisoformat(str(posted)[:19])
        except ValueError:
            return None
    return max(0.0, (datetime.now() - posted.replace(tzinfo=None)).total_seconds() / 86400)


class Matcher:
    """Pre-computes role/skill indexes once; scoring one job is then cheap."""

    def __init__(self, profile: Optional[MatchProfile] = None, user_skills: Optional[List[str]] = None):
        self.profile = profile or MatchProfile()
        self.roles: List[Tuple[str, List[str], float]] = []   # (display role, tokens, total weight)
        aliases = {normalize(k): v for k, v in TURKISH.items()}
        for group in self.profile.fields:
            for role in ROLE_GROUPS.get(group, []):
                for label in {role, TURKISH.get(role, "")}:
                    if not label:
                        continue
                    toks = _tokens(label)
                    if toks:
                        self.roles.append((role, toks, sum(self._w(t) for t in toks)))
        skills = {normalize(s) for s in SKILLS} | {normalize(s) for s in (user_skills or [])} \
            | {normalize(s) for s in self.profile.extra_skills}
        self.skills = sorted(s for s in skills if s)
        self._avoid = [normalize(a) for a in self.profile.avoid if a.strip()]

    @staticmethod
    def _w(token: str) -> float:
        return 0.35 if token in GENERIC else 1.0

    # ---- components
    def _role_fit(self, title: str) -> Tuple[float, str]:
        title_toks = set(_tokens(title))
        norm_title = normalize(title)
        best, best_role = 0.0, ""
        for role, toks, total in self.roles:
            matched = sum(self._w(t) for t in toks if t in title_toks)
            fit = matched / total if total else 0.0
            if normalize(role) in norm_title:        # the exact role name appears in the title
                fit = max(fit, 1.0)
            # all distinctive tokens must be present, otherwise it's only a generic-word overlap
            distinct = [t for t in toks if t not in GENERIC]
            if not distinct:
                # roles made only of generic words ("Software Engineer") count only when the exact phrase appears
                fit = 1.0 if normalize(role) in norm_title else min(fit, 0.3)
            elif not all(t in title_toks for t in distinct):
                fit *= 0.55
            if fit > best:
                best, best_role = fit, role
        return best, best_role

    def _skill_hits(self, job: Dict) -> List[str]:
        text = " " + normalize(" ".join([job.get("title", ""), str(job.get("description", ""))[:2500],
                                         " ".join(map(str, (job.get("extra_data") or {}).get("tags", [])))])) + " "
        hits = []
        for skill in self.skills:
            if re.search(rf"(?<![a-z0-9]){re.escape(skill)}(?![a-z0-9])", text):
                hits.append(skill)
        return hits

    # ---- main
    def score(self, job: Dict) -> MatchResult:
        reasons: List[str] = []
        warnings: List[str] = []
        title = job.get("title", "")

        fit, role = self._role_fit(title)
        role_pts = round(fit * 55)
        if fit >= 0.99:
            reasons.append(f"Title matches your role: {role}")
        elif fit >= 0.5:
            reasons.append(f"Close to your role: {role}")
        elif fit >= 0.25:
            reasons.append(f"Loosely related to: {role}")

        hits = self._skill_hits(job)
        skill_pts = round(min(len(hits), 5) / 5 * 20)
        if hits:
            reasons.append("Skills mentioned: " + ", ".join(hits[:6]))

        loc_pts = 0
        loc_text = _location_text(job)
        wants_remote = any(normalize(l).startswith("remote") for l in self.profile.locations)
        place_wishes = [l for l in self.profile.locations if not normalize(l).startswith("remote")]
        loc_norm = normalize(loc_text)
        if place_wishes and any(term in loc_norm for wish in place_wishes for term in _location_terms(wish)):
            loc_pts = 15
            reasons.append(f"Location fits: {loc_text}")
        elif _is_remote(job):
            loc_pts = 12 if wants_remote else 5
            reasons.append("Remote" + (" (you accept remote)" if wants_remote else ""))
        elif not place_wishes and not wants_remote:
            loc_pts = 8

        age = _age_days(job)
        if age is None:
            fresh_pts = 4
        elif age <= 3:
            fresh_pts, _ = 10, reasons.append("Posted in the last 3 days")
        elif age <= 7:
            fresh_pts = 7
            reasons.append("Posted this week")
        elif age <= 14:
            fresh_pts = 4
        elif age <= 30:
            fresh_pts = 2
        else:
            fresh_pts = 0
            warnings.append(f"Posted {int(age)} days ago")

        penalty = 0
        blob = normalize(title + " " + str(job.get("description", ""))[:600])
        for word in self._avoid:
            if word and word in blob:
                penalty = 25
                warnings.append(f"Senior/level mismatch: “{word}”")
                break

        total = max(0, min(100, role_pts + skill_pts + loc_pts + fresh_pts - penalty))
        # A weak title match shouldn't be rescued by skills/location alone
        if fit < 0.25:
            total = min(total, 45)
        return MatchResult(score=total, reasons=reasons, warnings=warnings, role=role)
