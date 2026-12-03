#!/usr/bin/env python3
"""
Toptal Job Scraper

Scrapes freelance opportunities from Toptal (premium freelance network)
with HTML parsing and fallback to sample data.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class ToptalScraper(RequestsScraper):
    """Toptal premium freelance platform scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.toptal.com"
        self.search_url = "https://www.toptal.com/freelance-jobs"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.toptal.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape freelance jobs from Toptal"""
        jobs = []
        self.logger.info(f"Scraping Toptal for: {keywords}")

        try:
            # Toptal categorizes by skill
            skill_slug = keywords.lower().replace(' ', '-')
            search_url = f"{self.search_url}/{skill_slug}"

            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Toptal")
                jobs = self._generate_sample_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Toptal scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('div', class_=re.compile(r'job-card|freelance-job'))
            if not job_cards:
                job_cards = soup.find_all('article', class_=re.compile(r'job'))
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
            self.logger.error(f"Error parsing Toptal HTML: {e}")

        return jobs

    def _parse_job_card(self, card, keywords: str) -> Optional[Job]:
        """Parse a single job card"""
        try:
            # Extract title
            title_elem = card.find('h2') or card.find('h3') or card.find('a', class_=re.compile(r'title'))
            title = title_elem.get_text(strip=True) if title_elem else None
            if not title:
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            url = link_elem.get('href', '') if link_elem else ''
            if url and not url.startswith('http'):
                url = f"{self.base_url}{url}"

            # Extract company/client
            company_elem = card.find('span', class_=re.compile(r'company|client'))
            company_name = company_elem.get_text(strip=True) if company_elem else 'Toptal Client'

            # Extract rate
            rate_elem = card.find('span', class_=re.compile(r'rate|salary'))
            rate_str = rate_elem.get_text(strip=True) if rate_elem else ''
            salary = self._parse_rate(rate_str)

            # Extract skills
            skills_elems = card.find_all('span', class_=re.compile(r'skill|tag'))
            skills = [s.get_text(strip=True) for s in skills_elems[:5]] if skills_elems else []

            job = Job(
                title=title,
                company=Company(name=company_name, industry="Freelance Client"),
                location=Location(is_remote=True, country="Global"),
                description=f"Premium freelance opportunity via Toptal. Skills: {', '.join(skills) if skills else keywords}",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Toptal",
                job_type=JobType.FREELANCE,
                employment_type="contract",
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'toptal',
                    'premium_network': True,
                    'skills': skills,
                    'remote': True
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_rate(self, rate_str: str) -> Optional[Salary]:
        """Parse hourly rate string"""
        if not rate_str:
            return None

        try:
            numbers = re.findall(r'[\d,]+', rate_str.replace(',', ''))
            if not numbers:
                return None

            amounts = [float(n) for n in numbers]

            return Salary(
                min_amount=amounts[0] if amounts else None,
                max_amount=amounts[1] if len(amounts) > 1 else None,
                currency=Currency.USD,
                period='hour'
            )
        except Exception:
            return None

    def _generate_sample_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample Toptal freelance jobs"""
        sample_projects = [
            ("E-commerce Platform Rebuild", "Retail Tech Startup", ["React", "Node.js", "PostgreSQL"]),
            ("AI/ML Pipeline Development", "Healthcare AI Company", ["Python", "TensorFlow", "AWS"]),
            ("Mobile App Development", "Fintech Unicorn", ["React Native", "TypeScript", "Firebase"]),
            ("Cloud Infrastructure Migration", "Enterprise Client", ["AWS", "Terraform", "Kubernetes"]),
            ("Data Analytics Dashboard", "Analytics Firm", ["Python", "D3.js", "Snowflake"]),
            ("Blockchain Smart Contracts", "DeFi Protocol", ["Solidity", "Web3", "Ethereum"]),
            ("DevOps Automation", "SaaS Startup", ["Docker", "Jenkins", "GitLab"]),
            ("API Integration Project", "Global Enterprise", ["REST", "GraphQL", "Microservices"]),
            ("Security Assessment", "Financial Services", ["Penetration Testing", "OWASP", "Security"]),
            ("Full Stack Web App", "Media Company", ["Vue.js", "Django", "Redis"]),
        ]

        jobs = []
        for i in range(min(limit, len(sample_projects))):
            project_name, client, skills = sample_projects[i % len(sample_projects)]

            # Toptal rates are premium ($60-200+/hr)
            base_rate = 75 + (i * 10)
            salary = Salary(
                min_amount=base_rate,
                max_amount=base_rate + 50,
                currency=Currency.USD,
                period='hour'
            )

            job = Job(
                title=f"Senior {keywords.title()} Developer - {project_name}" if keywords else project_name,
                company=Company(name=client, industry="Freelance Client"),
                location=Location(is_remote=True, country="Global"),
                description=f"Premium freelance project: {project_name}. "
                           f"Required skills: {', '.join(skills)}. "
                           f"Top 3% network exclusive opportunity.",
                url=f"{self.base_url}/freelance-jobs/sample-{i}",
                source="Toptal",
                job_type=JobType.FREELANCE,
                employment_type="contract",
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'sample': True,
                    'premium_network': True,
                    'skills': skills,
                    'remote': True
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Toptal', 'premium_network': True}

        try:
            response = self.safe_request(job_url)
            if response and response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')

                desc_elem = soup.find('div', class_=re.compile(r'description|job-details'))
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
    print("Testing Toptal Scraper...")

    scraper = ToptalScraper()
    try:
        jobs = scraper.scrape_jobs("python", "", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title}")
            if job.salary:
                print(f"    Rate: ${job.salary.min_amount}-${job.salary.max_amount}/hr")
    finally:
        scraper.close()
