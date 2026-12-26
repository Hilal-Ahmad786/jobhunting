"""Free, public project feeds. Each fetcher returns normalised lead dicts and never raises:
failures are returned as an error string so one broken feed cannot stop a run.

Normalised lead: source, ext_id, title, description, url, budget_min, budget_max, currency, budget_type
('fixed'|'hourly'), country, bids, posted_ts (epoch seconds), tags.
"""
import html
import re
import time
import xml.etree.ElementTree as ET
from typing import Callable, Dict, List, Optional, Tuple

import requests

UA = "Mozilla/5.0 (compatible; personal-lead-finder; low-volume)"
TIMEOUT = 20
# Freelancer.com searches, one per service line. Polite: ~1 request/second.
FREELANCER_QUERIES = ["website development", "wordpress", "shopify", "woocommerce", "ecommerce website", "react",
                      "next.js", "seo", "google ads", "chatbot", "whatsapp bot", "automation", "n8n", "ai agent",
                      "python script", "web scraping", "api integration", "mobile app"]

Result = Tuple[List[Dict], Optional[str]]
_CONTRACT = r"\b(freelanc\w*|contractor|independent contractor|contract (role|position|basis|work|project)|project[- ]based|short[- ]term contract)\b"


def _strip(text: str, limit: int = 4000) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def _get(url: str, **kw):
    return requests.get(url, headers={"User-Agent": UA, "Accept": "application/json, */*"}, timeout=TIMEOUT, **kw)


def freelancer_com(queries: Optional[List[str]] = None, per_query: int = 25, pause: float = 1.0) -> Result:
    leads: Dict[str, Dict] = {}
    errors: List[str] = []
    for q in queries or FREELANCER_QUERIES:
        try:
            r = _get("https://www.freelancer.com/api/projects/0.1/projects/active/", params={
                "query": q, "limit": per_query, "sort_field": "submitdate", "full_description": "true",
                "job_details": "true", "user_details": "true", "location_details": "true", "bid_stats": "true",
                "compact": "false"})
            r.raise_for_status()
            projects = r.json().get("result", {}).get("projects", [])
        except (requests.RequestException, ValueError) as exc:
            errors.append(f"{q}: {type(exc).__name__}")
            continue
        for p in projects:
            pid = str(p.get("id"))
            if pid in leads or p.get("status") not in (None, "active"):
                continue
            budget = p.get("budget") or {}
            cur = (p.get("currency") or {}).get("code", "USD")
            owner = (p.get("owner_info") or p.get("owner") or {})
            country = ((owner.get("location") or {}).get("country") or {}).get("name") or \
                ((p.get("location") or {}).get("country") or {}).get("name") or ""
            bid_stats = p.get("bid_stats") or {}
            leads[pid] = {
                "source": "Freelancer.com", "ext_id": pid, "title": p.get("title") or "",
                "description": _strip(p.get("description")),
                "url": f"https://www.freelancer.com/projects/{p.get('seo_url')}" if p.get("seo_url") else
                       f"https://www.freelancer.com/projects/{pid}",
                "budget_min": budget.get("minimum"), "budget_max": budget.get("maximum"), "currency": cur,
                "budget_type": "hourly" if p.get("type") == "hourly" else "fixed", "country": country,
                "bids": bid_stats.get("bid_count"), "posted_ts": p.get("time_submitted") or p.get("submitdate"),
                "tags": ", ".join(j.get("name", "") for j in p.get("jobs", []) if isinstance(j, dict)),
            }
        time.sleep(pause)
    return list(leads.values()), (("partial: " + "; ".join(errors[:3])) if errors else None)


def remoteok(contract_only: bool = True) -> Result:
    try:
        r = _get("https://remoteok.com/api")
        r.raise_for_status()
        rows = [x for x in r.json() if isinstance(x, dict) and x.get("id")]
    except (requests.RequestException, ValueError) as exc:
        return [], f"RemoteOK: {type(exc).__name__}"
    out = []
    for x in rows:
        blob = (" ".join(x.get("tags") or []) + " " + (x.get("position") or "")).lower()
        if contract_only and not re.search(_CONTRACT, blob + " " + (x.get("description") or "")[:600].lower()):
            continue
        out.append({"source": "RemoteOK", "ext_id": str(x["id"]), "title": f"{x.get('position', '')} ({x.get('company', '')})",
                    "description": _strip(x.get("description")), "url": x.get("url") or x.get("apply_url"),
                    "budget_min": x.get("salary_min") or None, "budget_max": x.get("salary_max") or None,
                    "currency": "USD", "budget_type": "fixed", "country": "", "bids": None,
                    "posted_ts": x.get("epoch"), "tags": ", ".join(x.get("tags") or [])})
    return out, None


