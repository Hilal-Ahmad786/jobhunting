"""Collapse the same posting seen on several boards into one row that remembers every link."""
from typing import Dict, List

from core.utils.blocklist import PROTECTED, company_name
from core.utils.links import is_jooble
from core.utils.location_data import normalize


def _city(job: Dict) -> str:
    loc = job.get("location", {})
    text = (loc.get("city") or "") if isinstance(loc, dict) else str(loc or "")
    return normalize(text.split(",")[0])


def dup_key(job: Dict):
    """None when the job can't be matched safely (unknown/anonymous employer)."""
    company = normalize(company_name(job))
    if company in PROTECTED:
        return None
    return (normalize(job.get("title", "")), company, _city(job))


def _rank(job: Dict):
    url = job.get("url") or ""
    return (0 if is_jooble(url) else 1, 1 if job.get("description") else 0, len(str(job.get("description") or "")))


def dedupe(jobs: List[Dict]) -> List[Dict]:
    """Returns one entry per distinct posting, first-seen order. A merged entry is a copy whose
    extra_data holds `also_on` ([{source,url}]) and `all_urls`; the originals are never modified."""
    groups: Dict[object, List[Dict]] = {}
    order: List[object] = []
    for index, job in enumerate(jobs):
        key = dup_key(job) or ("__single__", index)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(job)
    out = []
    for key in order:
        members = groups[key]
        if len(members) == 1:
            out.append(members[0])
            continue
        best = max(members, key=_rank)
        merged = dict(best)
        extra = dict(best.get("extra_data") or {})
        extra["all_urls"] = list(dict.fromkeys(m.get("url") for m in members if m.get("url")))
        extra["also_on"] = [{"source": m.get("source", ""), "url": m.get("url", "")}
                            for m in members if m is not best and m.get("url") != best.get("url")]
        merged["extra_data"] = extra
        out.append(merged)
    return out


def all_urls(job: Dict) -> List[str]:
    return list((job.get("extra_data") or {}).get("all_urls") or ([job["url"]] if job.get("url") else []))
