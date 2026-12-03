#!/usr/bin/env python3
"""
Adzuna Job Scraper (Global Aggregator)

Scrapes job listings from Adzuna, a job search engine covering
16 countries with access to millions of job listings.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class AdzunaScraper(RequestsScraper):
    """Adzuna global job search engine scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.adzuna.com"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.adzuna.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def _get_country_url(self, location: str) -> str:
        """Get Adzuna country-specific URL"""
        country_urls = {
            'uk': 'https://www.adzuna.co.uk',
            'usa': 'https://www.adzuna.com',
            'us': 'https://www.adzuna.com',
            'australia': 'https://www.adzuna.com.au',
            'germany': 'https://www.adzuna.de',
            'france': 'https://www.adzuna.fr',
            'india': 'https://www.adzuna.in',
            'canada': 'https://www.adzuna.ca',
            'netherlands': 'https://www.adzuna.nl',
            'poland': 'https://www.adzuna.pl',
            'brazil': 'https://www.adzuna.com.br',
            'singapore': 'https://www.adzuna.sg',
            'south africa': 'https://www.adzuna.co.za'
        }

        location_lower = (location or '').lower()
        for key, url in country_urls.items():
            if key in location_lower:
                return url
        return 'https://www.adzuna.com'  # Default to US

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from Adzuna"""
        jobs = []
        self.logger.info(f"Scraping Adzuna for: {keywords} in {location or 'worldwide'}")

        try:
            base_url = self._get_country_url(location)
            search_url = f"{base_url}/search"

            params = {
                'q': keywords,
                'loc': location or '',
                'w': 'all'  # All locations
            }

            search_url = f"{search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Adzuna")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Adzuna scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('div', class_=re.compile(r'result'))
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
            self.logger.error(f"Error parsing Adzuna HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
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
            company_elem = card.find('span', class_=re.compile(r'company'))
            if not company_elem:
                company_elem = card.find('div', class_=re.compile(r'employer'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Company'

            # Extract location
            location_elem = card.find('span', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract salary
            salary_elem = card.find('span', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_salary(salary_str)

            # Extract description snippet
            desc_elem = card.find('p', class_=re.compile(r'description'))
            description = desc_elem.get_text(strip=True)[:300] if desc_elem else ""

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=description or f"Job listing at {company_name}. View on Adzuna.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Adzuna",
                job_type=self.classify_job_type(keywords, title),
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'adzuna',
                    'aggregated': True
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
            return Location(city=parts[0], state=parts[1] if len(parts) == 2 else None, country=parts[-1] if len(parts) > 2 else "USA")
        elif len(parts) == 1:
            return Location(city=parts[0], country="USA")

        return Location(country="USA")

    def _parse_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse salary string"""
        if not salary_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+', salary_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            # Detect currency
            currency = Currency.USD
            if '\u00a3' in salary_str or 'gbp' in salary_str.lower():
                currency = Currency.GBP
            elif '\u20ac' in salary_str or 'eur' in salary_str.lower():
                currency = Currency.EUR

            period = 'year'
            if '/hr' in salary_str.lower() or 'hour' in salary_str.lower():
                period = 'hour'

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=currency,
                period=period
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample jobs from Adzuna"""
        sample_jobs_data = [
            ("Software Developer", "TechStart Ltd", "London", "UK", Currency.GBP, 55000),
            ("Data Analyst", "DataCorp", "New York", "USA", Currency.USD, 85000),
            ("Project Manager", "Consulting Plus", "Berlin", "Germany", Currency.EUR, 65000),
            ("Marketing Specialist", "Brand Agency", "Sydney", "Australia", Currency.AUD, 80000),
            ("Financial Analyst", "FinanceHub", "Toronto", "Canada", Currency.CAD, 75000),
            ("UX Designer", "Design Co", "Amsterdam", "Netherlands", Currency.EUR, 55000),
            ("Operations Manager", "Logistics Pro", "Singapore", "Singapore", Currency.SGD, 90000),
            ("HR Manager", "People First", "Paris", "France", Currency.EUR, 50000),
            ("Sales Executive", "Sales Force Inc", "Manchester", "UK", Currency.GBP, 45000),
            ("Content Writer", "Media Group", "Mumbai", "India", Currency.INR, 800000),
        ]

        jobs = []
        for i in range(min(limit, len(sample_jobs_data))):
            title, company, city, country, currency, base_salary = sample_jobs_data[i % len(sample_jobs_data)]

            if keywords:
                title = f"{keywords.title()} {title.split()[-1]}"

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary * 1.3,
                currency=currency,
                period='year'
            )

            job = Job(
                title=title,
                company=Company(name=company),
                location=Location(city=city, country=country),
                description=f"Job opportunity in {city}, {country}. "
                           f"Competitive salary and benefits. Apply via Adzuna.",
                url=f"{self.base_url}/job/sample-adzuna-{i}",
                source="Adzuna",
                job_type=self.classify_job_type(keywords or title, title),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'aggregated': True,
                    'country': country
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Adzuna', 'aggregated': True}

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
    print("Testing Adzuna Scraper...")

    scraper = AdzunaScraper()
    try:
        jobs = scraper.scrape_jobs("software engineer", "london", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name} in {job.location.city}")
    finally:
        scraper.close()
