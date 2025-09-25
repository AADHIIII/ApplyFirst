"""Integration tests for optimization service with other services."""

import pytest
from datetime import date

from resume_optimizer.services.optimization import OptimizationService
from resume_optimizer.models.profile import ProfileData, Skill, WorkExperience, Education
from resume_optimizer.models.analysis import (
    IdealCandidate, SkillRequirement, EducationRequirement, ExperienceRequirement
)


@pytest.fixture
def optimization_service():
    """Create optimization service instance."""
    return OptimizationService()


@pytest.fixture
def sample_profile():
    """Create a sample user profile for integration testing."""
    return ProfileData(
        name="Jane Smith",
        email="jane@example.com",
        phone="555-123-4567",
        location="New York, NY",
        summary="Experienced software engineer with 5 years in web development",
        skills=[
            Skill(name="Python", category="technical", proficiency="advanced", years_experience=5),
            Skill(name="JavaScript", category="technical", proficiency="intermediate", years_experience=3),
            Skill(name="React", category="technical", proficiency="intermediate", years_experience=2),
            Skill(name="Communication", category="soft", proficiency="advanced"),
            Skill(name="Leadership", category="soft", proficiency="intermediate")
        ],
        experience=[
            WorkExperience(
                title="Senior Software Engineer",
                company="Tech Solutions Inc",
                start_date=date(2020, 1, 1),
                end_date=date(2024, 1, 1),
                description="Led development of web applications using Python and React",
                achievements=[
                    "Improved application performance by 40%",
                    "Led team of 5 developers",
                    "Reduced deployment time by 60%"
                ],
                technologies=["Python", "Django", "React", "PostgreSQL", "AWS"]
            ),
            WorkExperience(
                title="Software Developer",
                company="StartupCorp",
                start_date=date(2019, 1, 1),
                end_date=date(2020, 1, 1),
                description="Developed full-stack web applications",
                achievements=["Built 3 major features", "Mentored junior developers"],
                technologies=["Python", "Flask", "JavaScript", "MySQL"]
            )
        ],
        education=[
            Education(
                degree="Bachelor of Science in Computer Science",
                institution="State University",
                graduation_year=2018,
                gpa=3.7
            )
        ]
    )


@pytest.fixture
def senior_role_ideal_candidate():
    """Create ideal candidate for a senior software engineer role."""
    return IdealCandidate(
        required_skills=[
            SkillRequirement(
                name="Python",
                category="technical",
                proficiency_level="expert",
                years_required=5,
                is_mandatory=True
            ),
            SkillRequirement(
                name="React",
                category="technical",
                proficiency_level="advanced",
                years_required=3,
                is_mandatory=True
            ),
            SkillRequirement(
                name="AWS",
                category="technical",
                proficiency_level="intermediate",
                years_required=2,
                is_mandatory=True
            ),
            SkillRequirement(
                name="Docker",
                category="technical",
                proficiency_level="intermediate",
                is_mandatory=False
            ),
            SkillRequirement(
                name="Leadership",
                category="soft",
                proficiency_level="advanced",
                is_mandatory=True
            )
        ],
        preferred_education=[
            EducationRequirement(
                degree_level="bachelor",
                field_of_study=["Computer Science", "Software Engineering"],
                is_mandatory=True
            )
        ],
        experience_requirements=ExperienceRequirement(
            min_years_total=5,
            min_years_relevant=4,
            leadership_required=True
        ),
        personality_traits=["problem-solving", "team collaboration", "innovation"],
        cultural_fit_indicators=["continuous learning", "mentorship", "technical excellence"],
        quantified_outcomes=[
            "improve system performance by 30%",
            "lead teams of 5+ developers",
            "reduce deployment time by 50%"
        ],
        confidence_score=0.9
    )


