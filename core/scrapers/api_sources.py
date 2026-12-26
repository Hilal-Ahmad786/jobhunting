#!/usr/bin/env python3
"""
API-based job sources (no HTML scraping, so they aren't blocked by bot walls).

Free, no key:    Remotive, Arbeitnow, Jobicy, Himalayas, Working Nomads
Free key needed: Jooble (covers Turkey + 70 countries), Adzuna (16 countries)

Rules for every source here:
- Never fabricate jobs. On any failure return [] and record the error in stats.
- Keys are read from the environment at call time, so Settings changes apply
  without a restart.
"""

import html
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from core.database.models import Company, Currency, Job, JobType, Location, Salary
from core.scrapers.base_scraper import RequestsScraper
from core.utils.location_data import COUNTRIES, country_of, normalize

_TAG_RE = re.compile(r"<[^>]+>")


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def strip_html(text: Any, limit: int = 4000) -> str:
    text = _TAG_RE.sub(" ", str(text or ""))
    return re.sub(r"\s+", " ", html.unescape(text)).strip()[:limit]


def _tokens(text: str) -> List[str]:
    return [t for t in re.split(r"[^a-z0-9+#.]+", normalize(text)) if len(t) > 1]


def keywords_match(keywords: str, *fields: str) -> bool:
    """All keyword tokens must appear somewhere in the given fields."""
    wanted = _tokens(keywords)
    if not wanted:
        return True
    haystack = normalize(" ".join(f for f in fields if f))
    return all(tok in haystack for tok in wanted)


def _location_terms(query_location: str) -> List[str]:
    """Normalized search terms for a query like 'Istanbul, Turkey' (incl. country aliases)."""
    terms: List[str] = []
    for part in [p.strip() for p in (query_location or "").split(",") if p.strip()]:
        key = normalize(part)
        terms.append(key)
        for country, (aliases, _cities) in COUNTRIES.items():
            names = [normalize(country)] + [normalize(a) for a in aliases]
            if key in names:
                terms.extend(n for n in names if len(n) > 2)
    return list(dict.fromkeys(terms))


def location_ok(query_location: str, job_location_text: str, remote: bool = False) -> bool:
    """True if the job can serve the requested location.

    Empty/'remote' queries accept everything. Otherwise the job must mention the
    place, or be open worldwide/anywhere (remote boards).
    """
    q = normalize(query_location)
    if not q or q.startswith("remote"):
        return True
    text = normalize(job_location_text)
    if any(w in text for w in ("worldwide", "anywhere", "global", "world wide")):
        return True
    return any(term in text for term in _location_terms(query_location))


def infer_job_type(*fields: str) -> JobType:
    text = normalize(" ".join(f for f in fields if f))
    if re.search(r"\b(civil|construction|structural|geotechnical|surveyor|quantity surveyor|site engineer|"
                 r"architect|insaat|santiye|metraj|statik|reconstruction|earthquake|seismic)", text):
        return JobType.CIVIL_ENGINEERING
    if re.search(r"\b(seo|sem|ppc|google ads|meta ads|paid (search|social)|digital marketing|performance marketing|"
                 r"growth market|social media|content market|marketing|lead generation|conversion|ga4|analytics)\b", text):
        return JobType.DIGITAL_MARKETING
    if re.search(r"\b(software|developer|devops|backend|frontend|front.end|back.end|full.?stack|mern|react|next\.?js|"
                 r"node\.?js|typescript|javascript|python|wordpress|shopify|data (scientist|engineer|analyst)|"
                 r"machine learning|\bai\b|llm|automation|scraping|programmer|sre|qa engineer|api|mobile app)", text):
        return JobType.IT_PROGRAMMING
    if re.search(r"\b(freelance|contractor)\b", text):
        return JobType.FREELANCE
    return JobType.OTHER


def make_salary(low, high, currency: str = "USD", period: str = "year") -> Optional[Salary]:
    def num(v):
        try:
            v = float(v)
            return v if v > 0 else None
        except (TypeError, ValueError):
            return None

    low, high = num(low), num(high)
    if low is None and high is None:
        return None
    try:
        cur = Currency((currency or "USD").upper())
    except ValueError:
        cur = Currency.USD
    period = {"yearly": "year", "annual": "year", "monthly": "month", "hourly": "hour"}.get(
        str(period).lower(), str(period).lower() or "year")
    return Salary(min_amount=low, max_amount=high, currency=cur, period=period)


