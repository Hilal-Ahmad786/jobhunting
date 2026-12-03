#!/usr/bin/env python3
"""
Unit Tests for Database Operations

Tests CRUD operations and database manager functionality.
"""

import pytest
import os
import tempfile
from datetime import datetime

from core.database.database_manager import DatabaseManager
from core.database.models import (
    Job, Company, Location, Salary, Currency, JobType,
    SearchQuery, UserProfile, Application, ApplicationStatus
)


@pytest.fixture
def db_manager():
    """Create a temporary database for testing"""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    manager = DatabaseManager(path)
    yield manager

    manager.close()
    os.unlink(path)


@pytest.fixture
def sample_job():
    """Create a sample job for testing"""
    return Job(
        title="Software Engineer",
        company=Company(name="Test Corp", industry="Technology"),
        location=Location(city="San Francisco", state="CA", country="USA"),
        description="Build amazing software",
        url="https://example.com/job/123",
        source="LinkedIn",
        job_type=JobType.IT_PROGRAMMING,
        salary=Salary(min_amount=100000, max_amount=150000, currency=Currency.USD),
        posted_date=datetime.now(),
        scraped_date=datetime.now()
    )


class TestDatabaseManager:
    """Tests for DatabaseManager"""

    def test_database_creation(self, db_manager):
        """Test database is created successfully"""
        assert db_manager is not None

    def test_save_job(self, db_manager, sample_job):
        """Test saving a job"""
        job_id = db_manager.save_job(sample_job)
        assert job_id is not None
        assert job_id > 0

    def test_get_job(self, db_manager, sample_job):
        """Test retrieving a job"""
        job_id = db_manager.save_job(sample_job)
        retrieved = db_manager.get_job_by_id(job_id)

        assert retrieved is not None
        assert retrieved.title == sample_job.title
        assert retrieved.company.name == sample_job.company.name

    def test_get_all_jobs(self, db_manager):
        """Test retrieving all jobs"""
        # Save multiple jobs
        for i in range(5):
            job = Job(
                title=f"Engineer {i}",
                company=Company(name=f"Company {i}"),
                location=Location(city="NYC"),
                description=f"Description {i}",
                url=f"https://example.com/job/{i}",
                source="Test",
                job_type=JobType.IT_PROGRAMMING
            )
            db_manager.save_job(job)

        jobs = db_manager.get_jobs()
        assert len(jobs) >= 5

    def test_update_job(self, db_manager, sample_job):
        """Test updating a job"""
        job_id = db_manager.save_job(sample_job)

        # Retrieve and update the job
        sample_job.title = "Senior Software Engineer"
        sample_job.id = job_id
        db_manager.save_job(sample_job)

        retrieved = db_manager.get_job_by_id(job_id)
        assert retrieved.title == "Senior Software Engineer"

    def test_delete_job(self, db_manager, sample_job):
        """Test deleting a job"""
        job_id = db_manager.save_job(sample_job)

        # Delete the job
        result = db_manager.delete_job(job_id)
        assert result is True

        # Verify it's deleted
        retrieved = db_manager.get_job_by_id(job_id)
        assert retrieved is None

    def test_search_jobs(self, db_manager):
        """Test searching jobs"""
        # Save jobs with different titles
        jobs_data = [
            ("Python Developer", "Tech A"),
            ("Java Developer", "Tech B"),
            ("Python Engineer", "Tech C"),
            ("Data Scientist", "Analytics Co"),
        ]

        for title, company in jobs_data:
            job = Job(
                title=title,
                company=Company(name=company),
                location=Location(city="Remote"),
                description=f"Role at {company}",
                url=f"https://example.com/{title.replace(' ', '-')}",
                source="Test",
                job_type=JobType.IT_PROGRAMMING
            )
            db_manager.save_job(job)

        # Search for Python jobs
        results = db_manager.search_jobs("Python")
        assert len(results) >= 2

    def test_search_jobs_by_location(self, db_manager):
        """Test searching jobs by location using advanced search"""
        locations = ["San Francisco", "New York", "San Francisco", "London"]

        for i, city in enumerate(locations):
            job = Job(
                title=f"Engineer {i}",
                company=Company(name=f"Company {i}"),
                location=Location(city=city, country="USA" if city != "London" else "UK"),
                description="Test",
                url=f"https://example.com/{i}",
                source="Test",
                job_type=JobType.IT_PROGRAMMING
            )
            db_manager.save_job(job)

        # Use advanced search with location filter
        results = db_manager.search_jobs_advanced(locations=["San Francisco"])
        assert len(results) >= 2


