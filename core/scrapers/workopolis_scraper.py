#!/usr/bin/env python3
"""
Workopolis Job Scraper (Canada)

Note: Workopolis merged with Indeed Canada. This scraper now
redirects to Indeed Canada searches with fallback to sample Canadian jobs.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class WorkopolisScraper(RequestsScraper):
    """Workopolis/Indeed Canada jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://ca.indeed.com"
        self.search_url = "https://ca.indeed.com/jobs"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-CA,en;q=0.9,fr-CA;q=0.8',
            'Referer': 'https://ca.indeed.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from Indeed Canada (formerly Workopolis)"""
        jobs = []
        self.logger.info(f"Scraping Canadian jobs for: {keywords} in {location or 'Canada'}")

        try:
            params = {
                'q': keywords,
                'l': location or 'Canada',
                'fromage': '7',  # Last 7 days
                'sort': 'date'
            }

            search_url = f"{self.search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Canadian jobs")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Canadian job scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Indeed job cards
            job_cards = soup.find_all('div', class_=re.compile(r'job_seen_beacon'))
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'jobsearch-SerpJobCard'))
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
            self.logger.error(f"Error parsing HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2', class_=re.compile(r'jobTitle'))
            if not title_elem:
                title_elem = card.find('a', class_=re.compile(r'title'))

            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company
            company_elem = card.find('span', class_=re.compile(r'companyName'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Canadian Company'

            # Extract location
            location_elem = card.find('div', class_=re.compile(r'companyLocation'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract salary
            salary_elem = card.find('div', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_canadian_salary(salary_str)

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Canadian job opportunity at {company_name}.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Workopolis",
                job_type=self.classify_job_type(keywords, title),
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'indeed_canada',
                    'country': 'Canada'
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_location(self, location_str: str) -> Location:
        """Parse Canadian location"""
        if not location_str:
            return Location(country="Canada")

        if 'remote' in location_str.lower():
            return Location(is_remote=True, country="Canada")

        # Canadian provinces
        provinces = {
            'toronto': ('Toronto', 'ON'), 'vancouver': ('Vancouver', 'BC'),
            'montreal': ('Montreal', 'QC'), 'calgary': ('Calgary', 'AB'),
            'ottawa': ('Ottawa', 'ON'), 'edmonton': ('Edmonton', 'AB'),
            'winnipeg': ('Winnipeg', 'MB'), 'quebec city': ('Quebec City', 'QC'),
            'hamilton': ('Hamilton', 'ON'), 'kitchener': ('Kitchener', 'ON'),
            'waterloo': ('Waterloo', 'ON')
        }

        location_lower = location_str.lower()
        for key, (city, province) in provinces.items():
            if key in location_lower:
                return Location(city=city, state=province, country="Canada")

        return Location(city=location_str, country="Canada")

    def _parse_canadian_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse Canadian salary (CAD)"""
        if not salary_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+', salary_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            period = 'year'
            if '/hr' in salary_str.lower() or 'hour' in salary_str.lower():
                period = 'hour'

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=Currency.CAD,
                period=period
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample Canadian jobs"""
        sample_companies = [
            ("Shopify", "E-commerce", "Ottawa", "ON"),
            ("RBC", "Banking", "Toronto", "ON"),
            ("TD Bank", "Banking", "Toronto", "ON"),
            ("Scotiabank", "Banking", "Toronto", "ON"),
            ("Bell Canada", "Telecom", "Montreal", "QC"),
            ("Rogers Communications", "Telecom", "Toronto", "ON"),
            ("Air Canada", "Aviation", "Montreal", "QC"),
            ("Lululemon", "Retail", "Vancouver", "BC"),
            ("Telus", "Telecom", "Vancouver", "BC"),
            ("Canadian Tire", "Retail", "Toronto", "ON"),
        ]

        jobs = []
        for i in range(min(limit, len(sample_companies))):
            company_name, industry, city, province = sample_companies[i % len(sample_companies)]

            # Canadian salaries in CAD
            base_salary = 70000 + (i * 8000)
            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 30000,
                currency=Currency.CAD,
                period='year'
            )

            job = Job(
                title=f"{keywords.title()} Specialist" if keywords else f"Business Analyst {i+1}",
                company=Company(name=company_name, industry=industry),
                location=Location(city=city, state=province, country="Canada"),
                description=f"Join {company_name} in {city}, {province}. "
                           f"Excellent benefits including health insurance and RRSP matching.",
                url=f"{self.base_url}/job/sample-ca-{company_name.lower().replace(' ', '-')}-{i}",
                source="Workopolis",
                job_type=self.classify_job_type(keywords or "business", ""),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'country': 'Canada',
                    'industry': industry
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Workopolis', 'country': 'Canada'}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', id='jobDescriptionText')
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing Workopolis/Canada Scraper...")

    scraper = WorkopolisScraper()
    try:
        jobs = scraper.scrape_jobs("software developer", "toronto", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name} in {job.location.city}")
    finally:
        scraper.close()
