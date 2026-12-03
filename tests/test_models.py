#!/usr/bin/env python3
"""
Unit Tests for Data Models

Tests serialization, deserialization, and validation of all data models.
"""

import pytest
from datetime import datetime
from core.database.models import (
    Job, Company, Location, Salary, Currency, JobType,
    JobRequirements, SearchQuery, UserProfile, Application,
    ApplicationStatus
)


class TestLocation:
    """Tests for Location model"""

    def test_location_creation_basic(self):
        """Test basic location creation"""
        loc = Location(city="San Francisco", state="CA", country="USA")
        assert loc.city == "San Francisco"
        assert loc.state == "CA"
        assert loc.country == "USA"
        assert loc.is_remote is False

    def test_location_remote(self):
        """Test remote location"""
        loc = Location(is_remote=True)
        assert loc.is_remote is True
        assert loc.city is None

    def test_location_to_dict(self):
        """Test location serialization"""
        loc = Location(city="London", country="UK")
        data = loc.to_dict()
        assert data['city'] == "London"
        assert data['country'] == "UK"

    def test_location_reconstruction(self):
        """Test location can be reconstructed from dict"""
        loc = Location(city="Berlin", country="Germany", is_remote=False)
        data = loc.to_dict()
        # Reconstruct using kwargs
        loc2 = Location(**data)
        assert loc2.city == "Berlin"
        assert loc2.country == "Germany"

    def test_location_str(self):
        """Test location string representation"""
        loc = Location(city="Sydney", state="NSW", country="Australia")
        assert "Sydney" in str(loc)


class TestCompany:
    """Tests for Company model"""

    def test_company_creation(self):
        """Test company creation"""
        company = Company(name="Google", industry="Technology")
        assert company.name == "Google"
        assert company.industry == "Technology"

    def test_company_with_website(self):
        """Test company with website"""
        company = Company(
            name="Microsoft",
            website="https://microsoft.com",
            description="Tech giant"
        )
        assert company.website == "https://microsoft.com"

    def test_company_to_dict(self):
        """Test company serialization"""
        company = Company(name="Apple", industry="Technology")
        data = company.to_dict()
        assert data['name'] == "Apple"
        assert data['industry'] == "Technology"

    def test_company_reconstruction(self):
        """Test company reconstruction from dict"""
        company = Company(name="Meta", industry="Social Media")
        data = company.to_dict()
        company2 = Company(**data)
        assert company2.name == "Meta"


class TestSalary:
    """Tests for Salary model"""

    def test_salary_creation(self):
        """Test salary creation"""
        salary = Salary(
            min_amount=100000,
            max_amount=150000,
            currency=Currency.USD,
            period="year"
        )
        assert salary.min_amount == 100000
        assert salary.max_amount == 150000
        assert salary.currency == Currency.USD

    def test_salary_to_dict(self):
        """Test salary serialization"""
        salary = Salary(min_amount=50000, currency=Currency.GBP)
        data = salary.to_dict()
        assert data['min_amount'] == 50000
        assert data['currency'] == 'GBP'

    def test_salary_from_dict(self):
        """Test salary deserialization"""
        data = {
            'min_amount': 80000,
            'max_amount': 120000,
            'currency': 'EUR',
            'period': 'year'
        }
        salary = Salary.from_dict(data)
        assert salary.min_amount == 80000
        assert salary.currency == Currency.EUR


class TestJob:
    """Tests for Job model"""

    def test_job_creation_minimal(self):
        """Test minimal job creation"""
        job = Job(
            title="Software Engineer",
            company=Company(name="Test Corp"),
            location=Location(city="NYC"),
            description="Build software",
            url="https://example.com/job",
            source="LinkedIn",
            job_type=JobType.IT_PROGRAMMING
        )
        assert job.title == "Software Engineer"
        assert job.company.name == "Test Corp"

    def test_job_creation_full(self):
        """Test full job creation"""
        job = Job(
            title="Senior Developer",
            company=Company(name="Big Tech", industry="Technology"),
            location=Location(city="SF", state="CA", country="USA"),
            description="Senior role",
            url="https://example.com/job",
            source="Indeed",
            job_type=JobType.IT_PROGRAMMING,
            salary=Salary(min_amount=150000, currency=Currency.USD),
            posted_date=datetime.now(),
            scraped_date=datetime.now()
        )
        assert job.job_type == JobType.IT_PROGRAMMING
        assert job.salary.min_amount == 150000

    def test_job_to_dict(self):
        """Test job serialization"""
        job = Job(
            title="Data Scientist",
            company=Company(name="Analytics Inc"),
            location=Location(is_remote=True),
            description="ML work",
            url="https://example.com/job",
            source="Glassdoor",
            job_type=JobType.IT_PROGRAMMING
        )
        data = job.to_dict()
        assert data['title'] == "Data Scientist"
        assert data['company']['name'] == "Analytics Inc"
        assert data['location']['is_remote'] is True

    def test_job_with_string_company(self):
        """Test job with string company (auto-converts)"""
        job = Job(
            title="DevOps Engineer",
            company="Cloud Corp",  # String will be converted to Company
            location=Location(city="Seattle", country="USA"),
            description="Infrastructure work",
            url="https://example.com/job",
            source="Dice",
            job_type=JobType.IT_PROGRAMMING
        )
        assert job.company.name == "Cloud Corp"

    def test_job_get_summary(self):
        """Test job summary generation"""
        job = Job(
            title="Python Developer",
            company=Company(name="Tech Co"),
            location=Location(city="NYC", country="USA"),
            description="Python development",
            url="https://example.com/job",
            source="LinkedIn",
            job_type=JobType.IT_PROGRAMMING
        )
        summary = job.get_summary()
        assert "Python Developer" in summary
        assert "Tech Co" in summary