class TestUserProfileOperations:
    """Tests for UserProfile CRUD operations"""

    def test_save_user_profile(self, db_manager):
        """Test saving user profile"""
        profile = UserProfile(
            name="John Doe",
            email="john@example.com",
            current_title="Software Engineer",
            skills=["Python", "JavaScript", "AWS"],
            experience_years=5
        )

        profile_id = db_manager.save_user_profile(profile)
        assert profile_id is not None

    def test_get_user_profile(self, db_manager):
        """Test retrieving user profile"""
        profile = UserProfile(
            name="Jane Smith",
            email="jane@example.com",
            skills=["Java", "Spring"]
        )

        db_manager.save_user_profile(profile)
        retrieved = db_manager.get_user_profile(email="jane@example.com")

        assert retrieved is not None
        assert retrieved.name == "Jane Smith"
        assert "Java" in retrieved.skills


class TestApplicationOperations:
    """Tests for Application CRUD operations"""

    def test_save_application(self, db_manager, sample_job):
        """Test saving an application"""
        job_id = db_manager.save_job(sample_job)

        application = Application(
            job_id=job_id,
            status=ApplicationStatus.APPLIED,
            applied_date=datetime.now()
        )

        app_id = db_manager.save_application(application)
        assert app_id is not None

    def test_get_applications(self, db_manager, sample_job):
        """Test retrieving applications"""
        job_id = db_manager.save_job(sample_job)

        application = Application(
            job_id=job_id,
            status=ApplicationStatus.APPLIED,
            applied_date=datetime.now()
        )
        db_manager.save_application(application)

        applications = db_manager.get_applications()
        assert len(applications) >= 1

    def test_application_with_status_filter(self, db_manager, sample_job):
        """Test filtering applications by status"""
        job_id = db_manager.save_job(sample_job)

        application = Application(
            job_id=job_id,
            status=ApplicationStatus.APPLIED,
            applied_date=datetime.now()
        )
        db_manager.save_application(application)

        # Get applications with specific status
        applications = db_manager.get_applications(status=ApplicationStatus.APPLIED)
        assert len(applications) >= 1


class TestSearchQueryOperations:
    """Tests for SearchQuery operations"""

    def test_save_search_query(self, db_manager):
        """Test saving search query"""
        query = SearchQuery(
            keywords="python developer",
            locations=["Remote", "San Francisco"],
            job_types=[JobType.IT_PROGRAMMING],
            remote_only=True
        )

        result = db_manager.save_search_query(query, results_count=50, execution_time=2.5)
        assert result is not None

    def test_get_search_history(self, db_manager):
        """Test getting search history"""
        # Save multiple queries
        queries = [
            SearchQuery(keywords="python"),
            SearchQuery(keywords="java"),
            SearchQuery(keywords="javascript"),
        ]

        for q in queries:
            db_manager.save_search_query(q, results_count=10, execution_time=1.0)

        history = db_manager.get_search_history(limit=10)
        assert len(history) >= 3


class TestJobBookmarks:
    """Tests for job bookmark operations"""

    def test_bookmark_job(self, db_manager, sample_job):
        """Test bookmarking a job"""
        job_id = db_manager.save_job(sample_job)

        result = db_manager.bookmark_job(job_id)
        assert result is True

    def test_get_bookmarked_jobs(self, db_manager):
        """Test getting bookmarked jobs"""
        # Save and bookmark multiple jobs
        for i in range(3):
            job = Job(
                title=f"Bookmarked Job {i}",
                company=Company(name=f"Company {i}"),
                location=Location(city="Remote"),
                description="Test",
                url=f"https://example.com/bookmark/{i}",
                source="Test",
                job_type=JobType.IT_PROGRAMMING
            )
            job_id = db_manager.save_job(job)
            db_manager.bookmark_job(job_id)

        bookmarks = db_manager.get_jobs(bookmarked_only=True)
        assert len(bookmarks) >= 3


class TestDatabaseAnalytics:
    """Tests for analytics and statistics"""

    def test_get_database_stats(self, db_manager, sample_job):
        """Test getting database statistics"""
        # Save some jobs
        for i in range(10):
            job = Job(
                title=f"Test Job {i}",
                company=Company(name=f"Company {i}"),
                location=Location(city="Test"),
                description="Test",
                url=f"https://example.com/{i}",
                source="LinkedIn" if i % 2 == 0 else "Indeed",
                job_type=JobType.IT_PROGRAMMING
            )
            db_manager.save_job(job)

        stats = db_manager.get_database_stats()
        assert stats is not None
        assert 'jobs_count' in stats

    def test_calculate_analytics(self, db_manager):
        """Test calculating analytics"""
        # Save some jobs
        for i in range(5):
            job = Job(
                title=f"Job {i}",
                company=Company(name=f"Co {i}"),
                location=Location(city="Test"),
                description="Test",
                url=f"https://example.com/source/{i}",
                source="LinkedIn" if i % 2 == 0 else "Indeed",
                job_type=JobType.IT_PROGRAMMING
            )
            db_manager.save_job(job)

        analytics = db_manager.calculate_current_analytics()
        assert analytics is not None
        assert analytics.total_jobs_found >= 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
