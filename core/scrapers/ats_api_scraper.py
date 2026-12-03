#!/usr/bin/env python3
"""
ATS API Scraper — Zero-token, zero-Selenium job discovery.

Hits public ATS APIs directly (Greenhouse, Ashby, Lever, BambooHR, Teamtailor,
Workday) to get structured job listings without any browser automation.
This is the same approach used by career-ops to achieve zero scraping cost.

Usage:
    scraper = ATSApiScraper()
    jobs = scraper.scrape_greenhouse("anthropic")
    jobs += scraper.scrape_lever("stripe")
    jobs += scraper.scrape_ashby("elevenlabs")
"""

import json
import logging
import time
import re
from typing import List, Optional, Dict, Any
from datetime import datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from core.database.models import (
    Job, JobType, Company, Location, Salary, JobRequirements, Currency
)

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 15
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json, text/html, */*",
}


# ---------------------------------------------------------------------------
# Known company ATS slugs — extend freely
# ---------------------------------------------------------------------------

GREENHOUSE_COMPANIES = [
    "anthropic", "openai", "stripe", "airbnb", "notion", "figma", "linear",
    "vercel", "airtable", "temporal", "arizeai", "runpod", "gleanwork",
    "speechmatics", "wayve", "isomorphiclabs", "physicsx", "stabilityai",
    "hightouch", "planetscale", "runway", "hellofresh", "n26",
]

LEVER_COMPANIES = [
    "mistral", "wandb", "palantir", "spotify", "vinted", "qonto", "forto",
    "sanctuary", "clarity-ai",
]

ASHBY_COMPANIES = [
    "elevenlabs", "deepgram", "vapi", "bland", "cohere", "langchain",
    "pinecone", "perplexity", "claylabs", "workos", "supabase", "resend",
    "clerk", "inngest", "n8n", "zapier", "travelperk", "attio",
    "tinybird", "lakera.ai", "cradlebio", "photoroom", "lovable",
    "legora", "causaly", "faculty", "synthesia", "aleph-alpha", "deepl",
]


# ---------------------------------------------------------------------------
# Base helpers
# ---------------------------------------------------------------------------

def _get(url: str, params: dict = None, json_body: dict = None, method="GET") -> Optional[Any]:
    """Shared HTTP request with error handling."""
    try:
        if method == "POST":
            r = requests.post(url, json=json_body, headers=DEFAULT_HEADERS,
                              timeout=DEFAULT_TIMEOUT)
        else:
            r = requests.get(url, params=params, headers=DEFAULT_HEADERS,
                             timeout=DEFAULT_TIMEOUT)
        r.raise_for_status()
        ct = r.headers.get("content-type", "")
        if "json" in ct:
            return r.json()
        return r.text
    except requests.exceptions.RequestException as e:
        log.warning(f"HTTP error for {url}: {e}")
        return None


def _make_job(title: str, url: str, company_name: str, source: str,
              description: str = "", location_str: str = "Remote",
              job_type: JobType = JobType.IT_PROGRAMMING) -> Job:
    """Create a Job object from scraped data."""
    is_remote = location_str.lower() in ("remote", "worldwide", "anywhere", "")
    is_hybrid = "hybrid" in location_str.lower()

    loc = Location(
        city=location_str if not is_remote else None,
        is_remote=is_remote,
        is_hybrid=is_hybrid,
    )

    return Job(
        title=title,
        company=Company(name=company_name),
        location=loc,
        description=description or f"See full description at {url}",
        url=url,
        source=source,
        job_type=job_type,
        employment_type="full_time",
        scraped_date=datetime.now(),
    )


def _infer_job_type(title: str, description: str) -> JobType:
    """Infer job type from title/description."""
    text = (title + " " + description).lower()
    if any(w in text for w in ["civil engineer", "structural", "construction", "geotechnical"]):
        return JobType.CIVIL_ENGINEERING
    if any(w in text for w in ["freelance", "contract", "upwork", "fiverr", "project basis"]):
        return JobType.FREELANCE
    if any(w in text for w in ["marketing", "seo", "social media", "content marketing"]):
        return JobType.DIGITAL_MARKETING
    return JobType.IT_PROGRAMMING


# ---------------------------------------------------------------------------
# ATS-specific scrapers
# ---------------------------------------------------------------------------

class ATSApiScraper:
    """
    Zero-Selenium scraper hitting public ATS APIs directly.
    Supports: Greenhouse, Lever, Ashby, BambooHR, Teamtailor, Workday.
    """

    def __init__(self, rate_delay: float = 0.5):
        self.rate_delay = rate_delay

    def _delay(self):
        time.sleep(self.rate_delay)

    # -- Greenhouse ----------------------------------------------------------

    def scrape_greenhouse(self, company_slug: str) -> List[Job]:
        """
        Greenhouse public API: no auth required.
        https://boards-api.greenhouse.io/v1/boards/{company}/jobs
        """
        url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs"
        data = _get(url)
        if not data or "jobs" not in data:
            log.warning(f"Greenhouse: no data for {company_slug}")
            return []

        jobs = []
        company_name = data.get("company_name", company_slug.title())

        for item in data["jobs"]:
            title = item.get("title", "")
            job_url = item.get("absolute_url", "")
            location_str = item.get("location", {}).get("name", "Remote")
            jtype = _infer_job_type(title, "")

            jobs.append(_make_job(
                title=title,
                url=job_url,
                company_name=company_name,
                source=f"Greenhouse/{company_slug}",
                location_str=location_str,
                job_type=jtype,
            ))

        self._delay()
        log.info(f"Greenhouse/{company_slug}: {len(jobs)} jobs")
        return jobs

    def scrape_greenhouse_with_details(self, company_slug: str) -> List[Job]:
        """Greenhouse with full JD fetch for each job (slower but richer)."""
        jobs = self.scrape_greenhouse(company_slug)
        enriched = []
        for job in jobs:
            detail_url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs/{job.url.rstrip('/').split('/')[-1]}"
            detail = _get(detail_url)
            if detail and "content" in detail:
                soup = BeautifulSoup(detail["content"], "html.parser")
                job.description = soup.get_text(separator="\n", strip=True)
            enriched.append(job)
            self._delay()
        return enriched

    # -- Lever ---------------------------------------------------------------

    def scrape_lever(self, company_slug: str) -> List[Job]:
        """
        Lever public API: returns JSON array of postings.
        https://api.lever.co/v0/postings/{company}?mode=json
        """
        url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
        data = _get(url)
        if not isinstance(data, list):
            log.warning(f"Lever: no data for {company_slug}")
            return []

        jobs = []
        for item in data:
            title = item.get("text", "")
            job_url = item.get("hostedUrl") or item.get("applyUrl", "")
            categories = item.get("categories", {})
            location_str = categories.get("location", "Remote")
            desc_html = item.get("descriptionBody", "") or item.get("description", "")
            desc = BeautifulSoup(desc_html, "html.parser").get_text(separator="\n", strip=True) if desc_html else ""
            jtype = _infer_job_type(title, desc)

            jobs.append(_make_job(
                title=title,
                url=job_url,
                company_name=company_slug.title(),
                source=f"Lever/{company_slug}",
                description=desc,
                location_str=location_str,
                job_type=jtype,
            ))

        self._delay()
        log.info(f"Lever/{company_slug}: {len(jobs)} jobs")
        return jobs

    # -- Ashby ---------------------------------------------------------------

    def scrape_ashby(self, company_slug: str) -> List[Job]:
        """
        Ashby GraphQL API (public, no auth).
        """
        url = "https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiJobBoardWithTeams"
        payload = {
            "operationName": "ApiJobBoardWithTeams",
            "variables": {"organizationHostedJobsPageName": company_slug},
            "query": """
            query ApiJobBoardWithTeams($organizationHostedJobsPageName: String!) {
                jobBoard: publishedJobBoard(organizationHostedJobsPageName: $organizationHostedJobsPageName) {
                    jobPostings {
                        id
                        title
                        locationName
                        employmentType
                        isRemote
                        descriptionHtml
                    }
                }
            }
            """,
        }
        data = _get(url, method="POST", json_body=payload)

        if not data:
            log.warning(f"Ashby: no data for {company_slug}")
            return []

        postings = (
            data.get("data", {})
            .get("jobBoard", {})
            .get("jobPostings", []) or []
        )

        jobs = []
        for item in postings:
            title = item.get("title", "")
            job_id = item.get("id", "")
            job_url = f"https://jobs.ashbyhq.com/{company_slug}/{job_id}"
            location_str = item.get("locationName", "Remote")
            is_remote = item.get("isRemote", False)
            desc_html = item.get("descriptionHtml", "")
            desc = BeautifulSoup(desc_html, "html.parser").get_text(separator="\n", strip=True) if desc_html else ""
            jtype = _infer_job_type(title, desc)

            loc = Location(is_remote=is_remote or "remote" in location_str.lower())

            j = Job(
                title=title,
                company=Company(name=company_slug.title()),
                location=loc,
                description=desc,
                url=job_url,
                source=f"Ashby/{company_slug}",
                job_type=jtype,
                employment_type=item.get("employmentType", "full_time").lower(),
                scraped_date=datetime.now(),
            )
            jobs.append(j)

        self._delay()
        log.info(f"Ashby/{company_slug}: {len(jobs)} jobs")
        return jobs

    # -- BambooHR ------------------------------------------------------------

    def scrape_bamboohr(self, company_slug: str) -> List[Job]:
        """
        BambooHR list + detail fetch.
        """
        list_url = f"https://{company_slug}.bamboohr.com/careers/list"
        data = _get(list_url)
        if not data or not isinstance(data, dict):
            return []

        items = data.get("result", [])
        jobs = []
        for item in items:
            job_id = item.get("id", "")
            title = item.get("jobOpeningName", "")
            if not job_id or not title:
                continue

            # Fetch detail
            detail_url = f"https://{company_slug}.bamboohr.com/careers/{job_id}/detail"
            detail = _get(detail_url)
            desc = ""
            share_url = f"https://{company_slug}.bamboohr.com/careers/{job_id}"
            if detail and "result" in detail:
                opening = detail["result"].get("jobOpening", {})
                desc_html = opening.get("description", "")
                desc = BeautifulSoup(desc_html, "html.parser").get_text(separator="\n", strip=True)
                share_url = opening.get("jobOpeningShareUrl", share_url)

            jtype = _infer_job_type(title, desc)
            jobs.append(_make_job(
                title=title,
                url=share_url,
                company_name=company_slug.title(),
                source=f"BambooHR/{company_slug}",
                description=desc,
                job_type=jtype,
            ))
            self._delay()

        log.info(f"BambooHR/{company_slug}: {len(jobs)} jobs")
        return jobs

    # -- Teamtailor RSS ------------------------------------------------------

    def scrape_teamtailor(self, company_slug: str) -> List[Job]:
        """
        Teamtailor RSS feed.
        """
        url = f"https://{company_slug}.teamtailor.com/jobs.rss"
        text = _get(url)
        if not text or not isinstance(text, str):
            return []

        soup = BeautifulSoup(text, "xml")
        items = soup.find_all("item")
        jobs = []
        for item in items:
            title = item.find("title").get_text(strip=True) if item.find("title") else ""
            link = item.find("link").get_text(strip=True) if item.find("link") else ""
            desc_raw = item.find("description")
            desc = BeautifulSoup(desc_raw.get_text(), "html.parser").get_text(strip=True) if desc_raw else ""
            jtype = _infer_job_type(title, desc)
            jobs.append(_make_job(
                title=title, url=link,
                company_name=company_slug.title(),
                source=f"Teamtailor/{company_slug}",
                description=desc, job_type=jtype,
            ))

        self._delay()
        log.info(f"Teamtailor/{company_slug}: {len(jobs)} jobs")
        return jobs

    # -- Workday -------------------------------------------------------------

    def scrape_workday(self, company_slug: str, tenant: str, site_id: str,
                       shard: str = "wd3") -> List[Job]:
        """
        Workday public jobs API.
        company_slug: short name (e.g. 'mastercard')
        tenant: workday tenant (e.g. 'mastercard')
        site_id: career site ID (e.g. 'External_Career_Site')
        shard: wd1, wd3, etc.
        """
        base = f"https://{tenant}.{shard}.myworkdayjobs.com/wday/cxs/{tenant}/{site_id}/jobs"
        payload = {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""}
        all_jobs = []
        offset = 0

        while True:
            payload["offset"] = offset
            data = _get(base, method="POST", json_body=payload)
            if not data or "jobPostings" not in data:
                break

            postings = data["jobPostings"]
            if not postings:
                break

            for item in postings:
                title = item.get("title", "")
                ext_path = item.get("externalPath", "")
                job_url = f"https://{tenant}.{shard}.myworkdayjobs.com{ext_path}" if ext_path else ""
                loc_raw = item.get("locationsText", "")
                jtype = _infer_job_type(title, "")
                all_jobs.append(_make_job(
                    title=title, url=job_url,
                    company_name=company_slug.title(),
                    source=f"Workday/{company_slug}",
                    location_str=loc_raw, job_type=jtype,
                ))

            total = data.get("total", 0)
            offset += 20
            if offset >= total:
                break
            self._delay()

        log.info(f"Workday/{company_slug}: {len(all_jobs)} jobs")
        return all_jobs

    # -- Batch / multi-company -----------------------------------------------

    def scrape_all_greenhouse(self, slugs: List[str] = None) -> List[Job]:
        """Scrape all known Greenhouse companies (or a custom list)."""
        slugs = slugs or GREENHOUSE_COMPANIES
        all_jobs = []
        for slug in slugs:
            try:
                all_jobs.extend(self.scrape_greenhouse(slug))
            except Exception as e:
                log.warning(f"Greenhouse/{slug} failed: {e}")
        return all_jobs

    def scrape_all_lever(self, slugs: List[str] = None) -> List[Job]:
        slugs = slugs or LEVER_COMPANIES
        all_jobs = []
        for slug in slugs:
            try:
                all_jobs.extend(self.scrape_lever(slug))
            except Exception as e:
                log.warning(f"Lever/{slug} failed: {e}")
        return all_jobs

    def scrape_all_ashby(self, slugs: List[str] = None) -> List[Job]:
        slugs = slugs or ASHBY_COMPANIES
        all_jobs = []
        for slug in slugs:
            try:
                all_jobs.extend(self.scrape_ashby(slug))
            except Exception as e:
                log.warning(f"Ashby/{slug} failed: {e}")
        return all_jobs

    def scrape_all_major_platforms(self, title_filter: List[str] = None) -> List[Job]:
        """
        Scrape all major ATS platforms (Greenhouse + Lever + Ashby).
        Optionally filter by title keywords.
        """
        all_jobs = []
        all_jobs.extend(self.scrape_all_greenhouse())
        all_jobs.extend(self.scrape_all_lever())
        all_jobs.extend(self.scrape_all_ashby())

        if title_filter:
            filter_lower = [f.lower() for f in title_filter]
            all_jobs = [
                j for j in all_jobs
                if any(kw in j.title.lower() for kw in filter_lower)
            ]

        # Deduplicate by URL
        seen_urls = set()
        unique = []
        for j in all_jobs:
            if j.url not in seen_urls:
                seen_urls.add(j.url)
                unique.append(j)

        log.info(f"Total unique jobs from all ATS platforms: {len(unique)}")
        return unique


# ---------------------------------------------------------------------------
# Freelance platform lightweight scrapers
# ---------------------------------------------------------------------------

class FreelancePlatformScraper:
    """
    Lightweight scrapers for freelance platforms using their public APIs/RSS.
    Note: Upwork requires OAuth; Freelancer.com has a public API with registration.
    These use public endpoints where available.
    """

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def scrape_remoteok(self, tags: List[str] = None) -> List[Job]:
        """
        RemoteOK public JSON API (free, no auth).
        tags: filter by tech tags e.g. ['python', 'react']
        """
        url = "https://remoteok.com/api"
        data = _get(url)
        if not isinstance(data, list):
            return []

        jobs = []
        for item in data:
            if not isinstance(item, dict):
                continue
            title = item.get("position", "")
            job_url = item.get("url", "")
            company = item.get("company", "Unknown")
            desc = item.get("description", "")
            item_tags = item.get("tags", [])

            if tags and not any(t.lower() in str(item_tags).lower() for t in tags):
                continue

            salary_str = item.get("salary", "")
            salary = None
            if salary_str:
                numbers = re.findall(r'[\d,]+', salary_str.replace(",", ""))
                if numbers:
                    try:
                        amount = float(numbers[0])
                        salary = Salary(min_amount=amount, currency=Currency.USD, period="year")
                    except ValueError:
                        pass

            jtype = _infer_job_type(title, desc)
            j = Job(
                title=title,
                company=Company(name=company),
                location=Location(is_remote=True),
                description=desc,
                url=job_url,
                source="RemoteOK",
                job_type=jtype,
                salary=salary,
                scraped_date=datetime.now(),
            )
            jobs.append(j)

        log.info(f"RemoteOK: {len(jobs)} jobs")
        return jobs

    def scrape_we_work_remotely(self, category: str = "programming") -> List[Job]:
        """
        We Work Remotely RSS feed.
        Categories: programming, devops, design, product, sales, etc.
        """
        url = f"https://weworkremotely.com/categories/remote-{category}-jobs.rss"
        text = _get(url)
        if not isinstance(text, str):
            return []

        soup = BeautifulSoup(text, "xml")
        items = soup.find_all("item")
        jobs = []
        for item in items:
            title_tag = item.find("title")
            link_tag = item.find("link")
            desc_tag = item.find("description")
            if not title_tag or not link_tag:
                continue
            title = title_tag.get_text(strip=True)
            link = link_tag.get_text(strip=True)
            desc = BeautifulSoup(desc_tag.get_text() if desc_tag else "", "html.parser").get_text(strip=True)
            jtype = _infer_job_type(title, desc)
            jobs.append(_make_job(
                title=title, url=link,
                company_name="Via WeWorkRemotely",
                source="WeWorkRemotely",
                description=desc, job_type=jtype,
            ))

        log.info(f"WeWorkRemotely/{category}: {len(jobs)} jobs")
        return jobs

    def scrape_hackernews_jobs(self, keywords: List[str] = None) -> List[Job]:
        """
        HackerNews 'Who is Hiring' thread via Algolia API.
        """
        url = "https://hn.algolia.com/api/v1/search"
        params = {
            "query": "who is hiring",
            "tags": "story,ask_hn",
            "hitsPerPage": 1,
        }
        data = _get(url, params=params)
        if not data or not data.get("hits"):
            return []

        thread_id = data["hits"][0]["objectID"]
        comments_url = f"https://hn.algolia.com/api/v1/items/{thread_id}"
        thread = _get(comments_url)
        if not thread or "children" not in thread:
            return []

        jobs = []
        for comment in thread["children"][:100]:
            text = comment.get("text", "") or ""
            if not text:
                continue
            if keywords and not any(kw.lower() in text.lower() for kw in keywords):
                continue

            # Extract job title from first line
            lines = BeautifulSoup(text, "html.parser").get_text().split("\n")
            title = lines[0].strip()[:120] if lines else "HN Job"
            job_url = f"https://news.ycombinator.com/item?id={comment.get('objectID', '')}"

            jobs.append(_make_job(
                title=title, url=job_url,
                company_name="Via HackerNews",
                source="HackerNews",
                description=text,
                job_type=JobType.IT_PROGRAMMING,
            ))

        log.info(f"HackerNews jobs: {len(jobs)} found")
        return jobs