class TestSearchQuery:
    """Tests for SearchQuery model"""

    def test_search_query_creation(self):
        """Test search query creation"""
        query = SearchQuery(
            keywords="python developer",
            locations=["San Francisco", "Remote"],
            job_types=[JobType.IT_PROGRAMMING]
        )
        assert query.keywords == "python developer"
        assert "Remote" in query.locations

    def test_search_query_with_salary(self):
        """Test search query with salary filter"""
        query = SearchQuery(
            keywords="engineer",
            salary_min=80000,
            salary_currency=Currency.USD
        )
        assert query.salary_min == 80000
        assert query.salary_currency == Currency.USD

    def test_search_query_remote_only(self):
        """Test remote only search"""
        query = SearchQuery(
            keywords="frontend",
            remote_only=True
        )
        assert query.remote_only is True

    def test_search_query_to_dict(self):
        """Test search query serialization"""
        query = SearchQuery(
            keywords="java",
            job_types=[JobType.IT_PROGRAMMING, JobType.FREELANCE]
        )
        data = query.to_dict()
        assert data['keywords'] == "java"
        assert len(data['job_types']) == 2


class TestUserProfile:
    """Tests for UserProfile model"""

    def test_user_profile_creation(self):
        """Test user profile creation"""
        profile = UserProfile(
            name="John Doe",
            email="john@example.com",
            current_title="Software Engineer"
        )
        assert profile.name == "John Doe"
        assert profile.email == "john@example.com"

    def test_user_profile_with_skills(self):
        """Test user profile with skills"""
        profile = UserProfile(
            name="Jane Smith",
            email="jane@example.com",
            skills=["Python", "JavaScript", "AWS"],
            experience_years=5
        )
        assert "Python" in profile.skills
        assert profile.experience_years == 5

    def test_user_profile_with_preferences(self):
        """Test user profile with job preferences"""
        profile = UserProfile(
            name="Bob Wilson",
            email="bob@example.com",
            preferred_job_types=[JobType.IT_PROGRAMMING, JobType.FREELANCE],
            preferred_locations=["Remote", "New York"]
        )
        assert JobType.IT_PROGRAMMING in profile.preferred_job_types
        assert "Remote" in profile.preferred_locations

    def test_user_profile_add_skill(self):
        """Test adding skills to profile"""
        profile = UserProfile(
            name="Test User",
            email="test@example.com"
        )
        profile.add_skill("Python")
        profile.add_skill("JavaScript")
        profile.add_skill("Python")  # Duplicate - should not be added
        assert len(profile.skills) == 2
        assert "Python" in profile.skills


class TestApplication:
    """Tests for Application model"""

    def test_application_creation(self):
        """Test application creation"""
        app = Application(
            job_id=1,
            status=ApplicationStatus.APPLIED,
            applied_date=datetime.now()
        )
        assert app.status == ApplicationStatus.APPLIED
        assert app.job_id == 1

    def test_application_status_progression(self):
        """Test application status changes"""
        app = Application(
            job_id=1,
            status=ApplicationStatus.DRAFT
        )
        assert app.status == ApplicationStatus.DRAFT

        # Update status
        app.update_status(ApplicationStatus.APPLIED, "Applied via website")
        assert app.status == ApplicationStatus.APPLIED
        assert len(app.communications) == 1

        app.update_status(ApplicationStatus.INTERVIEW_SCHEDULED, "Interview scheduled")
        assert app.status == ApplicationStatus.INTERVIEW_SCHEDULED

    def test_application_add_communication(self):
        """Test adding communication to application"""
        app = Application(job_id=1)
        app.add_communication("email", "Thank you email sent")
        app.add_communication("phone", "Phone screen completed")
        assert len(app.communications) == 2


class TestJobRequirements:
    """Tests for JobRequirements model"""

    def test_requirements_creation(self):
        """Test job requirements creation"""
        reqs = JobRequirements(
            skills_required=["Python", "SQL", "AWS"],
            experience_years=3,
            education_level="bachelor"
        )
        assert "Python" in reqs.skills_required
        assert reqs.experience_years == 3

    def test_requirements_with_preferred(self):
        """Test requirements with preferred skills"""
        reqs = JobRequirements(
            skills_required=["Java"],
            skills_preferred=["Kubernetes", "Docker"],
            experience_years=5
        )
        assert "Kubernetes" in reqs.skills_preferred

    def test_requirements_to_dict(self):
        """Test requirements serialization"""
        reqs = JobRequirements(
            skills_required=["Python"],
            skills_preferred=["AWS"],
            experience_years=3,
            education_level="bachelor"
        )
        data = reqs.to_dict()
        assert "Python" in data['skills_required']
        assert data['experience_years'] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
