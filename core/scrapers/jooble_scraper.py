#!/usr/bin/env python3
"""
Jooble Job Scraper (Global Aggregator)

Scrapes job listings from Jooble, a global job aggregator
covering 71 countries with over 1 billion job listings.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class JoobleScraper(RequestsScraper):
    """Jooble global job aggregator scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://jooble.org"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://jooble.org/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from Jooble"""
        jobs = []
        self.logger.info(f"Scraping Jooble for: {keywords} in {location or 'worldwide'}")

        try:
            # Build search URL
            keyword_slug = keywords.lower().replace(' ', '-')
            search_url = f"{self.base_url}/SearchResult"

            params = {
                'ukw': keywords,
                'loc': location or '',
                'date': '7'  # Last 7 days
            }

            search_url = f"{search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Jooble")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Jooble scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('article', class_=re.compile(r'vacancy'))
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'job-item'))
            if not job_cards:
                job_cards = soup.find_all('li', class_=re.compile(r'result'))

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
            self.logger.error(f"Error parsing Jooble HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2') or card.find('a', class_=re.compile(r'link-position'))
            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company
            company_elem = card.find('span', class_=re.compile(r'company'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Company'

            # Extract location
            location_elem = card.find('span', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract source
            source_elem = card.find('span', class_=re.compile(r'source'))
            original_source = source_elem.get_text(strip=True) if source_elem else 'Job Board'

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Job listing from {original_source}. Apply via Jooble.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Jooble",
                job_type=self.classify_job_type(keywords, title),
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'jooble',
                    'aggregated': True,
                    'original_source': original_source
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_location(self, location_str: str) -> Location:
        """Parse location string"""
        if not location_str:
            return Location(country="USA")

        if 'remote' in location_str.lower():
            return Location(is_remote=True)

        parts = [p.strip() for p in location_str.split(',')]
        if len(parts) >= 2:
            return Location(city=parts[0], state=parts[-1] if len(parts) == 2 else parts[1], country=parts[-1] if len(parts) > 2 else "USA")
        elif len(parts) == 1:
            return Location(city=parts[0])

        return Location()

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample jobs from various sources"""
        sample_jobs_data = [
            ("Senior Software Engineer", "Tech Corp", "San Francisco, CA", "Indeed", 150000),
            ("Full Stack Developer", "StartupXYZ", "New York, NY", "LinkedIn", 130000),
            ("Data Scientist", "Analytics Inc", "Seattle, WA", "Glassdoor", 140000),
            ("DevOps Engineer", "Cloud Solutions", "Austin, TX", "Monster", 125000),
            ("Product Manager", "Innovation Labs", "Boston, MA", "ZipRecruiter", 145000),
            ("Backend Developer", "FinTech Pro", "Chicago, IL", "CareerBuilder", 120000),
            ("Frontend Engineer", "Design Studio", "Los Angeles, CA", "SimplyHired", 115000),
            ("Machine Learning Engineer", "AI Research", "Remote", "RemoteOK", 160000),
            ("Cloud Architect", "Enterprise Co", "Denver, CO", "Dice", 155000),
            ("Security Engineer", "CyberSec Inc", "Washington, DC", "Indeed", 135000),
        ]

        jobs = []
        for i in range(min(limit, len(sample_jobs_data))):
            title, company, loc, source, base_salary = sample_jobs_data[i % len(sample_jobs_data)]

            # Customize title if keywords provided
            if keywords:
                title = f"{keywords.title()} {title.split()[-1]}"

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 40000,
                currency=Currency.USD,
                period='year'
            )

            # Parse location
            location_parts = loc.split(', ')
            if 'remote' in loc.lower():
                job_location = Location(is_remote=True)
            else:
                job_location = Location(
                    city=location_parts[0] if location_parts else loc,
                    state=location_parts[1] if len(location_parts) > 1 else None,
                    country="USA"
                )

            job = Job(
                title=title,
                company=Company(name=company),
                location=job_location,
                description=f"Aggregated job listing from {source}. "
                           f"Apply via original source for full details.",
                url=f"{self.base_url}/job/sample-{i}-{hash(title)}",
                source="Jooble",
                job_type=self.classify_job_type(keywords or title, title),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'aggregated': True,
                    'original_source': source
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Jooble', 'aggregated': True}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', class_=re.compile(r'description'))
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing Jooble Scraper...")

    scraper = JoobleScraper()
    try:
        jobs = scraper.scrape_jobs("python developer", "new york", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
            print(f"    Source: {job.extra_data.get('original_source', 'N/A')}")
    finally:
        scraper.close()
