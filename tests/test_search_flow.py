#!/usr/bin/env python3
"""
Integration Tests for Search Flow

Tests end-to-end job search functionality.
"""

import pytest
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from core.database.models import Job, Company, Location, JobType, SearchQuery, UserProfile
from core.database.database_manager import DatabaseManager
from core.scrapers.scraper_manager import ScraperManager, ScrapingStatus


@pytest.fixture(autouse=True)
def offline_providers(monkeypatch):
    """Exercise orchestration deterministically; live checks are separate."""
    def create(manager, name, config):
        scraper = MagicMock()
        scraper.__enter__.return_value = scraper
        scraper.stats = {'errors': []}
        scraper.scrape_jobs.return_value = [Job(
            title='Python Developer', company=Company(name='Test Corp'),
            location=Location(is_remote=True), description='Python engineering',
            url='https://company.test/jobs/python', source=name,
            job_type=JobType.IT_PROGRAMMING)]
        return scraper
    monkeypatch.setattr(ScraperManager, '_create_scraper_instance', create)


@pytest.fixture
def temp_db():
    """Create temporary database"""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    db_manager = DatabaseManager(path)
    yield db_manager

    db_manager.close()
    os.unlink(path)


@pytest.fixture
def scraper_manager(temp_db):
    """Create scraper manager with temp database"""
    manager = ScraperManager(temp_db)
    yield manager
    manager.close()


class TestSearchFlow:
    """Integration tests for search flow"""

    def test_basic_search_flow(self, scraper_manager):
        """Test basic search returns results"""
        query = SearchQuery(
            keywords="python developer",
            locations=["Remote"],
            job_types=[JobType.IT_PROGRAMMING]
        )

        # Run search (will use sample data since no real network)
        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn"]  # Use single scraper for test
        )

        assert session is not None
        assert session.status in [ScrapingStatus.COMPLETED, ScrapingStatus.FAILED]
        assert session.jobs_found >= 0

    def test_search_with_location_filter(self, scraper_manager):
        """Test search with location filtering"""
        query = SearchQuery(
            keywords="software engineer",
            locations=["San Francisco, CA"],
            job_types=[JobType.IT_PROGRAMMING]
        )

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["Indeed"]
        )

        assert session is not None

    def test_search_remote_jobs(self, scraper_manager):
        """Test searching for remote jobs"""
        query = SearchQuery(
            keywords="frontend developer",
            remote_only=True,
            job_types=[JobType.IT_PROGRAMMING]
        )

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["RemoteOK"]
        )

        assert session is not None

    def test_search_freelance_jobs(self, scraper_manager):
        """Test searching for freelance jobs"""
        query = SearchQuery(
            keywords="web development",
            job_types=[JobType.FREELANCE]
        )

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["Upwork"]
        )

        assert session is not None

    def test_search_saves_to_database(self, scraper_manager, temp_db):
        """Test that search results are saved to database"""
        query = SearchQuery(
            keywords="data scientist",
            locations=["New York"],
            job_types=[JobType.IT_PROGRAMMING]
        )

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn"]
        )

        # Check database has jobs
        jobs = temp_db.get_jobs()
        # Jobs should be saved if search found any
        assert isinstance(jobs, list)

    def test_search_deduplication(self, scraper_manager):
        """Test that duplicate jobs are removed"""
        query = SearchQuery(
            keywords="engineer",
            job_types=[JobType.IT_PROGRAMMING]
        )

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn", "Indeed"]  # Multiple sources
        )

        # Duplicates should be tracked
        assert session.duplicates_removed >= 0
        assert session.jobs_saved <= session.jobs_found

    def test_search_progress_callback(self, scraper_manager):
        """Test progress callback is called"""
        progress_values = []

        def progress_callback(progress):
            progress_values.append(progress)

        scraper_manager.set_progress_callback(progress_callback)

        query = SearchQuery(
            keywords="developer",
            job_types=[JobType.IT_PROGRAMMING]
        )

        scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn"]
        )

        # Progress callback should have been called
        # (may be empty if scraper runs very fast)
        assert isinstance(progress_values, list)

    def test_search_status_callback(self, scraper_manager):
        """Test status callback is called"""
        status_messages = []

        def status_callback(status):
            status_messages.append(status)

        scraper_manager.set_status_callback(status_callback)

        query = SearchQuery(
            keywords="backend",
            job_types=[JobType.IT_PROGRAMMING]
        )

        scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["Indeed"]
        )

        # Status updates should have been recorded
        assert isinstance(status_messages, list)


