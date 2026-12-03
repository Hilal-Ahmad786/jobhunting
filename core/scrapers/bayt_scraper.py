#!/usr/bin/env python3
"""
Bayt.com Job Scraper (Middle East)

Scrapes job listings from Bayt.com (Middle East's largest job portal)
with HTML parsing and fallback to sample data.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class BaytScraper(RequestsScraper):
    """Bayt.com Middle East jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.bayt.com"
        self.search_url = "https://www.bayt.com/en/jobs"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-AE,en;q=0.9,ar;q=0.8',
            'Referer': 'https://www.bayt.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from Bayt"""
        jobs = []
        self.logger.info(f"Scraping Bayt for: {keywords} in {location or 'Middle East'}")

        try:
            params = {
                'q': keywords,
                'country': self._get_country_code(location),
                'page': '1'
            }

            search_url = f"{self.search_url}?{urllib.parse.urlencode(params)}"
            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Bayt")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Bayt scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _get_country_code(self, location: str) -> str:
        """Get Bayt country code from location"""
        country_codes = {
            'uae': 'ae', 'dubai': 'ae', 'abu dhabi': 'ae',
            'saudi': 'sa', 'riyadh': 'sa', 'jeddah': 'sa',
            'qatar': 'qa', 'doha': 'qa',
            'kuwait': 'kw',
            'bahrain': 'bh',
            'oman': 'om',
            'egypt': 'eg', 'cairo': 'eg',
            'jordan': 'jo', 'amman': 'jo',
            'lebanon': 'lb', 'beirut': 'lb'
        }

        location_lower = (location or '').lower()
        for key, code in country_codes.items():
            if key in location_lower:
                return code
        return ''

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('li', class_=re.compile(r'has-pointer'))
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'jb-'))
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
            self.logger.error(f"Error parsing Bayt HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2') or card.find('a', class_=re.compile(r'jb-title'))
            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company
            company_elem = card.find('a', class_=re.compile(r'jb-company'))
            if not company_elem:
                company_elem = card.find('span', class_=re.compile(r'company'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Middle East Company'

            # Extract location
            location_elem = card.find('span', class_=re.compile(r'jb-loc'))
            if not location_elem:
                location_elem = card.find('li', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract salary
            salary_elem = card.find('span', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_middle_east_salary(salary_str)

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Career opportunity at {company_name}. Apply via Bayt.",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Bayt",
                job_type=self.classify_job_type(keywords, title),
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'bayt',
                    'region': 'Middle East'
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_location(self, location_str: str) -> Location:
        """Parse Middle East location"""
        if not location_str:
            return Location(country="UAE")

        if 'remote' in location_str.lower():
            return Location(is_remote=True, country="UAE")

        # Middle East cities
        cities = {
            'dubai': ('Dubai', 'UAE'), 'abu dhabi': ('Abu Dhabi', 'UAE'),
            'riyadh': ('Riyadh', 'Saudi Arabia'), 'jeddah': ('Jeddah', 'Saudi Arabia'),
            'doha': ('Doha', 'Qatar'), 'kuwait city': ('Kuwait City', 'Kuwait'),
            'manama': ('Manama', 'Bahrain'), 'muscat': ('Muscat', 'Oman'),
            'cairo': ('Cairo', 'Egypt'), 'amman': ('Amman', 'Jordan'),
            'beirut': ('Beirut', 'Lebanon')
        }

        location_lower = location_str.lower()
        for key, (city, country) in cities.items():
            if key in location_lower:
                return Location(city=city, country=country)

        return Location(city=location_str, country="UAE")

    def _parse_middle_east_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse Middle East salary (AED, SAR, etc.)"""
        if not salary_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+', salary_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            # Determine currency
            currency = Currency.USD  # Default to USD
            if 'aed' in salary_str.lower() or 'dirham' in salary_str.lower():
                currency = Currency.AED
            elif 'sar' in salary_str.lower() or 'riyal' in salary_str.lower():
                currency = Currency.SAR

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=currency,
                period='month'  # Middle East typically shows monthly
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample Middle East jobs"""
        sample_companies = [
            ("Emirates Group", "Aviation", "Dubai", "UAE"),
            ("Saudi Aramco", "Oil & Gas", "Riyadh", "Saudi Arabia"),
            ("Etisalat", "Telecom", "Abu Dhabi", "UAE"),
            ("Qatar Airways", "Aviation", "Doha", "Qatar"),
            ("ADNOC", "Oil & Gas", "Abu Dhabi", "UAE"),
            ("STC", "Telecom", "Riyadh", "Saudi Arabia"),
            ("Du", "Telecom", "Dubai", "UAE"),
            ("Emaar", "Real Estate", "Dubai", "UAE"),
            ("SABIC", "Chemicals", "Riyadh", "Saudi Arabia"),
            ("Mashreq Bank", "Banking", "Dubai", "UAE"),
        ]

        jobs = []
        for i in range(min(limit, len(sample_companies))):
            company_name, industry, city, country = sample_companies[i % len(sample_companies)]

            # Middle East salaries (AED for UAE, SAR for Saudi)
            if country == "UAE":
                base_salary = 15000 + (i * 2000)  # AED/month
                currency = Currency.AED
            else:
                base_salary = 12000 + (i * 1500)  # SAR/month
                currency = Currency.SAR

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 8000,
                currency=currency,
                period='month'
            )

            job = Job(
                title=f"{keywords.title()} Manager" if keywords else f"Business Manager {i+1}",
                company=Company(name=company_name, industry=industry),
                location=Location(city=city, country=country),
                description=f"Join {company_name} in {city}. "
                           f"Competitive tax-free salary with housing and benefits.",
                url=f"{self.base_url}/job/sample-bayt-{company_name.lower().replace(' ', '-')}-{i}",
                source="Bayt",
                job_type=self.classify_job_type(keywords or "business", ""),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'region': 'Middle East',
                    'industry': industry,
                    'tax_free': True
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Bayt', 'region': 'Middle East'}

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
    print("Testing Bayt Scraper...")

    scraper = BaytScraper()
    try:
        jobs = scraper.scrape_jobs("software engineer", "dubai", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name} in {job.location.city}")
    finally:
        scraper.close()
