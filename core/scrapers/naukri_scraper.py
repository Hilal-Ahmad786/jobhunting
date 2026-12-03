#!/usr/bin/env python3
"""
Naukri.com Job Scraper (India)

Scrapes job listings from Naukri.com (India's largest job portal)
with HTML parsing and fallback to sample data.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class NaukriScraper(RequestsScraper):
    """Naukri.com India jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.naukri.com"
        self.search_url = "https://www.naukri.com/jobapi/v3/search"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'application/json, text/html,application/xhtml+xml',
            'Accept-Language': 'en-IN,en;q=0.9',
            'Referer': 'https://www.naukri.com/',
            'DNT': '1',
            'Connection': 'keep-alive',
            'appid': '109',
            'systemid': 'Naukri'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape jobs from Naukri"""
        jobs = []
        self.logger.info(f"Scraping Naukri for: {keywords} in {location or 'India'}")

        try:
            # Try HTML search page
            keyword_slug = keywords.lower().replace(' ', '-')
            location_slug = (location or 'india').lower().replace(' ', '-')
            search_url = f"{self.base_url}/{keyword_slug}-jobs-in-{location_slug}"

            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Naukri")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Naukri scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('article', class_=re.compile(r'jobTuple'))
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'srp-jobtuple'))
            if not job_cards:
                job_cards = soup.find_all('div', {'data-job-id': True})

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
            self.logger.error(f"Error parsing Naukri HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('a', class_=re.compile(r'title'))
            if not title_elem:
                title_elem = card.find('h2') or card.find('a', {'data-job-title': True})

            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            url = title_elem.get('href', '') if title_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company
            company_elem = card.find('a', class_=re.compile(r'comp'))
            if not company_elem:
                company_elem = card.find('span', class_=re.compile(r'company'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Indian Company'

            # Extract location
            location_elem = card.find('span', class_=re.compile(r'loc'))
            if not location_elem:
                location_elem = card.find('li', class_=re.compile(r'location'))
            location_str = location_elem.get_text(strip=True) if location_elem else ''
            location = self._parse_location(location_str)

            # Extract salary
            salary_elem = card.find('span', class_=re.compile(r'sal'))
            if not salary_elem:
                salary_elem = card.find('li', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_indian_salary(salary_str)

            # Extract experience
            exp_elem = card.find('span', class_=re.compile(r'exp'))
            experience = exp_elem.get_text(strip=True) if exp_elem else ''

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=location,
                description=f"Job opportunity at {company_name}. Experience: {experience}",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Naukri",
                job_type=self.classify_job_type(keywords, title),
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'naukri',
                    'country': 'India',
                    'experience': experience
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_location(self, location_str: str) -> Location:
        """Parse Indian location string"""
        if not location_str:
            return Location(country="India")

        if 'remote' in location_str.lower() or 'work from home' in location_str.lower():
            return Location(is_remote=True, country="India")

        # Indian cities
        indian_cities = {
            'bangalore': 'Karnataka', 'bengaluru': 'Karnataka',
            'mumbai': 'Maharashtra', 'delhi': 'Delhi NCR',
            'hyderabad': 'Telangana', 'chennai': 'Tamil Nadu',
            'pune': 'Maharashtra', 'kolkata': 'West Bengal',
            'noida': 'Uttar Pradesh', 'gurgaon': 'Haryana',
            'gurugram': 'Haryana', 'ahmedabad': 'Gujarat'
        }

        location_lower = location_str.lower()
        for city, state in indian_cities.items():
            if city in location_lower:
                return Location(city=city.title(), state=state, country="India")

        return Location(city=location_str, country="India")

    def _parse_indian_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse Indian salary (INR, Lakhs per annum)"""
        if not salary_str:
            return None

        try:
            # Extract numbers (in lakhs typically)
            numbers = re.findall(r'[\d.]+', salary_str)
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            # Convert lakhs to actual amount (1 lakh = 100,000)
            if 'lakh' in salary_str.lower() or 'lac' in salary_str.lower():
                amounts = [a * 100000 for a in amounts]
            elif 'crore' in salary_str.lower():
                amounts = [a * 10000000 for a in amounts]

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=Currency.INR,
                period='year'
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample Indian jobs"""
        sample_companies = [
            ("TCS", "IT Services"),
            ("Infosys", "IT Services"),
            ("Wipro", "IT Services"),
            ("HCL Technologies", "IT Services"),
            ("Tech Mahindra", "IT Services"),
            ("Reliance Industries", "Conglomerate"),
            ("HDFC Bank", "Banking"),
            ("ICICI Bank", "Banking"),
            ("Accenture India", "Consulting"),
            ("Cognizant", "IT Services"),
        ]

        sample_cities = [
            ("Bangalore", "Karnataka"),
            ("Mumbai", "Maharashtra"),
            ("Hyderabad", "Telangana"),
            ("Pune", "Maharashtra"),
            ("Chennai", "Tamil Nadu"),
        ]

        jobs = []
        for i in range(min(limit, len(sample_companies))):
            company_name, industry = sample_companies[i % len(sample_companies)]
            city, state = sample_cities[i % len(sample_cities)]

            # Indian salaries in lakhs (converted to INR)
            base_salary_lakhs = 6 + i  # 6-15 LPA range
            salary = Salary(
                min_amount=base_salary_lakhs * 100000,
                max_amount=(base_salary_lakhs + 5) * 100000,
                currency=Currency.INR,
                period='year'
            )

            job = Job(
                title=f"Senior {keywords.title()} Engineer" if keywords else f"Software Engineer {i+1}",
                company=Company(name=company_name, industry=industry),
                location=Location(city=city, state=state, country="India"),
                description=f"Join {company_name} as a {keywords or 'software'} professional. "
                           f"Competitive package with excellent benefits.",
                url=f"{self.base_url}/job/sample-naukri-{company_name.lower().replace(' ', '-')}-{i}",
                source="Naukri",
                job_type=self.classify_job_type(keywords or "software", ""),
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'country': 'India',
                    'industry': industry
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Naukri', 'country': 'India'}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', class_=re.compile(r'job-desc'))
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing Naukri Scraper...")

    scraper = NaukriScraper()
    try:
        jobs = scraper.scrape_jobs("python developer", "bangalore", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
            if job.salary:
                lakhs = job.salary.min_amount / 100000
                print(f"    Salary: {lakhs:.1f} LPA")
    finally:
        scraper.close()
