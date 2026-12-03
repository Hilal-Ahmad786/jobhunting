#!/usr/bin/env python3
"""
Unit Tests for CV Optimizer

Tests CV optimization functionality with mocked OpenAI calls.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from core.database.models import Job, Company, Location, JobType, UserProfile


class MockOpenAIResponse:
    """Mock OpenAI API response"""
    def __init__(self, content="Optimized CV content"):
        self.choices = [Mock(message=Mock(content=content))]


class TestCVOptimizer:
    """Tests for CVOptimizer"""

    @pytest.fixture
    def sample_user_profile(self):
        """Create sample user profile"""
        return UserProfile(
            name="John Doe",
            email="john@example.com",
            current_title="Software Engineer",
            skills=["Python", "JavaScript", "React", "AWS", "Docker"],
            experience_years=5,
            education=[{
                "degree": "Bachelor's in Computer Science",
                "institution": "MIT",
                "year": 2018
            }]
        )

    @pytest.fixture
    def sample_job(self):
        """Create sample job"""
        return Job(
            title="Senior Python Developer",
            company=Company(name="Big Tech Inc", industry="Technology"),
            location=Location(city="San Francisco", state="CA", country="USA"),
            description="""
            We are looking for a Senior Python Developer with:
            - 5+ years of Python experience
            - Experience with Django or Flask
            - AWS cloud services experience
            - Strong problem-solving skills
            - Experience with React is a plus
            """,
            url="https://example.com/job/123",
            source="LinkedIn",
            job_type=JobType.IT_PROGRAMMING
        )

    @patch('openai.api_key', 'test-key')
    def test_cv_optimizer_initialization(self):
        """Test CV optimizer initialization"""
        from core.ai.cv_optimizer import CVOptimizer

        optimizer = CVOptimizer(api_key="test-key")
        assert optimizer is not None
        assert optimizer.api_key == "test-key"

    @patch('openai.api_key', 'test-key')
    def test_optimize_cv_for_job_method_exists(self, sample_user_profile, sample_job):
        """Test that optimize_cv_for_job method exists and is callable"""
        from core.ai.cv_optimizer import CVOptimizer

        optimizer = CVOptimizer(api_key="test-key")

        # Verify method exists and has correct signature
        assert hasattr(optimizer, 'optimize_cv_for_job')
        assert callable(optimizer.optimize_cv_for_job)

        # Method signature should accept user_profile and job
        import inspect
        sig = inspect.signature(optimizer.optimize_cv_for_job)
        params = list(sig.parameters.keys())
        assert 'user_profile' in params
        assert 'job' in params

    @patch('openai.api_key', 'test-key')
    def test_optimizer_has_cv_formats(self):
        """Test optimizer has CV format templates"""
        from core.ai.cv_optimizer import CVOptimizer

        optimizer = CVOptimizer(api_key="test-key")

        assert hasattr(optimizer, 'cv_formats')
        assert 'us' in optimizer.cv_formats
        assert 'eu' in optimizer.cv_formats
        assert 'uk' in optimizer.cv_formats
        assert 'freelance' in optimizer.cv_formats

    @patch('openai.api_key', 'test-key')
    def test_optimizer_has_job_type_prompts(self):
        """Test optimizer has job type specific prompts"""
        from core.ai.cv_optimizer import CVOptimizer

        optimizer = CVOptimizer(api_key="test-key")

        assert hasattr(optimizer, 'job_type_prompts')
        assert JobType.IT_PROGRAMMING in optimizer.job_type_prompts
        assert JobType.CIVIL_ENGINEERING in optimizer.job_type_prompts


class TestCVAnalyzer:
    """Tests for CV analysis functionality"""

    @patch('openai.api_key', 'test-key')
    def test_optimizer_can_analyze_job(self):
        """Test optimizer can analyze job requirements"""
        from core.ai.cv_optimizer import CVOptimizer

        optimizer = CVOptimizer(api_key="test-key")

        job = Job(
            title="DevOps Engineer",
            company=Company(name="Tech Co"),
            location=Location(city="Remote"),
            description="Need Kubernetes, CI/CD, Python experience",
            url="https://example.com",
            source="Test",
            job_type=JobType.IT_PROGRAMMING
        )

        # Check that internal analysis method exists
        assert hasattr(optimizer, '_analyze_job_requirements')

    @patch('openai.api_key', 'test-key')
    def test_optimizer_can_analyze_skills_gap(self):
        """Test optimizer can analyze skills gap"""
        from core.ai.cv_optimizer import CVOptimizer

        optimizer = CVOptimizer(api_key="test-key")

        # Check that internal skills gap analysis method exists
        assert hasattr(optimizer, '_analyze_skills_gap')


class TestOptimizationResult:
    """Tests for OptimizationResult dataclass"""

    def test_optimization_result_creation(self):
        """Test OptimizationResult dataclass"""
        from core.ai.cv_optimizer import OptimizationResult

        result = OptimizationResult(
            optimized_cv="Test CV content",
            cover_letter="Test cover letter",
            match_score=85.0,
            improvements_made=["Added keywords", "Reordered sections"],
            ats_score=90.0,
            keywords_added=["Python", "AWS"],
            sections_reordered=["Experience", "Skills"],
            optimization_time=2.5
        )

        assert result.optimized_cv == "Test CV content"
        assert result.match_score == 85.0
        assert result.ats_score == 90.0

    def test_optimization_result_to_dict(self):
        """Test OptimizationResult to_dict method"""
        from core.ai.cv_optimizer import OptimizationResult

        result = OptimizationResult(
            optimized_cv="CV content",
            cover_letter="Letter",
            match_score=80.0,
            improvements_made=[],
            ats_score=85.0,
            keywords_added=[],
            sections_reordered=[],
            optimization_time=1.0
        )

        data = result.to_dict()
        assert isinstance(data, dict)
        assert 'optimized_cv' in data
        assert 'match_score' in data


class TestSkillsGapAnalysis:
    """Tests for SkillsGapAnalysis dataclass"""

    def test_skills_gap_analysis_creation(self):
        """Test SkillsGapAnalysis dataclass"""
        from core.ai.cv_optimizer import SkillsGapAnalysis

        analysis = SkillsGapAnalysis(
            matching_skills=["Python", "AWS"],
            missing_skills=["Kubernetes"],
            transferable_skills=["Docker"],
            skill_match_percentage=75.0,
            recommendations=["Learn Kubernetes"]
        )

        assert "Python" in analysis.matching_skills
        assert "Kubernetes" in analysis.missing_skills
        assert analysis.skill_match_percentage == 75.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