def parse_date(value: Any) -> Optional[datetime]:
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)) or str(value).isdigit():
            return datetime.fromtimestamp(int(value))
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone().replace(tzinfo=None) if dt.tzinfo else dt
    except (ValueError, OSError):
        return None


def _listify(value: Any) -> List[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value.strip():
        return [v.strip() for v in value.strip("[]").replace("'", "").split(",") if v.strip()]
    return []


class ApiSourceScraper(RequestsScraper):
    """Shared plumbing for JSON API sources."""

    SOURCE = ""
    requires_key = False

    def setup(self):
        super().setup()
        # APIs don't need the human-like 1-3s delay the HTML scrapers use
        self.rate_limiter.min_delay = 0.1
        self.rate_limiter.max_delay = 0.4
        self.session.headers.update({"Accept": "application/json",
                                     "User-Agent": "Mozilla/5.0 (JobHunterBot personal job search)"})

    def get_job_details(self, job_url: str):
        """Listing data from the API already includes the full description."""
        return None

    def _get_json(self, url: str, **kwargs) -> Optional[Any]:
        response = self.safe_request(url, **kwargs)
        if response is None:
            return None
        try:
            import json
            return json.loads(response.content.decode("utf-8", "replace"))   # feeds often omit charset
        except ValueError as exc:
            self.stats["errors"].append(f"Invalid JSON from {self.SOURCE}: {exc}")
            return None

    def _job(self, *, title, company, description, url, location_text, remote,
             salary=None, posted=None, employment="full_time", tags=None, country=None) -> Job:
        city = None if remote and not location_text else (location_text or None)
        job = Job(
            title=strip_html(title, 200),
            company=Company(name=strip_html(company, 120) or "Unknown"),
            location=Location(city=city, country=country, is_remote=bool(remote)),
            description=strip_html(description),
            url=url,
            source=self.SOURCE,
            job_type=infer_job_type(title, " ".join(tags or [])),
            employment_type=employment,
            salary=salary,
            posted_date=posted,
            extra_data={"source_platform": self.SOURCE.lower(), "tags": tags or [],
                        "location_text": location_text or ""},
        )
        self.stats["jobs_scraped"] += 1
        return job


# ----------------------------------------------------------------------------
# Free, no key
# ----------------------------------------------------------------------------

class RemotiveScraper(ApiSourceScraper):
    SOURCE = "Remotive"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        data = self._get_json("https://remotive.com/api/remote-jobs", params={"search": keywords, "limit": 200})
        jobs: List[Job] = []
        for item in (data or {}).get("jobs", []):
            loc = item.get("candidate_required_location") or "Worldwide"
            if not location_ok(location, loc, remote=True):
                continue
            tags = _listify(item.get("tags"))
            if not keywords_match(keywords, item.get("title", ""), item.get("category", ""), " ".join(tags),
                                  strip_html(item.get("description"), 1500)):
                continue
            salary_text = item.get("salary") or ""
            jobs.append(self._job(
                title=item.get("title"), company=item.get("company_name"),
                description=item.get("description"), url=item.get("url"),
                location_text=f"Remote ({loc})", remote=True, posted=parse_date(item.get("publication_date")),
                employment=str(item.get("job_type") or "full_time").lower(), tags=tags))
            if salary_text:
                jobs[-1].extra_data["salary_text"] = salary_text
            if len(jobs) >= limit:
                break
        return jobs


class ArbeitnowScraper(ApiSourceScraper):
    """Europe-focused (Germany, Netherlands, Austria, ...) incl. relocation/visa-friendly roles."""
    SOURCE = "Arbeitnow"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        jobs: List[Job] = []
        for page in range(1, 6):
            data = self._get_json("https://www.arbeitnow.com/api/job-board-api", params={"page": page})
            items = (data or {}).get("data", [])
            if not items:
                break
            for item in items:
                loc = item.get("location") or ""
                remote = bool(item.get("remote"))
                tags = _listify(item.get("tags"))
                # Arbeitnow remote roles are still Germany/EU-hiring, not worldwide
                if not location_ok(location, f"{loc} Germany", remote):
                    continue
                if not keywords_match(keywords, item.get("title", ""), " ".join(tags),
                                      strip_html(item.get("description"), 1500)):
                    continue
                jobs.append(self._job(
                    title=item.get("title"), company=item.get("company_name"),
                    description=item.get("description"), url=item.get("url"),
                    location_text=loc, remote=remote, country="Germany" if not remote else None,
                    posted=parse_date(item.get("created_at")), tags=tags))
                if len(jobs) >= limit:
                    return jobs
        return jobs


class JobicyScraper(ApiSourceScraper):
    SOURCE = "Jobicy"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        data = self._get_json("https://jobicy.com/api/v2/remote-jobs", params={"count": 50, "tag": keywords})
        jobs: List[Job] = []
        for item in (data or {}).get("jobs", []):
            geo = item.get("jobGeo") or "Anywhere"
            if not location_ok(location, geo, remote=True):
                continue
            jobs.append(self._job(
                title=item.get("jobTitle"), company=item.get("companyName"),
                description=item.get("jobDescription") or item.get("jobExcerpt"), url=item.get("url"),
                location_text=f"Remote ({geo})", remote=True, posted=parse_date(item.get("pubDate")),
                salary=make_salary(item.get("salaryMin"), item.get("salaryMax"),
                                   item.get("salaryCurrency"), item.get("salaryPeriod") or "year"),
                employment=(_listify(item.get("jobTypeSlugs")) or ["full_time"])[0].replace("-", "_"),
                tags=_listify(item.get("jobIndustry"))))
            if len(jobs) >= limit:
                break
        return jobs


class HimalayasScraper(ApiSourceScraper):
    SOURCE = "Himalayas"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        jobs: List[Job] = []
        for page in (1, 2):
            data = self._get_json("https://himalayas.app/jobs/api/search", params={"q": keywords, "page": page})
            items = (data or {}).get("jobs", [])
            if not items:
                break
            for item in items:
                restrictions = ", ".join(_listify(item.get("locationRestrictions"))) or "Worldwide"
                if not location_ok(location, restrictions, remote=True):
                    continue
                jobs.append(self._job(
                    title=item.get("title"), company=item.get("companyName"),
                    description=item.get("description") or item.get("excerpt"),
                    url=item.get("applicationLink") or item.get("guid"),
                    location_text=f"Remote ({restrictions[:60]})", remote=True,
                    posted=parse_date(item.get("pubDate")),
                    salary=make_salary(item.get("minSalary"), item.get("maxSalary"),
                                       item.get("currency"), item.get("salaryPeriod") or "year"),
                    employment=str(item.get("employmentType") or "full_time").lower().replace(" ", "_"),
                    tags=_listify(item.get("parentCategories"))))
                if len(jobs) >= limit:
                    return jobs
        return jobs


class WorkingNomadsScraper(ApiSourceScraper):
    SOURCE = "WorkingNomads"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        data = self._get_json("https://www.workingnomads.com/api/exposed_jobs/") or []
        jobs: List[Job] = []
        for item in data:
            loc = item.get("location") or "Worldwide"
            tags = _listify(item.get("tags"))
            if not location_ok(location, loc, remote=True):
                continue
            if not keywords_match(keywords, item.get("title", ""), item.get("category_name", ""),
                                  " ".join(tags), strip_html(item.get("description"), 1500)):
                continue
            jobs.append(self._job(
                title=item.get("title"), company=item.get("company_name"),
                description=item.get("description"), url=item.get("url"),
                location_text=f"Remote ({loc})", remote=True, posted=parse_date(item.get("pub_date")), tags=tags))
            if len(jobs) >= limit:
                break
        return jobs


# ----------------------------------------------------------------------------
# Free API key required
# ----------------------------------------------------------------------------

class JoobleAPIScraper(ApiSourceScraper):
    """Jooble official API - aggregator covering Turkey and ~70 countries.
    Free key: https://jooble.org/api/about  (set JOOBLE_API_KEY)"""
    SOURCE = "Jooble"
    requires_key = True

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        key = os.environ.get("JOOBLE_API_KEY", "").strip()
        if not key:
            self.stats["errors"].append("JOOBLE_API_KEY not set (free at jooble.org/api/about)")
            return []
        jobs: List[Job] = []
        for page in (1, 2):
            response = self.safe_request(
                f"https://jooble.org/api/{key}", method="POST",
                json={"keywords": keywords, "location": location, "page": page})
            if response is None:
                break
            try:
                items = response.json().get("jobs", [])
            except ValueError:
                break
            if not items:
                break
            wanted_country = country_of(location)
            for item in items:
                loc = item.get("location") or location
                # Jooble's global index is US-heavy and geocodes foreign names to US towns
                # (London -> London, KY; Turkey -> Turkey, TX). Drop those mismatches.
                if wanted_country not in (None, "United States") and re.search(r",\s*[A-Z]{2}$", loc):
                    continue
                jobs.append(self._job(
                    title=item.get("title"), company=item.get("company"),
                    description=item.get("snippet"), url=item.get("link"),
                    location_text=loc, remote="remote" in normalize(loc + " " + item.get("title", "")),
                    posted=parse_date(item.get("updated")),
                    employment=str(item.get("type") or "full_time").lower().replace(" ", "_")))
                if item.get("salary"):
                    jobs[-1].extra_data["salary_text"] = item["salary"]
                if len(jobs) >= limit:
                    return jobs
        return jobs


class ReliefWebScraper(ApiSourceScraper):
    """ReliefWeb jobs (humanitarian / NGO / UN). Official API v2.
    Needs an approved app name (free): request one at https://apidoc.reliefweb.int/#appname and put it in
    Settings -> API keys (RELIEFWEB_APPNAME)."""
    SOURCE = "ReliefWeb"
    requires_key = True

    FIELDS = ["title", "url", "source", "country", "city", "date", "body", "type", "career_categories", "experience"]

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        appname = os.environ.get("RELIEFWEB_APPNAME", "").strip()
        if not appname:
            self.stats["errors"].append("RELIEFWEB_APPNAME not set (request one free at apidoc.reliefweb.int)")
            return []
        body: Dict[str, Any] = {
            "limit": min(limit, 100), "sort": ["date.created:desc"],
            "query": {"value": keywords, "operator": "OR", "fields": ["title^3", "body"]} if keywords else None,
            "fields": {"include": self.FIELDS},
        }
        body = {k: v for k, v in body.items() if v is not None}
        wanted = country_of(location)
        if wanted:
            body["filter"] = {"field": "country.name", "value": wanted}
        response = self.safe_request(f"https://api.reliefweb.int/v2/jobs?appname={appname}", method="POST", json=body)
        if response is None:
            return []
        try:
            items = response.json().get("data", [])
        except ValueError:
            self.stats["errors"].append("ReliefWeb returned an unreadable response")
            return []
        jobs: List[Job] = []
        for item in items:
            f = item.get("fields", {})
            countries = [c.get("name", "") for c in f.get("country", [])]
            cities = [c.get("name", "") for c in f.get("city", [])]
            place = ", ".join(x for x in (cities[:1] + countries[:1]) if x)
            company = (f.get("source") or [{}])[0].get("name", "")
            remote = "remote" in normalize(f.get("title", "") + " " + place)
            exp = (f.get("experience") or [{}])[0].get("name", "")
            jobs.append(self._job(
                title=f.get("title"), company=company, description=f.get("body"), url=f.get("url"),
                location_text=place or ("Remote" if remote else ""), remote=remote,
                posted=parse_date((f.get("date") or {}).get("created")),
                employment=str((f.get("type") or [{}])[0].get("name", "full_time")).lower().replace(" ", "_"),
                tags=[c.get("name", "") for c in f.get("career_categories", [])] + ([exp] if exp else []),
                country=countries[0] if countries else None))
        return jobs


class ReedAPIScraper(ApiSourceScraper):
    """Reed.co.uk official API (UK jobs). Free key: https://www.reed.co.uk/developers (set REED_API_KEY).
    Auth is HTTP Basic: the key is the username, the password is empty."""
    SOURCE = "Reed"
    requires_key = True

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        key = os.environ.get("REED_API_KEY", "").strip()
        if not key:
            self.stats["errors"].append("REED_API_KEY not set (free at reed.co.uk/developers)")
            return []
        params = {"keywords": keywords, "resultsToTake": min(limit, 100)}
        if location and normalize(location) not in ("united kingdom", "uk", "remote"):
            params["locationName"] = location.split(",")[0].strip()
        data = self._get_json("https://www.reed.co.uk/api/1.0/search", params=params, auth=(key, ""))
        jobs: List[Job] = []
        for item in (data or {}).get("results", []):
            place = item.get("locationName") or ""
            posted = None
            try:
                posted = datetime.strptime(str(item.get("date", "")), "%d/%m/%Y")
            except ValueError:
                pass
            salary = make_salary(item.get("minimumSalary"), item.get("maximumSalary"), item.get("currency") or "GBP")
            jobs.append(self._job(
                title=item.get("jobTitle"), company=item.get("employerName"), description=item.get("jobDescription"),
                url=item.get("jobUrl"), location_text=place, remote="remote" in normalize(item.get("jobTitle", "") + " " + place),
                posted=posted, salary=salary, country="United Kingdom"))
        return jobs


class CareerjetAPIScraper(ApiSourceScraper):
    """Careerjet publisher API v4. Key from the Careerjet publisher account (CAREERJET_API_KEY); the key only works
    from IP addresses allowed in that account. `location` here is a Careerjet locale code such as en_GB or de_DE."""
    SOURCE = "Careerjet"
    requires_key = True

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        key = os.environ.get("CAREERJET_API_KEY", "").strip()
        if not key:
            self.stats["errors"].append("CAREERJET_API_KEY not set")
            return []
        locale = location if re.fullmatch(r"[a-z]{2}_[A-Z]{2}", location or "") else "en_GB"
        data = self._get_json(
            "https://search.api.careerjet.net/v4/query", auth=(key, ""), headers={"Referer": "https://paksofts.com"},
            params={"locale_code": locale, "keywords": keywords, "user_ip": "127.0.0.1",
                    "user_agent": "JobHunter/1.0", "page_size": min(limit, 50), "sort": "date"})
        if isinstance(data, dict) and data.get("type") == "ERROR":
            self.stats["errors"].append(str(data.get("error"))[:120])
            return []
        jobs: List[Job] = []
        for item in (data or {}).get("jobs", []):
            place = item.get("locations") or ""
            jobs.append(self._job(
                title=item.get("title"), company=item.get("company"), description=item.get("description"),
                url=item.get("url"), location_text=place,
                remote="remote" in normalize(item.get("title", "") + " " + place),
                posted=parse_date(item.get("date")), employment="full_time"))
            if item.get("salary"):
                jobs[-1].extra_data["salary_text"] = item["salary"]
        return jobs


class BundesagenturScraper(ApiSourceScraper):
    """German Federal Employment Agency job search (largest German job database; no sign-up).
    Documented at https://github.com/bundesAPI/jobsuche-api - the public client id is sent as X-API-Key.
    Search results carry no job description, so the title and occupation names stand in for it."""
    SOURCE = "Bundesagentur"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        params = {"was": keywords, "size": min(limit, 50), "angebotsart": 1, "pav": "false", "veroeffentlichtseit": 14}
        if location and normalize(location) not in ("germany", "deutschland", "remote"):
            params["wo"] = location.split(",")[0].strip()
        data = self._get_json("https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs",
                              params=params, headers={"X-API-Key": "jobboerse-jobsuche"})
        jobs: List[Job] = []
        for item in (data or {}).get("ergebnisliste", []):
            ref = item.get("referenznummer")
            if not ref:
                continue
            addr = ((item.get("stellenlokationen") or [{}])[0]).get("adresse") or {}
            place = ", ".join(x for x in (addr.get("ort"), "Germany") if x)
            occupations = ", ".join(item.get("alleBerufe") or [item.get("hauptberuf") or ""])
            title = item.get("stellenangebotsTitel") or item.get("hauptberuf")
            salary = make_salary(item.get("gehaltsspanneVon"), item.get("gehaltsspanneBis"), "EUR")
            jobs.append(self._job(
                title=title, company=item.get("firma") or "Unknown",
                description=f"{title}. Occupation: {occupations}. Location: {place}. Posted in Germany (Bundesagentur fuer Arbeit).",
                url=item.get("externeUrl") or f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{ref}",
                location_text=place, remote=False, salary=salary,
                posted=parse_date(item.get("datumErsteVeroeffentlichung")), country="Germany",
                employment="full_time" if item.get("arbeitszeitVollzeit") else "part_time"))
        return jobs


class AdzunaAPIScraper(ApiSourceScraper):
    """Adzuna official API. Free keys: https://developer.adzuna.com  (ADZUNA_APP_ID / ADZUNA_APP_KEY).
    Adzuna has no Turkey index - supported countries only."""
    SOURCE = "Adzuna"
    requires_key = True

    COUNTRY_CODES = {
        "United Kingdom": "gb", "United States": "us", "Australia": "au", "Austria": "at", "Brazil": "br",
        "Canada": "ca", "Germany": "de", "Spain": "es", "France": "fr", "India": "in", "Italy": "it",
        "Mexico": "mx", "Netherlands": "nl", "New Zealand": "nz", "Poland": "pl", "Singapore": "sg",
        "South Africa": "za",
    }

    CURRENCIES = {"gb": "GBP", "us": "USD", "au": "AUD", "ca": "CAD", "in": "INR", "sg": "SGD",
                  "at": "EUR", "de": "EUR", "es": "EUR", "fr": "EUR", "it": "EUR", "nl": "EUR"}

    def _country(self, location: str) -> Optional[str]:
        for part in reversed([p.strip() for p in (location or "").split(",") if p.strip()]):
            for country, (aliases, _c) in COUNTRIES.items():
                if normalize(part) in [normalize(country)] + [normalize(a) for a in aliases] \
                        and country in self.COUNTRY_CODES:
                    return self.COUNTRY_CODES[country]
        return None

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        app_id, app_key = os.environ.get("ADZUNA_APP_ID", "").strip(), os.environ.get("ADZUNA_APP_KEY", "").strip()
        if not (app_id and app_key):
            self.stats["errors"].append("ADZUNA_APP_ID / ADZUNA_APP_KEY not set (free at developer.adzuna.com)")
            return []
        code = self._country(location)
        if not code:
            self.stats["errors"].append(f"Adzuna has no index for '{location or 'this location'}'")
            return []
        where = location.split(",")[0].strip() if "," in location else ""
        data = self._get_json(
            f"https://api.adzuna.com/v1/api/jobs/{code}/search/1",
            params={"app_id": app_id, "app_key": app_key, "results_per_page": min(limit, 50),
                    "what": keywords, "where": where, "content-type": "application/json"})
        jobs: List[Job] = []
        for item in (data or {}).get("results", []):
            loc = (item.get("location") or {}).get("display_name", "")
            jobs.append(self._job(
                title=item.get("title"), company=(item.get("company") or {}).get("display_name"),
                description=item.get("description"), url=item.get("redirect_url"),
                location_text=loc, remote="remote" in normalize(item.get("title", "")),
                posted=parse_date(item.get("created")),
                salary=(make_salary(item.get("salary_min"), item.get("salary_max"), self.CURRENCIES[code])
                        if code in self.CURRENCIES else None),
                employment=(item.get("contract_time") or "full_time")))
        return jobs


# ----------------------------------------------------------------------------
# Public feeds that replace the old (broken, sample-returning) HTML scrapers
# ----------------------------------------------------------------------------

class RemoteOKAPIScraper(ApiSourceScraper):
    """RemoteOK public JSON feed. Terms: link back to the job URL (we store the RemoteOK URL)."""
    SOURCE = "RemoteOK"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        data = self._get_json("https://remoteok.com/api")
        jobs: List[Job] = []
        for item in (data or []):
            if not isinstance(item, dict) or not item.get("position"):
                continue   # first element is the legal notice
            loc = item.get("location") or "Worldwide"
            tags = _listify(item.get("tags"))
            if not location_ok(location, loc, remote=True):
                continue
            if not keywords_match(keywords, item.get("position", ""), " ".join(tags),
                                  strip_html(item.get("description"), 1500)):
                continue
            jobs.append(self._job(
                title=item.get("position"), company=item.get("company"),
                description=item.get("description"), url=item.get("url") or item.get("apply_url"),
                location_text=f"Remote ({loc})", remote=True, posted=parse_date(item.get("epoch")),
                salary=make_salary(item.get("salary_min"), item.get("salary_max"), "USD"), tags=tags))
            if len(jobs) >= limit:
                break
        return jobs


class WeWorkRemotelyRSSScraper(ApiSourceScraper):
    """We Work Remotely RSS feed (all categories)."""
    SOURCE = "WeWorkRemotely"

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        import xml.etree.ElementTree as ET
        from email.utils import parsedate_to_datetime

        response = self.safe_request("https://weworkremotely.com/remote-jobs.rss",
                                     headers={"Accept": "application/rss+xml, application/xml"})
        if response is None:
            return []
        try:
            root = ET.fromstring(response.content)
        except ET.ParseError as exc:
            self.stats["errors"].append(f"WWR RSS parse error: {exc}")
            return []
        jobs: List[Job] = []
        for item in root.iter("item"):
            raw_title = item.findtext("title") or ""
            company, _, title = raw_title.partition(":")
            title, company = (title.strip(), company.strip()) if title else (raw_title, "Unknown")
            region = item.findtext("region") or "Anywhere in the World"
            description = item.findtext("description") or ""
            if not location_ok(location, region, remote=True):
                continue
            if not keywords_match(keywords, title, item.findtext("category") or "", strip_html(description, 1500)):
                continue
            try:
                posted = parsedate_to_datetime(item.findtext("pubDate")).astimezone().replace(tzinfo=None)
            except (TypeError, ValueError):
                posted = None
            jobs.append(self._job(
                title=title, company=company, description=description, url=item.findtext("link"),
                location_text=f"Remote ({region})", remote=True, posted=posted,
                tags=[item.findtext("category")] if item.findtext("category") else []))
            if len(jobs) >= limit:
                break
        return jobs


class CompanyCareersScraper(ApiSourceScraper):
    """Openings straight from a company's own applicant-tracking page through the public job-board APIs of Greenhouse,
    Lever, Ashby and Workable. `keywords` is 'ats:token' (for example 'greenhouse:gitlab'). Only roles whose title looks
    relevant to the candidate are returned; each links to the employer's own posting."""
    SOURCE = "Company careers"
    TITLE_OK = re.compile(r"full[- ]?stack|front[- ]?end|back[- ]?end|web|software|developer|engineer|seo|marketing|growth|"
                          r"e-?commerce|wordpress|python|automation|civil|structural|ai\b|integration|solutions", re.I)
    TITLE_NO = re.compile(r"\b(staff|principal|director|vp|vice president|head of|intern|internship|recruit\w*|"
                          r"sales|account executive|support|counsel|legal|finance|accountant|hr\b|people)\b", re.I)

    def _ok(self, title: str) -> bool:
        return bool(self.TITLE_OK.search(title or "")) and not self.TITLE_NO.search(title or "")

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        ats, _, token = (keywords or "").partition(":")
        token = token.strip()
        if not token:
            return []
        jobs: List[Job] = []
        label = f"Careers: {token}"

        def add(**kw):
            if self._ok(kw["title"]) and kw.get("url"):
                job = self._job(**kw)
                job.source = label
                job.extra_data["company_ats"] = ats
                jobs.append(job)

        if ats == "greenhouse":
            data = self._get_json(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs", params={"content": "true"})
            for j in (data or {}).get("jobs", []):
                place = (j.get("location") or {}).get("name", "")
                add(title=j.get("title"), company=token.title(), description=j.get("content"), url=j.get("absolute_url"),
                    location_text=place, remote="remote" in normalize(place), posted=parse_date(j.get("updated_at")))
        elif ats == "lever":
            data = self._get_json(f"https://api.lever.co/v0/postings/{token}", params={"mode": "json"})
            for j in data if isinstance(data, list) else []:
                cat = j.get("categories") or {}
                place = cat.get("location") or ""
                add(title=j.get("text"), company=token.title(), description=j.get("descriptionPlain"), url=j.get("hostedUrl"),
                    location_text=place, remote=(j.get("workplaceType") == "remote" or "remote" in normalize(place)),
                    posted=parse_date(j.get("createdAt") and int(j["createdAt"]) // 1000),
                    employment=str(cat.get("commitment") or "full_time").lower().replace(" ", "_"))
        elif ats == "ashby":
            data = self._get_json(f"https://api.ashbyhq.com/posting-api/job-board/{token}")
            for j in (data or {}).get("jobs", []):
                add(title=j.get("title"), company=token.title(), description=j.get("descriptionPlain") or j.get("descriptionHtml"),
                    url=j.get("jobUrl"), location_text=j.get("location") or "", remote=bool(j.get("isRemote")),
                    posted=parse_date(j.get("publishedAt")))
        elif ats == "workable":
            data = self._get_json(f"https://apply.workable.com/api/v1/widget/accounts/{token}", params={"details": "true"})
            for j in (data or {}).get("jobs", []):
                place = ", ".join(x for x in (j.get("city"), j.get("country")) if x)
                add(title=j.get("title"), company=(data or {}).get("name") or token.title(), description=j.get("description"),
                    url=j.get("url") or j.get("shortlink"), location_text=place, remote=bool(j.get("telecommuting")),
                    posted=parse_date(j.get("published_on")))
        else:
            self.stats["errors"].append(f"unknown ATS '{ats}'")
        return jobs[:limit]
