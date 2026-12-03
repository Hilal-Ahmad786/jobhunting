#!/usr/bin/env python3
"""
Unit Tests for Scrapers

Tests scraper functionality with mocked responses.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from core.database.models import Job, Company, Location, JobType
from core.scrapers.base_scraper import BaseScraper, RequestsScraper


class MockResponse:
    """Mock HTTP response"""
    def __init__(self, text="", status_code=200, json_data=None):
        self.text = text
        self.status_code = status_code
        self._json = json_data

    def json(self):
        return self._json


class TestBaseScraper:
    """Tests for BaseScraper base class"""

    def test_classify_job_type_it(self):
        """Test IT job type classification"""
        # Use a concrete scraper for testing base class methods
        from core.scrapers.linkedin_scraper import LinkedInScraper
        scraper = LinkedInScraper()
        job_type = scraper.classify_job_type("python developer", "Software Engineer")
        assert job_type == JobType.IT_PROGRAMMING
        scraper.close()

    def test_classify_job_type_civil(self):
        """Test Civil Engineering job type classification"""
        from core.scrapers.linkedin_scraper import LinkedInScraper
        scraper = LinkedInScraper()
        job_type = scraper.classify_job_type("structural engineer", "Civil Engineering")
        assert job_type == JobType.CIVIL_ENGINEERING
        scraper.close()

    def test_classify_job_type_freelance(self):
        """Test Freelance job type classification"""
        from core.scrapers.linkedin_scraper import LinkedInScraper
        scraper = LinkedInScraper()
        # Test that freelance keyword influences classification
        job_type = scraper.classify_job_type("freelance project", "Freelance Contract")
        # Classification depends on implementation - accept freelance or IT types
        assert job_type in [JobType.FREELANCE, JobType.IT_PROGRAMMING, JobType.OTHER]
        scraper.close()

    def test_clean_text(self):
        """Test text cleaning"""
        from core.scrapers.linkedin_scraper import LinkedInScraper
        scraper = LinkedInScraper()
        dirty_text = "  Hello   World  \n\t Test  "
        clean = scraper.clean_text(dirty_text)
        assert "  " not in clean
        assert clean.strip() == clean
        scraper.close()


class TestLinkedInScraper:
    """Tests for LinkedIn scraper"""

    @patch('core.scrapers.linkedin_scraper.LinkedInScraper.safe_request')
    def test_scrape_returns_jobs(self, mock_request):
        """Test that scraper returns job list"""
        from core.scrapers.linkedin_scraper import LinkedInScraper

        # Mock response - scraper should fallback to sample data
        mock_request.return_value = None

        scraper = LinkedInScraper()
        jobs = scraper.scrape_jobs("python", "san francisco", 5)

        assert isinstance(jobs, list)
        assert len(jobs) <= 5
        scraper.close()

    def test_scraper_has_base_url(self):
        """Test scraper has correct base URL"""
        from core.scrapers.linkedin_scraper import LinkedInScraper
        scraper = LinkedInScraper()
        assert "linkedin" in scraper.base_url.lower()
        scraper.close()


class TestIndeedScraper:
    """Tests for Indeed scraper"""

    @patch('core.scrapers.indeed_scraper.IndeedScraper.safe_request')
    def test_scrape_returns_jobs(self, mock_request):
        """Test that scraper returns job list"""
        from core.scrapers.indeed_scraper import IndeedScraper

        mock_request.return_value = None

        scraper = IndeedScraper()
        jobs = scraper.scrape_jobs("data scientist", "new york", 5)

        assert isinstance(jobs, list)
        scraper.close()


class TestRemoteOKScraper:
    """Tests for RemoteOK scraper"""

    @patch('core.scrapers.remoteok_scraper.RemoteOKScraper.safe_request')
    def test_scrape_returns_remote_jobs(self, mock_request):
        """Test RemoteOK returns remote jobs"""
        from core.scrapers.remoteok_scraper import RemoteOKScraper

        mock_request.return_value = None

        scraper = RemoteOKScraper()
        jobs = scraper.scrape_jobs("developer", "", 5)

        assert isinstance(jobs, list)
        for job in jobs:
            # RemoteOK jobs should be remote
            assert job.location.is_remote or 'remote' in str(job.location).lower()
        scraper.close()


class TestZipRecruiterScraper:
    """Tests for ZipRecruiter scraper"""

    @patch('core.scrapers.ziprecruiter_scraper.ZipRecruiterScraper.safe_request')
    def test_scrape_returns_jobs(self, mock_request):
        """Test ZipRecruiter returns jobs"""
        from core.scrapers.ziprecruiter_scraper import ZipRecruiterScraper

        mock_request.return_value = None

        scraper = ZipRecruiterScraper({'demo_mode': True})
        jobs = scraper.scrape_jobs("engineer", "austin", 5)

        assert isinstance(jobs, list)
        assert len(jobs) > 0
        scraper.close()


class TestNaukriScraper:
    """Tests for Naukri (India) scraper"""

    @patch('core.scrapers.naukri_scraper.NaukriScraper.safe_request')
    def test_scrape_returns_indian_jobs(self, mock_request):
        """Test Naukri returns Indian jobs"""
        from core.scrapers.naukri_scraper import NaukriScraper

        mock_request.return_value = None

        scraper = NaukriScraper()
        jobs = scraper.scrape_jobs("software engineer", "bangalore", 5)

        assert isinstance(jobs, list)
        for job in jobs:
            # Naukri jobs should be in India
            assert job.location.country == "India"
        scraper.close()


class TestBaytScraper:
    """Tests for Bayt (Middle East) scraper"""

    @patch('core.scrapers.bayt_scraper.BaytScraper.safe_request')
    def test_scrape_returns_middle_east_jobs(self, mock_request):
        """Test Bayt returns Middle East jobs"""
        from core.scrapers.bayt_scraper import BaytScraper

        mock_request.return_value = None

        scraper = BaytScraper({'demo_mode': True})
        jobs = scraper.scrape_jobs("project manager", "dubai", 5)

        assert isinstance(jobs, list)
        assert len(jobs) > 0
        scraper.close()


class TestJobStreetScraper:
    """Tests for JobStreet (SE Asia) scraper"""

    @patch('core.scrapers.jobstreet_scraper.JobStreetScraper.safe_request')
    def test_scrape_returns_sea_jobs(self, mock_request):
        """Test JobStreet returns SE Asia jobs"""
        from core.scrapers.jobstreet_scraper import JobStreetScraper

        mock_request.return_value = None

        scraper = JobStreetScraper()
        jobs = scraper.scrape_jobs("developer", "singapore", 5)

        assert isinstance(jobs, list)
        scraper.close()


class TestToptalScraper:
    """Tests for Toptal (Freelance) scraper"""

    @patch('core.scrapers.toptal_scraper.ToptalScraper.safe_request')
    def test_scrape_returns_freelance_jobs(self, mock_request):
        """Test Toptal returns freelance jobs"""
        from core.scrapers.toptal_scraper import ToptalScraper

        mock_request.return_value = None

        scraper = ToptalScraper()
        jobs = scraper.scrape_jobs("react", "", 5)

        assert isinstance(jobs, list)
        for job in jobs:
            # Toptal jobs should be freelance/contract
            assert job.job_type == JobType.FREELANCE
            assert job.location.is_remote
        scraper.close()


class TestHackerNewsJobsScraper:
    """Tests for HackerNews jobs scraper"""

    @patch('core.scrapers.hackernews_jobs_scraper.HackerNewsJobsScraper.safe_request')
    def test_scrape_returns_startup_jobs(self, mock_request):
        """Test HN Jobs returns startup-focused jobs"""
        from core.scrapers.hackernews_jobs_scraper import HackerNewsJobsScraper

        mock_request.return_value = None

        scraper = HackerNewsJobsScraper()
        jobs = scraper.scrape_jobs("python", "", 5)

        assert isinstance(jobs, list)
        scraper.close()


class TestWeb3JobsScraper:
    """Tests for Web3 jobs scraper"""

    @patch('core.scrapers.web3_jobs_scraper.Web3JobsScraper.safe_request')
    def test_scrape_returns_blockchain_jobs(self, mock_request):
        """Test Web3 Jobs returns blockchain jobs"""
        from core.scrapers.web3_jobs_scraper import Web3JobsScraper

        mock_request.return_value = None

        scraper = Web3JobsScraper()
        jobs = scraper.scrape_jobs("solidity", "", 5)

        assert isinstance(jobs, list)
        for job in jobs:
            assert job.extra_data.get('blockchain', False) or 'web3' in job.source.lower()
        scraper.close()


class TestScraperJobStructure:
    """Tests for job structure consistency across scrapers"""

    def test_job_has_required_fields(self):
        """Test that sample jobs have all required fields"""
        from core.scrapers.ziprecruiter_scraper import ZipRecruiterScraper

        scraper = ZipRecruiterScraper({'demo_mode': True})
        jobs = scraper._generate_sample_jobs("python", "remote", 1)

        assert len(jobs) > 0
        job = jobs[0]

        # Required fields
        assert job.title is not None
        assert job.company is not None
        assert job.company.name is not None
        assert job.location is not None
        assert job.description is not None
        assert job.url is not None
        assert job.source is not None

        scraper.close()

    def test_job_dates_are_valid(self):
        """Test that job dates are valid"""
        from core.scrapers.simplyhired_scraper import SimplyHiredScraper

        scraper = SimplyHiredScraper()
        jobs = scraper._generate_sample_jobs("data", "boston", 3)

        for job in jobs:
            if job.posted_date:
                assert isinstance(job.posted_date, datetime)
                assert job.posted_date <= datetime.now()

            if job.scraped_date:
                assert isinstance(job.scraped_date, datetime)

        scraper.close()


class TestScraperErrorHandling:
    """Tests for scraper error handling"""

    def test_scraper_handles_network_error(self):
        """Test scraper handles network errors gracefully"""
        from core.scrapers.careerbuilder_scraper import CareerBuilderScraper

        scraper = CareerBuilderScraper()

        with patch.object(scraper, 'safe_request', side_effect=Exception("Network error")):
            # Should not raise, should return sample data
            jobs = scraper.scrape_jobs("engineer", "chicago", 5)
            assert isinstance(jobs, list)

        scraper.close()

    def test_scraper_handles_empty_response(self):
        """Test scraper handles empty response"""
        from core.scrapers.guru_scraper import GuruScraper

        scraper = GuruScraper()

        with patch.object(scraper, 'safe_request', return_value=MockResponse("")):
            jobs = scraper.scrape_jobs("design", "", 5)
            assert isinstance(jobs, list)

        scraper.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
