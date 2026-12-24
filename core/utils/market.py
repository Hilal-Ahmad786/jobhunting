"""Market view built from the jobs you have collected: openings, salaries, skills, cities, trend.

Salaries are never mixed across currencies or pay periods, and every figure shows its sample size - most
postings carry no salary, so a few data points must not look like "the market".
"""
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from statistics import median
from typing import Dict, List, Optional

from core.utils.blocklist import company_name
from core.utils.job_matcher import SKILLS, Matcher, _age_days
from core.utils.location_data import normalize


def _city(job: Dict) -> str:
    loc = job.get("location", {})
    if isinstance(loc, dict):
        return (loc.get("city") or ("Remote" if loc.get("is_remote") else "")).split(",")[0].strip() or "Unknown"
    return str(loc or "Unknown").split(",")[0].strip() or "Unknown"


def salary_groups(jobs: List[Dict]) -> List[Dict]:
    groups = defaultdict(list)
    for job in jobs:
        s = job.get("salary")
        if isinstance(s, dict) and (s.get("min_amount") or s.get("max_amount")):
            lo, hi = s.get("min_amount"), s.get("max_amount")
            mid = (lo + hi) / 2 if lo and hi else (lo or hi)
            groups[(s.get("currency", "?"), s.get("period", "year"))].append(mid)
    return [{"currency": cur, "period": per, "n": len(v), "median": round(median(v)),
             "low": round(min(v)), "high": round(max(v))}
            for (cur, per), v in sorted(groups.items(), key=lambda kv: -len(kv[1]))]


def weekly_openings(jobs: List[Dict], weeks: int = 8, now: Optional[datetime] = None) -> List[Dict]:
    """Jobs by week of posting (undated jobs are counted separately, not guessed)."""
    now = now or datetime.now()
    buckets = Counter()
    undated = 0
    for job in jobs:
        age = _age_days(job)
        if age is None:
            undated += 1
        elif age < weeks * 7:
            buckets[int(age // 7)] += 1
    out = []
    for w in range(weeks - 1, -1, -1):
        start = (now - timedelta(days=(w + 1) * 7)).date()
        out.append({"week": f"{start:%d %b}", "count": buckets.get(w, 0)})
    out.append({"week": "undated", "count": undated})
    return out


def snapshot(jobs: List[Dict], matcher: Optional[Matcher] = None) -> Dict:
    matcher = matcher or Matcher()
    roles, cities, sources, companies, skills = Counter(), Counter(), Counter(), Counter(), Counter()
    for job in jobs:
        fit, role = matcher._role_fit(job.get("title", ""))
        if fit >= 0.5 and role:
            roles[role] += 1
        cities[_city(job)] += 1
        sources[job.get("source") or "Unknown"] += 1
        name = company_name(job)
        if normalize(name) not in ("", "unknown", "upwork client"):
            companies[name] += 1
        skills.update(matcher._skill_hits(job))
    return {"total": len(jobs), "roles": roles.most_common(20), "cities": cities.most_common(15),
            "sources": sources.most_common(), "companies": companies.most_common(15),
            "skills": skills.most_common(20), "salaries": salary_groups(jobs),
            "with_salary": sum(g["n"] for g in salary_groups(jobs)), "weekly": weekly_openings(jobs)}
