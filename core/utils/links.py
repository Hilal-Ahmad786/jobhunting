"""Link helpers: Jooble's own pages sit behind Cloudflare and are often blocked,
so for those we open a web search for the original posting instead."""
from urllib.parse import quote_plus, urlparse


def is_jooble(url: str) -> bool:
    host = urlparse(url or "").netloc.lower()
    return host == "jooble.org" or host.endswith(".jooble.org")


def posting_url(job: dict) -> str:
    url = (job or {}).get("url") or ""
    if not is_jooble(url):
        return url
    company = job.get("company") or ""
    if isinstance(company, dict):
        company = company.get("name", "")
    if str(company).lower() in ("unknown", "n/a"):
        company = ""
    query = f"{job.get('title', '')} {company}".strip()
    return "https://www.google.com/search?q=" + quote_plus(query)