class TestOptimizationIntegration:
    """Integration tests for optimization service."""
    
    @pytest.mark.asyncio
    async def test_complete_optimization_workflow(
        self, 
        optimization_service, 
        sample_profile, 
        senior_role_ideal_candidate
    ):
        """Test complete optimization workflow from comparison to final optimization."""
        
        # Step 1: Compare profile to ideal candidate
        comparison = await optimization_service.compare_profile_to_ideal(
            sample_profile, 
            senior_role_ideal_candidate
        )
        
        assert comparison is not None
        assert comparison.confidence_level == senior_role_ideal_candidate.confidence_score
        
        # Should identify some matches (Python, React, Leadership)
        assert len(comparison.matching_skills) > 0
        
        # Should identify missing Docker skill
        assert "Docker" in comparison.missing_skills
        
        # Should identify Python proficiency gap (advanced vs expert)
        assert "Python" in comparison.skill_gaps or "Python" in comparison.matching_skills
        
        # Step 2: Calculate match score
        match_score = await optimization_service.calculate_match_score(comparison)
        
        assert match_score is not None
        assert 30 <= match_score.overall_score <= 95  # Should be reasonable match
        assert match_score.skills_score > 0
        assert match_score.experience_score > 0
        assert match_score.education_score > 0
        
        # Should have a valid match quality assessment
        assert match_score.match_quality in ["Good Match", "Excellent Match", "Fair Match", "Poor Match"]
        
        # Step 3: Generate recommendations
        recommendations = await optimization_service.generate_recommendations(
            comparison, 
            sample_profile, 
            senior_role_ideal_candidate
        )
        
        assert recommendations is not None
        assert len(recommendations) <= 5
        assert len(recommendations) > 0
        
        # Should have high-priority recommendations
        high_priority = [r for r in recommendations if r.priority <= 2]
        assert len(high_priority) > 0
        
        # Should recommend adding Docker skill
        docker_rec = any("docker" in r.description.lower() for r in recommendations)
        assert docker_rec
        
        # Step 4: Apply optimizations
        optimized_profile = await optimization_service.apply_optimizations(
            sample_profile, 
            recommendations
        )
        
        assert optimized_profile is not None
        assert optimized_profile.original_profile == sample_profile
        assert optimized_profile.optimized_profile != sample_profile
        assert len(optimized_profile.applied_recommendations) > 0
        
        # Should show improvement
        assert optimized_profile.overall_improvement > 0
        
        # Should have added new skills
        original_skill_names = {skill.name.lower() for skill in sample_profile.skills}
        optimized_skill_names = {skill.name.lower() for skill in optimized_profile.optimized_profile.skills}
        
        # Should have more skills after optimization
        assert len(optimized_skill_names) >= len(original_skill_names)
    
    @pytest.mark.asyncio
    async def test_high_match_profile_optimization(
        self, 
        optimization_service, 
        senior_role_ideal_candidate
    ):
        """Test optimization for a profile that already matches well."""
        
        # Create a profile that closely matches the ideal candidate
        high_match_profile = ProfileData(
            name="Expert Developer",
            email="expert@example.com",
            phone="555-987-6543",
            location="Silicon Valley, CA",
            summary="Expert software engineer with 8 years of experience",
            skills=[
                Skill(name="Python", category="technical", proficiency="expert", years_experience=8),
                Skill(name="React", category="technical", proficiency="advanced", years_experience=5),
                Skill(name="AWS", category="technical", proficiency="advanced", years_experience=4),
                Skill(name="Docker", category="technical", proficiency="intermediate", years_experience=3),
                Skill(name="Leadership", category="soft", proficiency="expert", years_experience=5)
            ],
            experience=[
                WorkExperience(
                    title="Tech Lead",
                    company="Major Tech Corp",
                    start_date=date(2016, 1, 1),
                    end_date=date(2024, 1, 1),
                    description="Led multiple engineering teams and architected scalable systems",
                    achievements=[
                        "Improved system performance by 50%",
                        "Led teams of 10+ developers",
                        "Reduced deployment time by 70%"
                    ],
                    technologies=["Python", "React", "AWS", "Docker", "Kubernetes"]
                )
            ],
            education=[
                Education(
                    degree="Master of Science in Computer Science",
                    institution="Top University",
                    graduation_year=2015,
                    gpa=3.9
                )
            ]
        )
        
        comparison = await optimization_service.compare_profile_to_ideal(
            high_match_profile, 
            senior_role_ideal_candidate
        )
        
        match_score = await optimization_service.calculate_match_score(comparison)
        
        # Should have high match score
        assert match_score.overall_score >= 80
        assert match_score.match_quality in ["Excellent Match", "Good Match"]
        
        # Should have fewer gaps
        assert comparison.total_gaps <= 2
        
        # Should have many strengths
        assert comparison.total_strengths >= 3
    
    @pytest.mark.asyncio
    async def test_low_match_profile_optimization(
        self, 
        optimization_service, 
        senior_role_ideal_candidate
    ):
        """Test optimization for a profile with significant gaps."""
        
        # Create a junior profile with many gaps
        junior_profile = ProfileData(
            name="Junior Developer",
            email="junior@example.com",
            phone="555-111-2222",
            location="Austin, TX",
            summary="Recent graduate with 1 year of experience",
            skills=[
                Skill(name="Python", category="technical", proficiency="beginner", years_experience=1),
                Skill(name="HTML", category="technical", proficiency="intermediate", years_experience=1)
            ],
            experience=[
                WorkExperience(
                    title="Junior Developer",
                    company="Small Company",
                    start_date=date(2023, 1, 1),
                    end_date=date(2024, 1, 1),
                    description="Worked on basic web development tasks",
                    achievements=["Completed assigned tasks on time"],
                    technologies=["Python", "HTML", "CSS"]
                )
            ],
            education=[
                Education(
                    degree="Bachelor of Science in Computer Science",
                    institution="Local University",
                    graduation_year=2022,
                    gpa=3.2
                )
            ]
        )
        
        comparison = await optimization_service.compare_profile_to_ideal(
            junior_profile, 
            senior_role_ideal_candidate
        )
        
        match_score = await optimization_service.calculate_match_score(comparison)
        
        # Should have lower match score
        assert match_score.overall_score <= 60
        
        # Should have many gaps
        assert comparison.total_gaps >= 4
        
        # Should identify missing critical skills
        assert "React" in comparison.missing_skills
        assert "AWS" in comparison.missing_skills
        assert "Docker" in comparison.missing_skills
        
        # Should identify experience gaps
        assert len(comparison.experience_gaps) > 0
        
        recommendations = await optimization_service.generate_recommendations(
            comparison, 
            junior_profile, 
            senior_role_ideal_candidate
        )
        
        # Should generate many high-priority recommendations
        high_priority_recs = [r for r in recommendations if r.priority <= 2]
        assert len(high_priority_recs) >= 2
        
        # Should focus on adding missing critical skills
        skill_additions = [r for r in recommendations if r.category == "skills" and r.action == "add"]
        assert len(skill_additions) > 0
    
    @pytest.mark.asyncio
    async def test_recommendation_priority_ordering(
        self, 
        optimization_service, 
        sample_profile, 
        senior_role_ideal_candidate
    ):
        """Test that recommendations are properly prioritized."""
        
        comparison = await optimization_service.compare_profile_to_ideal(
            sample_profile, 
            senior_role_ideal_candidate
        )
        
        recommendations = await optimization_service.generate_recommendations(
            comparison, 
            sample_profile, 
            senior_role_ideal_candidate
        )
        
        # Recommendations should be sorted by priority
        priorities = [r.priority for r in recommendations]
        assert priorities == sorted(priorities)
        
        # High-priority recommendations should have high impact scores
        for rec in recommendations:
            if rec.priority == 1:
                assert rec.impact_score >= 7.0
            elif rec.priority <= 2:
                assert rec.impact_score >= 6.0
        
        # Should have actionable descriptions
        for rec in recommendations:
            assert len(rec.description) >= 10
            assert len(rec.reasoning) >= 10
            assert rec.section_target in [
                "skills", "experience", "projects", "summary", "education"
            ]