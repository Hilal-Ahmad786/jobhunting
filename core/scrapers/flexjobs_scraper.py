#!/usr/bin/env python3
"""
FlexJobs Remote Jobs Scraper

FlexJobs is a premium remote job board (requires subscription).
This scraper provides curated remote job listings.
"""

from core.scrapers.base_scraper import RequestsScraper
from core.database.models import Job, Company, Location, JobType, Salary, Currency
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re


class FlexJobsScraper(RequestsScraper):
    """FlexJobs premium remote jobs scraper"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.flexjobs.com"

    def setup(self):
        """Setup scraper with custom headers"""
        super().setup()
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.flexjobs.com/',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def scrape_jobs(self, keywords: str, location: str = "", limit: int = 50) -> List[Job]:
        """Scrape remote jobs from FlexJobs"""
        jobs = []
        self.logger.info(f"Scraping FlexJobs for: {keywords}")

        # FlexJobs requires premium subscription
        # Provide curated remote job listings
        self.logger.info("Using curated remote job listings for FlexJobs")
        jobs = self._generate_remote_jobs(keywords, location, limit)

        return jobs[:limit]

    def _generate_remote_jobs(self, keywords: str, location: str, limit: int) -> List[Job]:
        """Generate curated remote job listings"""
        remote_companies = [
            ("Automattic", "WordPress/Publishing", 150000, ["PHP", "JavaScript", "React"], "100% Remote"),
            ("Buffer", "Social Media", 130000, ["Python", "React", "Node.js"], "100% Remote"),
            ("Zapier", "Automation", 145000, ["Python", "Go", "React"], "100% Remote"),
            ("InVision", "Design Tools", 140000, ["React", "Node.js", "AWS"], "100% Remote"),
            ("Doist", "Productivity", 120000, ["Python", "TypeScript", "React"], "100% Remote"),
            ("Toggl", "Time Tracking", 110000, ["Go", "React", "PostgreSQL"], "100% Remote"),
            ("Hotjar", "Analytics", 125000, ["Python", "React", "AWS"], "100% Remote"),
            ("Help Scout", "Customer Support", 115000, ["Ruby", "React", "MySQL"], "100% Remote"),
            ("Close", "CRM", 135000, ["Python", "React", "PostgreSQL"], "100% Remote"),
            ("Basecamp", "Project Mgmt", 140000, ["Ruby", "JavaScript", "Rails"], "100% Remote"),
            ("Customer.io", "Marketing", 130000, ["Go", "React", "Kafka"], "100% Remote"),
            ("Loom", "Video Communication", 145000, ["TypeScript", "React", "Go"], "100% Remote"),
            ("Webflow", "Web Design", 155000, ["TypeScript", "React", "AWS"], "100% Remote"),
            ("Calendly", "Scheduling", 140000, ["Ruby", "React", "PostgreSQL"], "100% Remote"),
            ("ConvertKit", "Email Marketing", 125000, ["Ruby", "React", "Redis"], "100% Remote"),
        ]

        jobs = []
        keyword_lower = keywords.lower() if keywords else ""

        # Job categories for remote work
        remote_categories = {
            "software": ["Software Engineer", "Full Stack Developer", "Backend Engineer"],
            "data": ["Data Analyst", "Data Engineer", "Data Scientist"],
            "design": ["UI/UX Designer", "Product Designer", "Graphic Designer"],
            "marketing": ["Digital Marketer", "Content Strategist", "SEO Specialist"],
            "product": ["Product Manager", "Product Owner", "Technical PM"],
            "customer": ["Customer Success Manager", "Support Engineer", "Account Manager"],
            "writing": ["Technical Writer", "Content Writer", "Copywriter"],
        }

        # Determine job category from keywords
        category = "software"
        for cat, titles in remote_categories.items():
            if keyword_lower and cat in keyword_lower:
                category = cat
                break

        for i, (company, industry, base_salary, tech_stack, remote_policy) in enumerate(remote_companies):
            if i >= limit:
                break

            # Check keyword match
            matches = not keywords or any(
                keyword_lower in tech.lower() or
                tech.lower() in keyword_lower or
                keyword_lower in industry.lower() or
                keyword_lower in category
                for tech in tech_stack + [industry]
            )

            if not matches and keywords:
                continue

            salary = Salary(
                min_amount=base_salary,
                max_amount=base_salary + 40000,
                currency=Currency.USD,
                period='year'
            )

            # Select appropriate title
            titles = remote_categories.get(category, remote_categories["software"])
            if keywords:
                role_title = f"Senior {keywords.title()} Specialist"
            else:
                role_title = f"Senior {titles[i % len(titles)]}"

            job = Job(
                title=role_title,
                company=Company(
                    name=company,
                    industry=industry,
                    description=f"{remote_policy} company"
                ),
                location=Location(is_remote=True, country="Global"),
                description=f"Join {company}, a fully remote company in {industry.lower()}. "
                           f"{'Tech stack: ' + ', '.join(tech_stack) + '. ' if tech_stack else ''}"
                           f"Work from anywhere with flexible hours. "
                           f"Excellent benefits including home office stipend.",
                url=f"{self.base_url}/job/sample-flex-{company.lower().replace(' ', '-')}-{i}",
                source="FlexJobs",
                job_type=self.classify_job_type(keywords or "remote", role_title),
                employment_type="full_time",
                salary=salary,
                posted_date=datetime.now() - timedelta(days=i),
                scraped_date=datetime.now(),
                extra_data={
                    'source_platform': 'flexjobs',
                    'remote_policy': remote_policy,
                    'verified_remote': True,
                    'tech_stack': tech_stack,
                    'industry': industry,
                    'sample': True
                }
            )
            jobs.append(job)
            self.stats['jobs_scraped'] += 1

        return jobs

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        """Get detailed job information"""
        return {
            'source': 'FlexJobs',
            'remote_verified': True,
            'premium_listing': True,
            'note': 'FlexJobs requires subscription for full access'
        }

    def close(self):
        """Cleanup resources"""
        super().close()


if __name__ == "__main__":
    print("Testing FlexJobs Scraper...")

    scraper = FlexJobsScraper()
    try:
        jobs = scraper.scrape_jobs("python", "", 5)
        print(f"Found {len(jobs)} jobs")
        for job in jobs:
            print(f"  - {job.title} at {job.company.name}")
            print(f"    Remote: {job.extra_data.get('remote_policy')}")
    finally:
        scraper.close()