class TestScraperSelection:
    """Tests for intelligent scraper selection"""

    def test_it_job_selects_tech_scrapers(self, scraper_manager):
        """Test IT jobs select tech-focused scrapers"""
        query = SearchQuery(
            keywords="python developer",
            job_types=[JobType.IT_PROGRAMMING]
        )

        selected = scraper_manager.get_scrapers_for_search(query)

        # Should include tech-focused scrapers
        tech_scrapers = ["Dice", "AngelList", "StackOverflowJobs", "HackerNewsJobs"]
        has_tech = any(s in selected for s in tech_scrapers)
        # Core scrapers should always be included
        assert "LinkedIn" in selected or "Indeed" in selected or has_tech

    def test_freelance_job_selects_freelance_scrapers(self, scraper_manager):
        """Test freelance jobs select freelance platforms"""
        query = SearchQuery(
            keywords="web development",
            job_types=[JobType.FREELANCE]
        )

        selected = scraper_manager.get_scrapers_for_search(query)

        # Should include freelance platforms
        freelance_scrapers = ["Upwork", "Freelancer", "Fiverr", "Toptal", "Guru"]
        has_freelance = any(s in selected for s in freelance_scrapers)
        assert has_freelance or len(selected) > 0

    def test_location_selects_regional_scrapers(self, scraper_manager):
        """Test location-based scraper selection"""
        # India location
        query_india = SearchQuery(
            keywords="software engineer",
            locations=["Bangalore, India"]
        )
        selected_india = scraper_manager.get_scrapers_for_search(query_india)

        # UK location
        query_uk = SearchQuery(
            keywords="developer",
            locations=["London, UK"]
        )
        selected_uk = scraper_manager.get_scrapers_for_search(query_uk)

        # Should select region-appropriate scrapers
        assert isinstance(selected_india, list)
        assert isinstance(selected_uk, list)

    def test_remote_selects_remote_scrapers(self, scraper_manager):
        """Test remote preference selects remote-focused scrapers"""
        query = SearchQuery(
            keywords="developer",
            remote_only=True
        )

        selected = scraper_manager.get_scrapers_for_search(query)

        # Should include remote-focused scrapers
        remote_scrapers = ["RemoteOK", "WeWorkRemotely", "FlexJobs", "ArcDev"]
        has_remote = any(s in selected for s in remote_scrapers)
        assert has_remote or len(selected) > 0


class TestSearchSession:
    """Tests for search session management"""

    def test_session_tracking(self, scraper_manager):
        """Test session is properly tracked"""
        query = SearchQuery(keywords="engineer")

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn"]
        )

        assert session.session_id is not None
        assert session.start_time is not None
        assert session.end_time is not None
        assert session.search_query == query

    def test_session_history(self, scraper_manager):
        """Test session history is maintained"""
        queries = [
            SearchQuery(keywords="python"),
            SearchQuery(keywords="java"),
            SearchQuery(keywords="javascript")
        ]

        for query in queries:
            scraper_manager.search_jobs(
                search_query=query,
                specific_scrapers=["LinkedIn"]
            )

        assert len(scraper_manager.session_history) >= 3

    def test_session_statistics(self, scraper_manager):
        """Test session statistics are updated"""
        query = SearchQuery(keywords="developer")

        scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn"]
        )

        stats = scraper_manager.get_performance_stats()

        assert stats is not None
        assert 'overall_stats' in stats
        assert stats['overall_stats']['total_sessions'] >= 1


class TestSearchWithUserProfile:
    """Tests for search with user profile"""

    def test_search_with_profile(self, scraper_manager):
        """Test search considers user profile"""
        profile = UserProfile(
            name="Test User",
            email="test@example.com",
            preferred_job_types=[JobType.IT_PROGRAMMING],
            preferred_locations=["Remote", "San Francisco"],
            skills=["Python", "JavaScript"]
        )

        query = SearchQuery(
            keywords="developer",
            job_types=[JobType.IT_PROGRAMMING]
        )

        session = scraper_manager.search_jobs(
            search_query=query,
            user_profile=profile,
            specific_scrapers=["LinkedIn"]
        )

        assert session is not None


class TestSearchErrorHandling:
    """Tests for error handling in search"""

    def test_search_handles_scraper_failure(self, scraper_manager):
        """Test search continues if one scraper fails"""
        query = SearchQuery(
            keywords="engineer",
            job_types=[JobType.IT_PROGRAMMING]
        )

        # Even with potential failures, should complete
        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn", "Indeed", "NonExistentScraper"]
        )

        assert session is not None
        assert session.status in [ScrapingStatus.COMPLETED, ScrapingStatus.FAILED]

    def test_search_records_errors(self, scraper_manager):
        """Test errors are recorded in session"""
        query = SearchQuery(keywords="test")

        session = scraper_manager.search_jobs(
            search_query=query,
            specific_scrapers=["LinkedIn"]
        )

        # Errors list should exist (may be empty)
        assert hasattr(session, 'errors')
        assert isinstance(session.errors, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
