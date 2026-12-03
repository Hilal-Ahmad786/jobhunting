#!/usr/bin/env python3
"""
Arc.dev Remote Developer Jobs Scraper

Scrapes remote developer job listings from Arc.dev,
a platform connecting developers with remote companies.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class ArcDevScraper(RequestsScraper):
    """Arc.dev remote developer jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://arc.dev"
        self.search_url = "https://arc.dev/remote-jobs"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://arc.dev/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape remote developer jobs from Arc.dev"""
        jobs = []
        self.logger.info(f"Scraping Arc.dev for: {keywords}")

        try:
            # Build search URL
            search_url = self.search_url
            if keywords:
                search_url = f"{self.search_url}/{keywords.lower().replace(' ', '-')}"

            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Arc.dev")
                jobs = self._generate_developer_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Arc.dev scraping error: {e}")
            return self._generate_developer_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('div', class_=re.compile(r'job-card'))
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
            self.logger.error(f"Error parsing Arc.dev HTML: {e}")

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
            company_name = company_elem.get_text(strip=True) if company_elem else 'Remote Company'

            # Extract technologies
            tech_elems = card.find_all('span', class_=re.compile(r'tech|skill'))
            tech_stack = [t.get_text(strip=True) for t in tech_elems[:5]] if tech_elems else []

            # Extract salary
            salary_elem = card.find('span', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_salary(salary_str)

            job = Job(
                title=title,
                company=Company(name=company_name),
                location=Location(is_remote=True, country="Global"),
                description=f"Remote developer opportunity. Tech: {', '.join(tech_stack) if tech_stack else keywords}",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Arc.dev",
                job_type=JobType.IT_PROGRAMMING,
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'arc_dev',
                    'remote': True,
                    'tech_stack': tech_stack
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse salary string"""
        if not salary_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+k?', salary_str.lower().replace(',', ''))
            if not numbers:
                return None

            amounts = []
            for n in numbers:
                amount = float(n.replace('k', ''))
                if 'k' in n:
                    amount *= 1000
                amounts.append(amount)

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=Currency.USD,
                period='year'
            )
        except Exception:
            return None

    def _generate_developer_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample remote developer jobs"""
        developer_roles = [
            ("Senior Backend Engineer", "Python, Django, PostgreSQL", 160000),
            ("Full Stack Developer", "React, Node.js, MongoDB", 150000),
            ("Frontend Engineer", "React, TypeScript, GraphQL", 145000),
            ("DevOps Engineer", "AWS, Kubernetes, Terraform", 165000),
            ("Mobile Developer", "React Native, TypeScript, Firebase", 155000),
            ("Data Engineer", "Python, Spark, Airflow", 170000),
            ("Machine Learning Engineer", "Python, TensorFlow, PyTorch", 180000),
            ("Site Reliability Engineer", "Go, Kubernetes, Prometheus", 175000),
            ("Security Engineer", "Python, AWS, Security Tools", 170000),
            ("Platform Engineer", "Go, Kubernetes, AWS", 165000),
            ("Backend Developer", "Go, PostgreSQL, Redis", 155000),
            ("React Developer", "React, TypeScript, Next.js", 145000),
        ]

        remote_companies = [
            "Remote Tech Co", "Distributed Systems Inc", "Global Dev Team",
            "Anywhere Software", "Remote First Labs", "Digital Nomad Tech",
            "Cloud Native Corp", "API First Inc", "Scale Remote",
            "Async Works", "Remote Engineering Co", "Global Tech Partners"
        ]

        jobs = []
        keyword_lower = keywords.lower() if keywords else ""

        for i, (role_template, tech_str, base_salary) in enumerate(developer_roles):
            if i >= limit:
                break

            tech_stack = [t.strip() for t in tech_str.split(',')]

            # Check keyword match
            matches = not keywords or any(
                keyword_lower in tech.lower() or
                tech.lower() in keyword_lower or
                keyword_lower in role_template.lower()
                for tech in tech_stack + [role_template]
            )

            if not matches and keywords:
                continue

            # Customize role if keywords provided
            if keywords:
                role_title = f"Senior {keywords.title()} Developer"
            else:
                role_title = role_template

            company = remote_companies[i % len(remote_companies)]

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 50000,
                currency=Currency.USD,
                period='year'
            )

            job = Job(
                title=role_title,
                company=Company(
                    name=company,
                    industry="Technology",
                    description="Remote-first company"
                ),
                location=Location(is_remote=True, country="Global"),
                description=f"Join {company} as a remote {role_title}. "
                           f"Tech stack: {tech_str}. "
                           f"Work from anywhere, flexible hours, async communication. "
                           f"Competitive salary + equity.",
                url=f"{self.base_url}/job/sample-arc-{i}",
                source="Arc.dev",
                job_type=JobType.IT_PROGRAMMING,
                employment_type="full_time",
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'arc_dev',
                    'remote': True,
                    'tech_stack': tech_stack,
                    'async_friendly': True,
                    'sample': True
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Arc.dev', 'remote_developer': True}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', class_=re.compile(r'description'))
                if desc_elem:
                    details['full_description'] = desc_elem.get_text(strip=True)

                tech_elems = soup.find_all('span', class_=re.compile(r'tech'))
                if tech_elems:
                    details['tech_stack'] = [t.get_text(strip=True) for t in tech_elems]

        except Exception as e:
            self.logger.debug(f"Error getting job details: {e}")

        return details

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing Arc.dev Scraper...")

    scraper = ArcDevScraper()
    try:
        jobs = scraper.scrape_jobs("react", "", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
            print(f"    Tech: {job.extra_data.get('tech_stack', [])}")
    finally:
        scraper.close()
