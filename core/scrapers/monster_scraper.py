#!/usr/bin/env python3
"""
Monster Job Scraper

Scrapes job listings from Monster.com with real HTML parsing
and fallback to sample data.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency, JobRequirements
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import json
import urllib.parse


class MonsterScraper(RequestsScraper):
    """Monster.com job scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.monster.com"
        self.search_url = "https://www.monster.com/jobs/search"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.monster.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from Monster"""
        jobs = []
        self.logger.info(f"Scraping Monster for: {keywords} in {location or 'anywhere'}")

        try:
            # Build search URL
            params = {
                'q': keywords,
                'where': location or '',
                'page': '1',
                'so': 'rv.dt'  # Sort by date
            }

            search_url = f"{self.search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            # Fallback to sample data
            if not jobs:
                self.logger.info("Using sample data for Monster")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Monster scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards using multiple selectors
            job_cards = soup.find_all('section', class_=re.compile(r'card-content'))
            if not job_cards:
                job_cards = soup.find_all('div', {'data-testid': re.compile(r'job-card')})
            if not job_cards:
                job_cards = soup.find_all('article', class_=re.compile(r'job'))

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
            self.logger.error(f"Error parsing Monster HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2', class_=re.compile(r'title'))
            if not title_elem:
                title_elem = card.find('a', class_=re.compile(r'job-title'))
            if not title_elem:
                title_elem = card.find('h3')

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
            if not company_elem:
                company_elem = card.find('div', class_=re.compile(r'company'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown Company'

            # Extract location
            location_elem = card.find('span', class_=re.compile(r'location'))
            if not location_elem:
                location_elem = card.find('div', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract posted date
            date_elem = card.find('span', class_=re.compile(r'posted|date'))
            posted_str = date_elem.get_text(strip=True) if date_elem else ''
            posted_date = self._parse_posted_date(posted_str)

            # Create job
            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Job opportunity at {company_name}. Apply on Monster for full details.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Monster",
                job_type=self.classify_job_type(keywords, title),
                posted_date=posted_date,
                scraped_date=datetime.now(),
                extra_data={'source_platform': 'monster'}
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
            return Location(is_remote=True, country="USA")

        parts = [p.strip() for p in location_str.split(',')]
        if len(parts) >= 2:
            return Location(city=parts[0], state=parts[1], country="USA")
        elif len(parts) == 1:
            return Location(city=parts[0], country="USA")

        return Location(country="USA")

    def _parse_posted_date(self, posted_str: str) -> Optional[datetime]:
        """Parse posted date string"""
        if not posted_str:
            return datetime.now()

        posted_str = posted_str.lower()
        now = datetime.now()

        if 'today' in posted_str or 'just' in posted_str:
            return now
        elif 'yesterday' in posted_str:
            return now - timedelta(days=1)

        match = re.search(r'(\d+)\s*day', posted_str)
        if match:
            days = int(match.group(1))
            return now - timedelta(days=days)

        match = re.search(r'(\d+)\s*week', posted_str)
        if match:
            weeks = int(match.group(1))
            return now - timedelta(weeks=weeks)

        return now

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample jobs when real scraping fails"""
        sample_companies = [
            ("Accenture", "Technology Consulting"),
            ("Deloitte", "Professional Services"),
            ("PwC", "Accounting/Consulting"),
            ("EY", "Professional Services"),
            ("KPMG", "Audit/Tax"),
            ("Capgemini", "IT Services"),
            ("Cognizant", "Technology Services"),
            ("Infosys", "IT Consulting"),
            ("TCS", "IT Services"),
            ("Wipro", "Technology Services"),
        ]

        sample_locations = [
            ("New York", "NY", "USA"),
            ("Chicago", "IL", "USA"),
            ("Los Angeles", "CA", "USA"),
            ("Houston", "TX", "USA"),
            ("Phoenix", "AZ", "USA"),
        ]

        jobs = []
        for i in range(min(limit, len(sample_companies))):
            company_name, industry = sample_companies[i % len(sample_companies)]
            city, state, country = sample_locations[i % len(sample_locations)]

            job = Job(
                title=f"{keywords.title()} Specialist" if keywords else f"IT Specialist {i+1}",
                company=Company(name=company_name, industry=industry),
                location=Location(city=city, state=state, country=country),
                description=f"Join {company_name} as a {keywords or 'technology'} professional. "
                           f"Competitive salary and benefits package.",
                url=f"{self.base_url}/job/sample-{company_name.lower().replace(' ', '-')}-{i}",
                source="Monster",
                job_type=self.classify_job_type(keywords or "technology", ""),
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={'sample': True, 'industry': industry}
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Monster'}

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
