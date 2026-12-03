#!/usr/bin/env python3
"""
ZipRecruiter Job Scraper

Scrapes job listings from ZipRecruiter with HTML parsing
and fallback to sample data.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class ZipRecruiterScraper(RequestsScraper):
    """ZipRecruiter job scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.ziprecruiter.com"
        self.search_url = "https://www.ziprecruiter.com/jobs-search"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.ziprecruiter.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from ZipRecruiter"""
        jobs = []
        self.logger.info(f"Scraping ZipRecruiter for: {keywords} in {location or 'anywhere'}")

        try:
            params = {
                'search': keywords,
                'location': location or 'Remote',
                'radius': '25',
                'days': '7'
            }

            search_url = f"{self.search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for ZipRecruiter")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"ZipRecruiter scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards using multiple selectors
            job_cards = soup.find_all('article', class_=re.compile(r'job_result'))
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'job_content'))
            if not job_cards:
                job_cards = soup.find_all('li', class_=re.compile(r'job-listing'))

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
            self.logger.error(f"Error parsing ZipRecruiter HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2', class_=re.compile(r'title'))
            if not title_elem:
                title_elem = card.find('a', class_=re.compile(r'job_link'))
            if not title_elem:
                title_elem = card.find('span', class_=re.compile(r'title'))

            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company
            company_elem = card.find('a', class_=re.compile(r'company'))
            if not company_elem:
                company_elem = card.find('span', class_=re.compile(r'company'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown Company'

            # Extract location
            location_elem = card.find('span', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract salary
            salary_elem = card.find('span', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_salary(salary_str)

            # Extract posted date
            date_elem = card.find('span', class_=re.compile(r'posted|days'))
            posted_str = date_elem.get_text(strip=True) if date_elem else ''
            posted_date = self._parse_posted_date(posted_str)

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Job opportunity at {company_name}. Apply on ZipRecruiter for full details.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="ZipRecruiter",
                job_type=self.classify_job_type(keywords, title),
                salary=salary,
                posted_date=posted_date,
                scraped_date=datetime.now(),
                extra_data={'source_platform': 'ziprecruiter'}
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

    def _parse_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse salary string"""
        if not salary_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+(?:\.\d+)?', salary_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            if 'k' in salary_str.lower():
                amounts = [a * 1000 if a < 1000 else a for a in amounts]

            period = 'year'
            if '/hr' in salary_str.lower() or 'hour' in salary_str.lower():
                period = 'hour'

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=Currency.USD,
                period=period
            )
        except Exception:
            return None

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
            return now - timedelta(days=int(match.group(1)))

        match = re.search(r'(\d+)\s*week', posted_str)
        if match:
            return now - timedelta(weeks=int(match.group(1)))

        return now

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample jobs when real scraping fails"""
        sample_companies = [
            ("Amazon", "E-commerce/Cloud"),
            ("Microsoft", "Technology"),
            ("Apple", "Technology"),
            ("Google", "Technology"),
            ("Meta", "Social Media"),
            ("Netflix", "Entertainment"),
            ("Uber", "Transportation"),
            ("Airbnb", "Hospitality Tech"),
            ("Spotify", "Music Tech"),
            ("Stripe", "Fintech"),
        ]

        sample_locations = [
            ("San Francisco", "CA", "USA"),
            ("New York", "NY", "USA"),
            ("Seattle", "WA", "USA"),
            ("Austin", "TX", "USA"),
            ("Denver", "CO", "USA"),
        ]

        jobs = []
        for i in range(min(limit, len(sample_companies))):
            company_name, industry = sample_companies[i % len(sample_companies)]
            city, state, country = sample_locations[i % len(sample_locations)]

            base_salary = 75000 + (i * 8000)
            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 40000,
                currency=Currency.USD,
                period='year'
            )

            job = Job(
                title=f"{keywords.title()} Specialist" if keywords else f"Professional {i+1}",
                company=Company(name=company_name, industry=industry),
                location=Location(city=city, state=state, country=country),
                description=f"Join {company_name} as a {keywords or 'professional'}. "
                           f"Competitive compensation and excellent benefits.",
                url=f"{self.base_url}/job/sample-{company_name.lower().replace(' ', '-')}-{i}",
                source="ZipRecruiter",
                job_type=self.classify_job_type(keywords or "general", ""),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={'sample': True, 'industry': industry}
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'ZipRecruiter'}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', class_=re.compile(r'job_description'))
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing ZipRecruiter Scraper...")

    scraper = ZipRecruiterScraper()
    try:
        jobs = scraper.scrape_jobs("python developer", "San Francisco", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
    finally:
        scraper.close()
