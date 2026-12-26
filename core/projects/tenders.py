"""Public tender feeds (free, no key): EU TED and World Bank procurement notices.

Each fetcher returns the normalised lead tuple used by core.projects.feeds. These are formal procurement notices,
so most need a registered company, local-language bids or a track record. They are surfaced as leads to review,
never auto-submitted.
"""
import re
import time
from datetime import date, datetime, timedelta
from typing import Dict, List

import requests

from core.projects.feeds import Result, UA, TIMEOUT

# CPV code prefixes -> plain-English tags so the scorer can match tenders written in any EU language
CPV_TAGS = {"72": "it services software development", "722": "software development programming consultancy",
            "72413": "website design web development", "72415": "web hosting", "72212": "software development",
            "72262": "software development", "48": "software package information systems",
            "79340": "advertising marketing", "79341": "advertising marketing campaign", "79342": "marketing services",
            "7231": "data processing", "72514": "it management"}
TED_QUERY = ("(classification-cpv=72* OR classification-cpv=48* OR classification-cpv=79340000 OR classification-cpv=79341000 "
             "OR classification-cpv=79342000) AND notice-type=cn-standard AND publication-date>={since} "
             "AND deadline-receipt-tender-date-lot>={today}")


def _title(value) -> str:
    if isinstance(value, dict):
        return (value.get("eng") or next(iter(value.values()), "") or "")
    return str(value or "")


def _first(value) -> str:
    if isinstance(value, dict):
        for lst in ([value.get("eng")] if value.get("eng") else list(value.values())):
            return lst[0] if isinstance(lst, list) and lst else str(lst or "")
    return value[0] if isinstance(value, list) and value else str(value or "")


def _ts(text: str):
    try:
        return time.mktime(datetime.strptime(str(text)[:10], "%Y-%m-%d").timetuple())
    except ValueError:
        return None


def cpv_tags(codes) -> str:
    words = set()
    for code in codes or []:
        for n in (5, 3, 2):
            words.update(CPV_TAGS.get(str(code)[:n], "").split(" ")) if str(code)[:n] in CPV_TAGS else None
    return ", ".join(sorted(w for w in words if w))


def ted_tenders(days: int = 14, limit: int = 60) -> Result:
    today = date.today()
    query = TED_QUERY.format(since=(today - timedelta(days=days)).strftime("%Y%m%d"), today=today.strftime("%Y%m%d"))
    try:
        r = requests.post("https://api.ted.europa.eu/v3/notices/search", json={
            "query": query, "scope": "ACTIVE", "limit": limit, "page": 1,
            "fields": ["notice-title", "buyer-name", "publication-date", "deadline-receipt-tender-date-lot",
                       "buyer-country", "classification-cpv"]},
            headers={"User-Agent": UA}, timeout=TIMEOUT)
        r.raise_for_status()
        notices = r.json().get("notices", [])
    except (requests.RequestException, ValueError) as exc:
        return [], f"TED: {type(exc).__name__}"
    out: List[Dict] = []
    for n in notices:
        num = n.get("publication-number")
        if not num:
            continue
        codes = n.get("classification-cpv") or []
        deadline = _first(n.get("deadline-receipt-tender-date-lot"))[:10]
        country = _first(n.get("buyer-country"))
        buyer = _first(n.get("buyer-name"))
        title = _title(n.get("notice-title"))
        out.append({"source": "TED tender", "ext_id": num, "title": title[:220],
                    "description": f"EU public tender. Buyer: {buyer}. Country: {country}. Submission deadline: {deadline}. CPV: {', '.join(codes[:6])}.",
                    "url": f"https://ted.europa.eu/en/notice/-/detail/{num}", "budget_min": None, "budget_max": None,
                    "currency": "EUR", "budget_type": "fixed", "country": country, "bids": None,
                    "posted_ts": _ts(n.get("publication-date", "")), "tags": cpv_tags(codes)})
    return out, None


WB_QUERIES = ["website development", "software development", "web portal", "mobile application", "information system",
              "digital platform", "digital marketing", "e-commerce"]
WB_IT = re.compile(r"\b(software|website|web[- ]?(site|portal|based|application)|portal|mobile app\w*|information system|"
                   r"digital|e-?commerce|ict|erp|mis|platform|application development|online system|data ?base)\b", re.I)
WB_TYPES = ("invitation for bids", "request for expression", "request for bids", "request for proposals", "request for quotation")


def worldbank_tenders(rows: int = 15) -> Result:
    out: Dict[str, Dict] = {}
    err = None
    now = time.time()
    for q in WB_QUERIES:
        try:
            r = requests.get("https://search.worldbank.org/api/v2/procnotices", params={
                "format": "json", "qterm": q, "rows": rows, "srt": "submission_date", "order": "desc"},
                headers={"User-Agent": UA}, timeout=TIMEOUT)
            r.raise_for_status()
            notices = r.json().get("procnotices", [])
        except (requests.RequestException, ValueError) as exc:
            err = f"WorldBank {q}: {type(exc).__name__}"
            continue
        for n in notices:
            nid = n.get("id")
            deadline = _ts(n.get("submission_deadline_date", ""))
            if not nid or nid in out or (deadline and deadline < now):
                continue
            if not any(t in str(n.get("notice_type", "")).lower() for t in WB_TYPES):
                continue
            title = n.get("bid_description") or n.get("project_name") or ""
            if not WB_IT.search(title):
                continue
            out[nid] = {"source": "World Bank tender", "ext_id": nid, "title": re.sub(r"\s+", " ", title)[:220],
                        "description": f"World Bank-financed procurement ({n.get('notice_type')}) for {n.get('project_name')}. "
                                       f"Country: {n.get('project_ctry_name')}. Deadline: {str(n.get('submission_deadline_date'))[:10]}.",
                        "url": f"https://projects.worldbank.org/en/projects-operations/procurement-detail/{nid}",
                        "budget_min": None, "budget_max": None, "currency": "USD", "budget_type": "fixed",
                        "country": n.get("project_ctry_name") or "", "bids": None,
                        "posted_ts": _ts(n.get("noticedate", "")) or _ts_dmy(n.get("noticedate", "")), "tags": ""}
    return list(out.values()), err


def _ts_dmy(text: str):
    try:
        return time.mktime(datetime.strptime(str(text), "%d-%b-%Y").timetuple())
    except ValueError:
        return None