def weworkremotely(contract_only: bool = True) -> Result:
    out: List[Dict] = []
    err = None
    for feed in ("remote-programming-jobs", "remote-full-stack-programming-jobs", "remote-devops-sysadmin-jobs",
                 "remote-design-jobs", "remote-sales-and-marketing-jobs"):
        try:
            r = _get(f"https://weworkremotely.com/categories/{feed}.rss")
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except (requests.RequestException, ET.ParseError) as exc:
            err = f"WWR {feed}: {type(exc).__name__}"
            continue
        for item in root.iter("item"):
            title = item.findtext("title") or ""
            desc = _strip(item.findtext("description"))
            if contract_only and not re.search(_CONTRACT, (title + " " + desc[:800]).lower()):
                continue
            try:
                ts = time.mktime(time.strptime((item.findtext("pubDate") or "")[:25], "%a, %d %b %Y %H:%M:%S"))
            except ValueError:
                ts = None
            link = item.findtext("link") or ""
            out.append({"source": "WeWorkRemotely", "ext_id": link, "title": title, "description": desc, "url": link,
                        "budget_min": None, "budget_max": None, "currency": "USD", "budget_type": "fixed",
                        "country": item.findtext("region") or "", "bids": None, "posted_ts": ts, "tags": ""})
    return out, err


def hackernews_freelance() -> Result:
    """Latest monthly 'Ask HN: Who is hiring?' thread; keeps comments that offer contract / freelance work.
    (The dedicated 'Freelancer? Seeking freelancer?' thread is no longer posted.)"""
    try:
        s = _get("https://hn.algolia.com/api/v1/search_by_date", params={
            "tags": "story,author_whoishiring", "hitsPerPage": 6})
        s.raise_for_status()
        hits = [h for h in s.json().get("hits", []) if "who is hiring" in (h.get("title") or "").lower()]
        if not hits:
            return [], None
        thread = max(hits, key=lambda h: h.get("created_at", ""))
        t = _get(f"https://hn.algolia.com/api/v1/items/{thread['objectID']}")
        t.raise_for_status()
        kids = t.json().get("children", [])
    except (requests.RequestException, ValueError, KeyError) as exc:
        return [], f"HN: {type(exc).__name__}"
    out = []
    for c in kids:
        text = _strip(c.get("text"), 3000)
        if not re.search(r"\b(freelanc\w*|contractor|contract (role|position|basis|work|project)|project[- ]based)\b", text[:700], re.I):
            continue
        try:
            ts = time.mktime(time.strptime((c.get("created_at") or "")[:19], "%Y-%m-%dT%H:%M:%S"))
        except ValueError:
            ts = None
        out.append({"source": "HN Hiring", "ext_id": str(c.get("id")), "title": text[:90],
                    "description": text, "url": f"https://news.ycombinator.com/item?id={c.get('id')}",
                    "budget_min": None, "budget_max": None, "currency": "USD", "budget_type": "fixed",
                    "country": "", "bids": None, "posted_ts": ts, "tags": ""})
    return out, None


def ted() -> Result:
    from core.projects.tenders import ted_tenders
    return ted_tenders()


def worldbank() -> Result:
    from core.projects.tenders import worldbank_tenders
    return worldbank_tenders()


def alert_emails() -> Result:
    from core.projects.email_alerts import alert_emails as _alerts
    return _alerts()


FEEDS: Dict[str, Callable[[], Result]] = {
    "freelancer": freelancer_com, "remoteok": remoteok, "wwr": weworkremotely, "hn": hackernews_freelance,
    "ted": ted, "worldbank": worldbank, "alerts": alert_emails}
