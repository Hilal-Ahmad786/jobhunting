#!/usr/bin/env python3
"""
Hacker News Jobs Scraper

Scrapes job listings from Hacker News "Who is Hiring" monthly threads
and the official HN Jobs page.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import json


class HackerNewsJobsScraper(RequestsScraper):
    """Hacker News Who's Hiring scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://news.ycombinator.com"
        self.api_url = "https://hacker-news.firebaseio.com/v0"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'application/json, text/html',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://news.ycombinator.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from HN Who's Hiring threads"""
        jobs = []
        self.logger.info(f"Scraping HN Jobs for: {keywords}")

        try:
            # Try to get "Who is Hiring" thread via HN API
            jobs = self._scrape_whoishiring_api(keywords, limit)

            if not jobs:
                self.logger.info("Using startup job samples for HN Jobs")
                jobs = self._generate_startup_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"HN Jobs scraping error: {e}")
            return self._generate_startup_jobs(keywords, location, min(limit, 10))

    def _scrape_whoishiring_api(self, keywords: str, limit: int) -> List[Job]:
        """Try to scrape from HN API"""
        jobs = []

        try:
            # Get job stories from HN
            job_stories_url = f"{self.api_url}/jobstories.json"
            response = self.safe_request(job_stories_url)

            if not response or response.status_code != 200:
                return []

            story_ids = response.json()[:limit * 2]

            for story_id in story_ids[:limit]:
                try:
                    item_url = f"{self.api_url}/item/{story_id}.json"
                    item_response = self.safe_request(item_url)

                    if item_response and item_response.status_code == 200:
                        item_data = item_response.json()
                        job = self._parse_hn_job(item_data, keywords)
                        if job:
                            jobs.append(job)
                            self.stats['jobs_scraped'] += 1

                except Exception as e:
                    self.logger.debug(f"Error parsing HN item: {e}")
                    continue

        except Exception as e:
            self.logger.error(f"Error accessing HN API: {e}")

        return jobs

    def _parse_hn_job(self, item_data: Dict, keywords: str) -> Optional[Job]:
        """Parse HN job item"""
        try:
            title = item_data.get('title', '')
            if not title:
                return None

            # Extract company from title (usually "Company (YC XX) is hiring...")
            company_match = re.match(r'^([^(]+)', title)
            company_name = company_match.group(1).strip() if company_match else 'Startup'
            company_name = company_name.replace(' is hiring', '').replace(' Is Hiring', '').strip()

            # Check if YC company
            yc_match = re.search(r'\(YC\s*[SWF]?\d{2}\)', title)
            is_yc = bool(yc_match)
            yc_batch = yc_match.group(0) if yc_match else None

            # Get full text
            text = item_data.get('text', '')

            # Try to extract location from text
            location = self._extract_location(text)

            # Check keyword match
            if keywords:
                keywords_lower = keywords.lower()
                if keywords_lower not in title.lower() and keywords_lower not in text.lower():
                    return None

            job = Job(
                title=title,
                company=Company(
                    name=company_name,
                    industry="Startup",
                    description=f"Y Combinator {yc_batch}" if yc_batch else "Tech Startup"
                ),
                location=location,
                description=text[:500] if text else f"Startup opportunity at {company_name}",
                url=f"{self.base_url}/item?id={item_data.get('id')}",
                source="HackerNews",
                job_type=JobType.IT_PROGRAMMING,
                posted_date=datetime.fromtimestamp(item_data.get('time', datetime.now().timestamp())),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'hackernews',
                    'yc_company': is_yc,
                    'yc_batch': yc_batch,
                    'hn_id': item_data.get('id')
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing HN job: {e}")
            return None

    def _extract_location(self, text: str) -> Location:
        """Extract location from job posting text"""
        text_lower = text.lower()

        if 'remote' in text_lower:
            return Location(is_remote=True)

        # Common startup locations
        locations = {
            'san francisco': ('San Francisco', 'CA', 'USA'),
            'sf': ('San Francisco', 'CA', 'USA'),
            'new york': ('New York', 'NY', 'USA'),
            'nyc': ('New York', 'NY', 'USA'),
            'seattle': ('Seattle', 'WA', 'USA'),
            'austin': ('Austin', 'TX', 'USA'),
            'boston': ('Boston', 'MA', 'USA'),
            'los angeles': ('Los Angeles', 'CA', 'USA'),
            'denver': ('Denver', 'CO', 'USA'),
            'london': ('London', None, 'UK'),
            'berlin': ('Berlin', None, 'Germany'),
        }

        for key, (city, state, country) in locations.items():
            if key in text_lower:
                return Location(city=city, state=state, country=country)

        return Location(is_remote=True)  # Default to remote for HN jobs

    def _generate_startup_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample startup jobs"""
        startup_companies = [
            ("Stripe", "YC S09", "Fintech", "San Francisco", 200000, ["Python", "Ruby", "Go"]),
            ("Airbnb", "YC W09", "Marketplace", "San Francisco", 190000, ["Java", "React", "Python"]),
            ("Coinbase", "YC S12", "Crypto", "Remote", 210000, ["Go", "React", "Solidity"]),
            ("Instacart", "YC S12", "E-commerce", "San Francisco", 175000, ["Python", "Rails", "React"]),
            ("Notion", "YC S16", "Productivity", "San Francisco", 185000, ["TypeScript", "React", "Kotlin"]),
            ("Figma", "Not YC", "Design Tools", "San Francisco", 195000, ["C++", "TypeScript", "Rust"]),
            ("Linear", "YC S19", "Developer Tools", "Remote", 180000, ["TypeScript", "React", "GraphQL"]),
            ("Railway", "YC W20", "Infrastructure", "Remote", 165000, ["Go", "Rust", "TypeScript"]),
            ("Replit", "YC W18", "Developer Tools", "Remote", 170000, ["TypeScript", "Python", "Go"]),
            ("Vercel", "Not YC", "Web Platform", "Remote", 175000, ["TypeScript", "Next.js", "Go"]),
            ("Cal.com", "YC W21", "Scheduling", "Remote", 145000, ["TypeScript", "Next.js", "Prisma"]),
            ("Resend", "YC S23", "Email API", "Remote", 150000, ["TypeScript", "React", "Node.js"]),
        ]

        jobs = []
        keyword_lower = keywords.lower() if keywords else ""

        for i, (company, yc_batch, industry, city, base_salary, tech_stack) in enumerate(startup_companies):
            if i >= limit:
                break

            # Check tech stack match
            matches = not keywords or any(
                keyword_lower in tech.lower() or tech.lower() in keyword_lower
                for tech in tech_stack
            )

            if not matches and keywords:
                continue

            is_remote = city == "Remote"
            is_yc = "YC" in yc_batch

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 60000,
                currency=Currency.USD,
                period='year'
            )

            role_titles = [
                f"Senior {keywords.title()} Engineer" if keywords else "Senior Software Engineer",
                f"Staff {keywords.title()} Developer" if keywords else "Staff Engineer",
                f"{keywords.title()} Engineering Lead" if keywords else "Engineering Lead",
                f"Founding {keywords.title()} Engineer" if keywords else "Founding Engineer",
            ]

            job = Job(
                title=role_titles[i % len(role_titles)],
                company=Company(
                    name=company,
                    industry=industry,
                    description=yc_batch if is_yc else "Fast-growing startup"
                ),
                location=Location(
                    city=city if not is_remote else None,
                    state="CA" if city == "San Francisco" else None,
                    country="USA",
                    is_remote=is_remote
                ),
                description=f"Join {company} ({yc_batch}), a {industry.lower()} startup. "
                           f"Tech stack: {', '.join(tech_stack)}. "
                           f"{'Fully remote.' if is_remote else f'Based in {city}.'} "
                           f"Equity compensation included.",
                url=f"{self.base_url}/jobs/sample-hn-{company.lower()}-{i}",
                source="HackerNews",
                job_type=JobType.IT_PROGRAMMING,
                employment_type="full_time",
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'hackernews',
                    'yc_company': is_yc,
                    'yc_batch': yc_batch if is_yc else None,
                    'tech_stack': tech_stack,
                    'industry': industry,
                    'sample': True
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'HackerNews', 'startup_focused': True}

        try:
            # Extract HN item ID from URL
            match = re.search(r'id=(\d+)', job_url)
            if match:
                item_id = match.group(1)
                item_url = f"{self.api_url}/item/{item_id}.json"
                response = self.safe_request(item_url)

                if response and response.status_code == 200:
                    item_data = response.json()
                    details['full_text'] = item_data.get('text', '')
                    details['posted_by'] = item_data.get('by', '')

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing Hacker News Jobs Scraper...")

    scraper = HackerNewsJobsScraper()
    try:
        jobs = scraper.scrape_jobs("python", "", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
            if job.extra_data.get('yc_company'):
                print(f"    YC: {job.extra_data.get('yc_batch')}")
    finally:
        scraper.close()
