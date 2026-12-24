"""Recover title / company / city / work mode / salary from the card text of scraped listing pages.

Kariyer.net cards arrive as "Sponsorlu İlan • Teknik Ofis Mühendisi • DENTAŞ … • İstanbul(Avr.) • İş Yerinde •
bookmark_border • more_vert • Tam zamanlı • update • 7 saat". Everything is in the description, so we can
rebuild the clean fields from it - for new jobs and for rows saved earlier.
"""
import re
from typing import Dict, List, Optional

from core.utils.location_data import PROVINCES, normalize

_PROVINCE_BY_NORM = {normalize(p): p for p in PROVINCES}

_NOISE = re.compile(
    r"^(sponsorlu ilan|bookmark_?\w*|more_(vert|horiz)|electric_bolt\w*|update|favorite_?\w*|location_on|"
    r"h[ıi]zl[ıi] ba[sş]vuru|tam zamanl[ıi]|yar[ıi] zamanl[ıi]|staj|s[öo]zle[sş]meli|"
    r"\d+\s*(saat|g[üu]n|dakika|hafta|ay)|[a-zçğıöşü])$", re.I)
_MODE = {"is yerinde": "onsite", "hibrit": "hybrid", "uzaktan": "remote", "remote": "remote"}
_SALARY = re.compile(r"(\d[\d.,]*)\s*(?:-|–|ile)?\s*(\d[\d.,]*)?\s*(₺|TL|TRY|\$|USD|€|EUR)", re.I)


def _province(line: str) -> Optional[str]:
    base = re.sub(r"\(.*?\)", " ", line)
    first = normalize(re.split(r"[,/(]", base)[0])
    if first in _PROVINCE_BY_NORM:
        return _PROVINCE_BY_NORM[first]
    return None


def parse_card(description: str) -> Dict[str, Optional[str]]:
    """Returns whatever could be recovered: title, company, location_text, mode, salary_text."""
    lines = [l.strip() for l in re.split(r"\s•\s|\n", description or "") if l.strip()]
    out: Dict[str, Optional[str]] = {"title": None, "company": None, "location_text": None,
                                      "mode": None, "salary_text": None}
    kept: List[str] = []
    for line in lines:
        key = normalize(line)
        if key in _MODE:
            out["mode"] = _MODE[key]
        elif _NOISE.match(line) or normalize(line) in ("sponsorlu ilan",):
            continue
        elif m := _SALARY.search(line):
            out["salary_text"] = line
        else:
            kept.append(line)
    for i, line in enumerate(kept):
        province = _province(line)
        if province and i >= 1:
            out["location_text"] = f"{province}, Turkey"
            kept = kept[:i] + kept[i + 1:]
            break
    if kept:
        out["title"] = kept[0]
    if len(kept) > 1:
        out["company"] = kept[1]
    return out


def repair_job(job: Dict) -> bool:
    """Fix a job dict (as saved in the DB) in place from its card text. True when something changed."""
    url = (job.get("url") or "")
    if "kariyer.net" not in url:
        return False
    card = parse_card(job.get("description") or "")
    changed = False
    company = job.get("company")
    current = (company.get("name") if isinstance(company, dict) else company) or ""
    if card["company"] and current != card["company"]:      # the card is the authority on Kariyer.net
        if isinstance(company, dict):
            company["name"] = card["company"]
        else:
            job["company"] = {"name": card["company"]}
        changed = True
    loc = job.get("location")
    if isinstance(loc, dict):
        city = loc.get("city") or ""
        if card["location_text"] and (not city or _province(city) is None):
            loc["city"], loc["country"] = card["location_text"].split(", ")[0], "Turkey"
            changed = True
        if card["mode"] == "remote" and not loc.get("is_remote"):
            loc["is_remote"] = True
            changed = True
        if card["mode"] == "hybrid" and not loc.get("is_hybrid"):
            loc["is_hybrid"] = True
            changed = True
    if card["title"] and (job.get("title") or "") != card["title"] and len(card["title"]) >= 3 \
            and normalize(card["title"]) in normalize(job.get("title") or ""):
        job["title"] = card["title"]
        changed = True
    if card["salary_text"]:
        extra = job.setdefault("extra_data", {}) if isinstance(job.get("extra_data", {}), dict) else {}
        if extra.get("salary_text") != card["salary_text"]:
            extra["salary_text"] = card["salary_text"]
            changed = True
    return changed


def repair_database(db_path: str = "data/job_hunter.db") -> int:
    """One-off/idempotent clean-up of Kariyer.net rows saved before the card parser existed."""
    import json
    import sqlite3
    fixed = 0
    try:
        conn = sqlite3.connect(db_path, timeout=10)
    except sqlite3.Error:
        return 0
    try:
        rows = conn.execute("SELECT id,title,company_name,location_data,description,url,extra_data,company_data "
                            "FROM jobs WHERE url LIKE '%kariyer.net%'").fetchall()
        for rid, title, company, loc, desc, url, extra, company_data in rows:
            try:
                job = {"url": url, "title": title, "description": desc or "",
                       "company": {"name": company}, "location": json.loads(loc or "{}") or {},
                       "extra_data": json.loads(extra or "{}") or {}}
            except ValueError:
                continue
            if not repair_job(job):
                continue
            new_company = job["company"]["name"]
            cd = {}
            try:
                cd = json.loads(company_data or "{}") or {}
            except ValueError:
                pass
            cd["name"] = new_company
            conn.execute("UPDATE jobs SET title=?, company_name=?, location_data=?, extra_data=?, company_data=? "
                         "WHERE id=?", (job["title"], new_company, json.dumps(job["location"], ensure_ascii=False),
                                        json.dumps(job["extra_data"], ensure_ascii=False),
                                        json.dumps(cd, ensure_ascii=False), rid))
            fixed += 1
        conn.commit()
    except sqlite3.Error:
        return fixed
    finally:
        conn.close()
    return fixed
