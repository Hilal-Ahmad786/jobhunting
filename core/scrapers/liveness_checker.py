#!/usr/bin/env python3
"""
Posting Liveness Checker — detects expired/ghost job postings.

Checks whether a job URL is still active before you spend time applying.
Uses requests (no Selenium) with smart signal detection.

Adapted from career-ops liveness-core.mjs logic.
"""

import re
import logging
import time
from dataclasses import dataclass
from typing import Optional, List, Tuple
from enum import Enum

import requests
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 12
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Signals that a job posting is EXPIRED
EXPIRED_TEXT_SIGNALS = [
    "job no longer available",
    "no longer open",
    "position has been filled",
    "this job has expired",
    "listing has expired",
    "this position is no longer",
    "role has been filled",
    "application period has closed",
    "job posting has been removed",
    "this opportunity is no longer",
    "vacancy has been closed",
    "this role is no longer",
    "posting is no longer",
    "jobs are no longer accepting",
    "not accepting applications",
]

# URL patterns that indicate expired postings
EXPIRED_URL_PATTERNS = [
    r"\?error=true",
    r"/jobs/expired",
    r"/404",
    r"jobexpired",
    r"no-longer-available",
]

# Signals that confirm a posting is ACTIVE
ACTIVE_SIGNALS = [
    "apply now",
    "apply for this job",
    "submit application",
    "apply to this position",
    "apply online",
    "easy apply",
    "quick apply",
    "apply here",
    "apply today",
    "how to apply",
    "send application",
]


