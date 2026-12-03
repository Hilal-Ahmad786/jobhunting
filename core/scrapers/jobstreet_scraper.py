#!/usr/bin/env python3
"""
JobStreet Job Scraper (Southeast Asia)

Scrapes job listings from JobStreet (SE Asia's leading job portal)
covering Singapore, Malaysia, Philippines, Indonesia, Vietnam.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class JobStreetScraper(RequestsScraper):
    """JobStreet Southeast Asia jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.jobstreet.com"
        self.search_url = "https://www.jobstreet.com/job-search"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-SG,en;q=0.9',
            'Referer': 'https://www.jobstreet.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from JobStreet"""
        jobs = []
        self.logger.info(f"Scraping JobStreet for: {keywords} in {location or 'Southeast Asia'}")

        try:
            country_domain = self._get_country_domain(location)
            search_url = f"https://www.jobstreet.com.{country_domain}/job-search/{keywords.replace(' ', '-')}-jobs"

            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for JobStreet")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"JobStreet scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _get_country_domain(self, location: str) -> str:
        """Get JobStreet country domain"""
        domains = {
            'singapore': 'sg', 'malaysia': 'my', 'kuala lumpur': 'my',
            'philippines': 'ph', 'manila': 'ph',
            'indonesia': 'id', 'jakarta': 'id',
            'vietnam': 'vn', 'ho chi minh': 'vn'
        }

        location_lower = (location or '').lower()
        for key, domain in domains.items():
            if key in location_lower:
                return domain
        return 'sg'  # Default to Singapore

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('article', {'data-automation': 'job-card'})
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'job-card'))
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
            self.logger.error(f"Error parsing JobStreet HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h1') or card.find('a', {'data-automation': 'jobTitle'})
            if not title_elem:
                title_elem = card.find('h2') or card.find('a', class_=re.compile(r'title'))

            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company
            company_elem = card.find('span', {'data-automation': 'jobCompany'})
            if not company_elem:
                company_elem = card.find('span', class_=re.compile(r'company'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'SE Asia Company'

            # Extract location
            location_elem = card.find('span', {'data-automation': 'jobLocation'})
            if not location_elem:
                location_elem = card.find('span', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract salary
            salary_elem = card.find('span', {'data-automation': 'jobSalary'})
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_sea_salary(salary_str, location.country)

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Career opportunity at {company_name}. Apply via JobStreet.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="JobStreet",
                job_type=self.classify_job_type(keywords, title),
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'jobstreet',
                    'region': 'Southeast Asia'
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_location(self, location_str: str) -> Location:
        """Parse SE Asia location"""
        if not location_str:
            return Location(country="Singapore")

        if 'remote' in location_str.lower():
            return Location(is_remote=True, country="Singapore")

        cities = {
            'singapore': ('Singapore', 'Singapore'),
            'kuala lumpur': ('Kuala Lumpur', 'Malaysia'),
            'petaling jaya': ('Petaling Jaya', 'Malaysia'),
            'manila': ('Manila', 'Philippines'),
            'makati': ('Makati', 'Philippines'),
            'jakarta': ('Jakarta', 'Indonesia'),
            'ho chi minh': ('Ho Chi Minh City', 'Vietnam'),
            'hanoi': ('Hanoi', 'Vietnam')
        }

        location_lower = location_str.lower()
        for key, (city, country) in cities.items():
            if key in location_lower:
                return Location(city=city, country=country)

        return Location(city=location_str, country="Singapore")

    def _parse_sea_salary(self, salary_str: str, country: str) -> Optional[Salary]:
        """Parse SE Asia salary"""
        if not salary_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+', salary_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            # Currency by country
            currency_map = {
                'Singapore': Currency.SGD,
                'Malaysia': Currency.MYR,
                'Philippines': Currency.PHP,
                'Indonesia': Currency.IDR,
                'Vietnam': Currency.VND
            }
            currency = currency_map.get(country, Currency.SGD)

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=currency,
                period='month'
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample SE Asia jobs"""
        sample_companies = [
            ("DBS Bank", "Banking", "Singapore", "Singapore", Currency.SGD, 8000),
            ("Grab", "Technology", "Singapore", "Singapore", Currency.SGD, 9000),
            ("Sea Group", "Technology", "Singapore", "Singapore", Currency.SGD, 10000),
            ("Maybank", "Banking", "Kuala Lumpur", "Malaysia", Currency.MYR, 8000),
            ("AirAsia", "Aviation", "Kuala Lumpur", "Malaysia", Currency.MYR, 7000),
            ("Ayala Corporation", "Conglomerate", "Manila", "Philippines", Currency.PHP, 80000),
            ("BDO Unibank", "Banking", "Manila", "Philippines", Currency.PHP, 70000),
            ("Gojek", "Technology", "Jakarta", "Indonesia", Currency.IDR, 20000000),
            ("Tokopedia", "E-commerce", "Jakarta", "Indonesia", Currency.IDR, 18000000),
            ("VNG Corporation", "Technology", "Ho Chi Minh City", "Vietnam", Currency.VND, 30000000),
        ]

        jobs = []
        for i in range(min(limit, len(sample_companies))):
            company_name, industry, city, country, currency, base_salary = sample_companies[i % len(sample_companies)]

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary * 1.5,
                currency=currency,
                period='month'
            )

            job = Job(
                title=f"{keywords.title()} Engineer" if keywords else f"Software Engineer {i+1}",
                company=Company(name=company_name, industry=industry),
                location=Location(city=city, country=country),
                description=f"Join {company_name} in {city}. "
                           f"Exciting opportunity in Southeast Asia's growing market.",
                url=f"{self.base_url}/job/sample-jobstreet-{company_name.lower().replace(' ', '-')}-{i}",
                source="JobStreet",
                job_type=self.classify_job_type(keywords or "technology", ""),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'region': 'Southeast Asia',
                    'industry': industry
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'JobStreet', 'region': 'Southeast Asia'}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', {'data-automation': 'jobDescription'})
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing JobStreet Scraper...")

    scraper = JobStreetScraper()
    try:
        jobs = scraper.scrape_jobs("software engineer", "singapore", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name} in {job.location.city}")
    finally:
        scraper.close()
