#!/usr/bin/env python3
"""
Guru.com Job Scraper

Scrapes freelance jobs from Guru.com with HTML parsing
and fallback to sample data.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class GuruScraper(RequestsScraper):
    """Guru.com freelance platform scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.guru.com"
        self.search_url = "https://www.guru.com/d/jobs"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.guru.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape freelance jobs from Guru"""
        jobs = []
        self.logger.info(f"Scraping Guru for: {keywords}")

        try:
            params = {
                'q': keywords,
                'page': '1'
            }

            search_url = f"{self.search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Guru")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Guru scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('div', class_=re.compile(r'jobRecord'))
            if not job_cards:
                job_cards = soup.find_all('article', class_=re.compile(r'job'))
            if not job_cards:
                job_cards = soup.find_all('li', class_=re.compile(r'listing'))

            for card in job_cards[:limit]:
                try:
                    job = self._parse_job_card(card, keywords)
                    if job:
                        jobs.append(job)
                        self.stats['jobs_scraped'] += 1
                except Exception as e:
                    self.logger.debug(f"Error parsing job card: {e}")
                    continue

        except ImportError:
            self.logger.warning("BeautifulSoup not available")
        except Exception as e:
            self.logger.error(f"Error parsing Guru HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2') or card.find('a', class_=re.compile(r'jobTitle'))
            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract employer info
            employer_elem = card.find('span', class_=re.compile(r'employer'))
            employer_name = employer_elem.get_text(strip=True) if employer_elem else 'Guru Client'

            # Extract budget
            budget_elem = card.find('span', class_=re.compile(r'budget|price'))
            budget_str = budget_elem.get_text(strip=True) if budget_elem else ''
            salary = self._parse_budget(budget_str)

            # Extract description snippet
            desc_elem = card.find('div', class_=re.compile(r'description|details'))
            description = desc_elem.get_text(strip=True)[:300] if desc_elem else ""

            # Extract skills
            skills_elems = card.find_all('span', class_=re.compile(r'skill'))
            skills = [s.get_text(strip=True) for s in skills_elems[:5]] if skills_elems else []

            job = Job(
                title=title,
                company=Company(name=employer_name),
                location=Location(is_remote=True, country="Global"),
                description=description or f"Freelance opportunity: {title}",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Guru",
                job_type=JobType.FREELANCE,
                employment_type="contract",
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'guru',
                    'skills': skills,
                    'remote': True
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_budget(self, budget_str: str) -> Optional[Salary]:
        """Parse budget/rate string"""
        if not budget_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+', budget_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            # Determine if hourly or fixed
            period = 'project'
            if '/hr' in budget_str.lower() or 'hour' in budget_str.lower():
                period = 'hour'

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=Currency.USD,
                period=period
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample Guru freelance jobs"""
        sample_projects = [
            ("WordPress Website Development", 500, 2000, "hour"),
            ("Logo and Brand Identity Design", 300, 1500, "project"),
            ("Mobile App UI/UX Design", 1000, 5000, "project"),
            ("Content Writing - Blog Posts", 50, 150, "project"),
            ("Data Entry and Research", 15, 30, "hour"),
            ("Virtual Assistant Services", 20, 40, "hour"),
            ("SEO Optimization Project", 500, 2500, "project"),
            ("Video Editing and Production", 30, 75, "hour"),
            ("Social Media Management", 500, 1500, "project"),
            ("Translation Services", 25, 50, "hour"),
        ]

        jobs = []
        for i in range(min(limit, len(sample_projects))):
            project_name, min_budget, max_budget, period = sample_projects[i % len(sample_projects)]

            salary = Salary(
                min_amount=min_budget,
                max_amount=max_budget,
                currency=Currency.USD,
                period=period
            )

            job = Job(
                title=f"{keywords.title()} - {project_name}" if keywords else project_name,
                company=Company(name=f"Guru Employer {i+1}"),
                location=Location(is_remote=True, country="Global"),
                description=f"Freelance project: {project_name}. "
                           f"Looking for skilled {keywords or 'freelancer'} professional.",
                url=f"{self.base_url}/jobs/sample-{i}",
                source="Guru",
                job_type=JobType.FREELANCE,
                employment_type="contract",
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'remote': True,
                    'budget_type': period
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Guru'}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', class_=re.compile(r'description'))
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

                skills_elems = soup.find_all('span', class_=re.compile(r'skill'))
                if skills_elems:
                    details['required_skills'] = [s.get_text(strip=True) for s in skills_elems]

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing Guru Scraper...")

    scraper = GuruScraper()
    try:
        jobs = scraper.scrape_jobs("web development", "", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title}")
            if job.salary:
                print(f"    Budget: ${job.salary.min_amount}-${job.salary.max_amount} ({job.salary.period})")
    finally:
        scraper.close()