class LivenessStatus(Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    UNKNOWN = "unknown"
    ERROR = "error"


@dataclass
class LivenessResult:
    url: str
    status: LivenessStatus
    confidence: str          # "high", "medium", "low"
    reason: str
    final_url: str = ""      # after redirects
    status_code: int = 0
    signals: List[dict] = None

    def __post_init__(self):
        if self.signals is None:
            self.signals = []

    @property
    def is_active(self) -> bool:
        return self.status == LivenessStatus.ACTIVE

    @property
    def is_expired(self) -> bool:
        return self.status == LivenessStatus.EXPIRED


class PostingLivenessChecker:
    """
    Checks whether job posting URLs are still live.

    Priority order (from career-ops methodology):
    1. Expired text signals win over all other signals
    2. Active apply button confirms posting is live
    3. Redirect to generic careers page = likely expired
    4. HTTP 404/410/301 to homepage = expired
    """

    def __init__(self, timeout: int = DEFAULT_TIMEOUT, delay: float = 0.5):
        self.timeout = timeout
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def check(self, url: str) -> LivenessResult:
        """Check a single URL for liveness."""
        try:
            resp = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            final_url = resp.url
            status_code = resp.status_code

            # 1. Check URL redirect patterns (expired signal wins)
            for pattern in EXPIRED_URL_PATTERNS:
                if re.search(pattern, final_url, re.IGNORECASE):
                    return LivenessResult(
                        url=url, final_url=final_url,
                        status=LivenessStatus.EXPIRED,
                        confidence="high",
                        reason=f"URL redirect matches expired pattern: {pattern}",
                        status_code=status_code,
                    )

            # 2. HTTP error codes
            if status_code in (404, 410):
                return LivenessResult(
                    url=url, final_url=final_url,
                    status=LivenessStatus.EXPIRED,
                    confidence="high",
                    reason=f"HTTP {status_code}",
                    status_code=status_code,
                )

            if status_code >= 500:
                return LivenessResult(
                    url=url, final_url=final_url,
                    status=LivenessStatus.ERROR,
                    confidence="low",
                    reason=f"Server error HTTP {status_code}",
                    status_code=status_code,
                )

            # 3. Parse page content
            text_lower = resp.text.lower()
            soup = BeautifulSoup(resp.text, "html.parser")
            # Remove nav, header, footer to reduce noise
            for tag in soup.find_all(["nav", "header", "footer"]):
                tag.decompose()
            body_text = soup.get_text(separator=" ", strip=True).lower()

            signals = []

            # 4. Expired text signals (highest priority)
            for signal in EXPIRED_TEXT_SIGNALS:
                if signal in body_text:
                    signals.append({"type": "expired_text", "value": signal, "weight": "high"})

            if signals:
                return LivenessResult(
                    url=url, final_url=final_url,
                    status=LivenessStatus.EXPIRED,
                    confidence="high",
                    reason=f"Expired text found: '{signals[0]['value']}'",
                    status_code=status_code,
                    signals=signals,
                )

            # 5. Active apply signals
            active_found = []
            for signal in ACTIVE_SIGNALS:
                if signal in body_text:
                    active_found.append({"type": "active_text", "value": signal, "weight": "high"})

            # Check for apply button/form
            apply_btn = soup.find(["button", "a"], string=re.compile(r"apply", re.IGNORECASE))
            apply_form = soup.find("form")

            if active_found or apply_btn or apply_form:
                reason = f"Apply button/form found" if (apply_btn or apply_form) else f"Active signal: '{active_found[0]['value']}'"
                return LivenessResult(
                    url=url, final_url=final_url,
                    status=LivenessStatus.ACTIVE,
                    confidence="high",
                    reason=reason,
                    status_code=status_code,
                    signals=active_found,
                )

            # 6. Content length check — empty pages are likely expired
            content_length = len(body_text)
            if content_length < 300:
                return LivenessResult(
                    url=url, final_url=final_url,
                    status=LivenessStatus.EXPIRED,
                    confidence="medium",
                    reason=f"Page content very short ({content_length} chars) — likely expired or empty",
                    status_code=status_code,
                )

            # 7. Generic careers page redirect detection
            if _is_generic_careers_redirect(url, final_url):
                return LivenessResult(
                    url=url, final_url=final_url,
                    status=LivenessStatus.EXPIRED,
                    confidence="medium",
                    reason="Redirected to generic careers page (job no longer listed)",
                    status_code=status_code,
                )

            # 8. Unknown — couldn't determine
            return LivenessResult(
                url=url, final_url=final_url,
                status=LivenessStatus.UNKNOWN,
                confidence="low",
                reason="Could not determine liveness — manual verification recommended",
                status_code=status_code,
            )

        except requests.exceptions.ConnectionError:
            return LivenessResult(
                url=url,
                status=LivenessStatus.ERROR,
                confidence="high",
                reason="Connection refused — site may be down or URL invalid",
            )
        except requests.exceptions.Timeout:
            return LivenessResult(
                url=url,
                status=LivenessStatus.UNKNOWN,
                confidence="low",
                reason="Request timed out",
            )
        except Exception as e:
            log.warning(f"Liveness check failed for {url}: {e}")
            return LivenessResult(
                url=url,
                status=LivenessStatus.ERROR,
                confidence="low",
                reason=f"Unexpected error: {e}",
            )

    def check_batch(self, urls: List[str],
                    progress_callback=None) -> List[LivenessResult]:
        """Check multiple URLs, calling progress_callback(idx, total, url) per step."""
        results = []
        for i, url in enumerate(urls):
            if progress_callback:
                progress_callback(i + 1, len(urls), url)
            result = self.check(url)
            results.append(result)
            time.sleep(self.delay)
        return results

    def filter_active(self, urls: List[str]) -> Tuple[List[str], List[str]]:
        """
        Check a list of URLs and return (active_urls, expired_urls).
        Unknown URLs are included in active_urls (benefit of the doubt).
        """
        results = self.check_batch(urls)
        active = [r.url for r in results if r.status in (LivenessStatus.ACTIVE, LivenessStatus.UNKNOWN)]
        expired = [r.url for r in results if r.status == LivenessStatus.EXPIRED]
        return active, expired


def _is_generic_careers_redirect(original_url: str, final_url: str) -> bool:
    """Detect if a redirect went to a generic careers page (not the job itself)."""
    if original_url == final_url:
        return False

    original_path = _url_path_depth(original_url)
    final_path = _url_path_depth(final_url)

    # If we landed on a much shorter path, it's likely a generic page
    if final_path < original_path - 1:
        generic_indicators = ["/careers", "/jobs", "/openings", "/opportunities"]
        if any(final_url.rstrip("/").endswith(ind) for ind in generic_indicators):
            return True

    return False


def _url_path_depth(url: str) -> int:
    """Count path segments in a URL."""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    segments = [s for s in parsed.path.split("/") if s]
    return len(segments)


# ---------------------------------------------------------------------------
# Convenience functions
# ---------------------------------------------------------------------------

def check_url_liveness(url: str) -> LivenessResult:
    """Quick one-off liveness check."""
    checker = PostingLivenessChecker()
    return checker.check(url)


def filter_live_jobs(job_list, progress_callback=None):
    """
    Given a list of Job objects, return only those whose URLs are still active.
    Returns (live_jobs, expired_jobs).
    """
    from core.database.models import Job
    checker = PostingLivenessChecker()
    urls = [j.url for j in job_list]
    results = {r.url: r for r in checker.check_batch(urls, progress_callback)}

    live = [j for j in job_list if results.get(j.url, LivenessResult(j.url, LivenessStatus.UNKNOWN, "low", "")).is_active or
            results.get(j.url, LivenessResult(j.url, LivenessStatus.UNKNOWN, "low", "")).status == LivenessStatus.UNKNOWN]
    expired = [j for j in job_list if results.get(j.url, LivenessResult(j.url, LivenessStatus.UNKNOWN, "low", "")).is_expired]

    return live, expired
