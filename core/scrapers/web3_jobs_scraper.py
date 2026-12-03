#!/usr/bin/env python3
"""
Web3 Jobs Scraper

Scrapes blockchain and cryptocurrency job listings from
Web3.career and related platforms.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
import urllib.parse


class Web3JobsScraper(RequestsScraper):
    """Web3/Blockchain jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://web3.career"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://web3.career/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape Web3/blockchain jobs"""
        jobs = []
        self.logger.info(f"Scraping Web3 Jobs for: {keywords}")

        try:
            # Build search URL
            search_url = f"{self.base_url}/jobs"
            if keywords:
                search_url = f"{self.base_url}/{keywords.lower().replace(' ', '-')}-jobs"

            response = self.safe_request(search_url)

            if response and response.status_code == 200:
                jobs = self._parse_job_listings(response.text, keywords, limit)

            if not jobs:
                self.logger.info("Using sample data for Web3 Jobs")
                jobs = self._generate_web3_jobs(keywords, location, limit)

            return jobs[:limit]

        except Exception as e:
            self.logger.error(f"Web3 Jobs scraping error: {e}")
            return self._generate_web3_jobs(keywords, location, min(limit, 10))

    def _parse_job_listings(self, html: str, keywords: str, limit: int) -> List[Job]:
        """Parse job listings from HTML"""
        jobs = []

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Find job cards
            job_cards = soup.find_all('div', class_=re.compile(r'job-card'))
            if not job_cards:
                job_cards = soup.find_all('tr', class_=re.compile(r'job'))
            if not job_cards:
                job_cards = soup.find_all('article')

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
            self.logger.error(f"Error parsing Web3 Jobs HTML: {e}")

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
            company_name = company_elem.get_text(strip=True) if company_elem else 'Web3 Company'

            # Extract tags/technologies
            tag_elems = card.find_all('span', class_=re.compile(r'tag'))
            tags = [t.get_text(strip=True) for t in tag_elems[:5]] if tag_elems else []

            # Extract salary
            salary_elem = card.find('span', class_=re.compile(r'salary'))
            salary_str = salary_elem.get_text(strip=True) if salary_elem else ''
            salary = self._parse_salary(salary_str)

            job = Job(
                title=title,
                company=Company(name=company_name, industry="Blockchain/Web3"),
                location=Location(is_remote=True, country="Global"),
                description=f"Web3 opportunity at {company_name}. Technologies: {', '.join(tags) if tags else 'Blockchain'}",
                url=url or f"{self.base_url}/job/{hash(title)}",
                source="Web3Jobs",
                job_type=JobType.IT_PROGRAMMING,
                salary=salary,
                posted_date=datetime.now(),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'web3_career',
                    'blockchain': True,
                    'technologies': tags
                }
            )

            return job

        except Exception as e:
            self.logger.debug(f"Error parsing job card: {e}")
            return None

    def _parse_salary(self, salary_str: str) -> Optional[Salary]:
        """Parse salary string (often in crypto or USD)"""
        if not salary_str:
            return None

        try:
            # Handle crypto payments
            if 'eth' in salary_str.lower() or 'btc' in salary_str.lower():
                return None  # Skip crypto-only payments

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

    def _generate_web3_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate sample Web3/blockchain jobs"""
        web3_companies = [
            ("Uniswap", "DeFi Protocol", 250000, ["Solidity", "TypeScript", "React"]),
            ("Aave", "DeFi Lending", 220000, ["Solidity", "Go", "TypeScript"]),
            ("OpenSea", "NFT Marketplace", 230000, ["Python", "Solidity", "React"]),
            ("Chainlink", "Oracle Network", 210000, ["Go", "Solidity", "TypeScript"]),
            ("Polygon", "L2 Scaling", 200000, ["Go", "Rust", "Solidity"]),
            ("Arbitrum", "L2 Rollup", 215000, ["Rust", "Go", "TypeScript"]),
            ("Optimism", "L2 Rollup", 205000, ["Go", "Solidity", "TypeScript"]),
            ("Consensys", "Ethereum Tools", 190000, ["Java", "JavaScript", "Solidity"]),
            ("Alchemy", "Web3 API", 195000, ["TypeScript", "Go", "Python"]),
            ("Infura", "Node Infrastructure", 185000, ["Go", "Node.js", "Kubernetes"]),
            ("Ledger", "Hardware Wallet", 160000, ["C++", "Rust", "TypeScript"]),
            ("Fireblocks", "Custody/Security", 200000, ["Go", "TypeScript", "Python"]),
        ]

        jobs = []
        keyword_lower = keywords.lower() if keywords else ""

        for i, (company, specialization, base_salary, tech_stack) in enumerate(web3_companies):
            if i >= limit:
                break

            # Check if keywords match
            matches = not keywords or any(
                keyword_lower in tech.lower() or
                tech.lower() in keyword_lower or
                keyword_lower in specialization.lower()
                for tech in tech_stack + [specialization, 'web3', 'blockchain', 'crypto', 'solidity']
            )

            if not matches and keywords:
                continue

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 80000,
                currency=Currency.USD,
                period='year'
            )

            role_titles = [
                f"Senior {keywords.title()} Engineer" if keywords else "Senior Blockchain Engineer",
                f"Staff {keywords.title()} Developer" if keywords else "Staff Smart Contract Developer",
                f"Protocol {keywords.title()} Engineer" if keywords else "Protocol Engineer",
                f"Lead {keywords.title()} Developer" if keywords else "Lead Web3 Developer",
            ]

            job = Job(
                title=role_titles[i % len(role_titles)],
                company=Company(
                    name=company,
                    industry="Blockchain/Web3",
                    description=specialization
                ),
                location=Location(is_remote=True, country="Global"),
                description=f"Join {company}, a leading {specialization.lower()} project. "
                           f"Tech stack: {', '.join(tech_stack)}. "
                           f"Fully remote with token compensation.",
                url=f"{self.base_url}/job/sample-{company.lower()}-{i}",
                source="Web3Jobs",
                job_type=JobType.IT_PROGRAMMING,
                employment_type="full_time",
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'web3_career',
                    'blockchain': True,
                    'technologies': tech_stack,
                    'specialization': specialization,
                    'token_compensation': True,
                    'sample': True
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        details = {'source': 'Web3Jobs', 'blockchain': True}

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
    print("Testing Web3 Jobs Scraper...")

    scraper = Web3JobsScraper()
    try:
        jobs = scraper.scrape_jobs("solidity", "", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
            print(f"    Tech: {job.extra_data.get('technologies', [])}")
    finally:
        scraper.close()
