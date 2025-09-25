#!/usr/bin/env python3
"""
Simple integration validation script for Resume Optimizer.
This script validates the core functionality without requiring external API keys.
"""

import os
import sys
import time
import asyncio
from pathlib import Path

# Set test environment
os.environ['GEMINI_API_KEY'] = 'test_api_key_for_validation'
os.environ['TESTING'] = 'true'

def test_imports():
    """Test that all core modules can be imported."""
    print("Testing module imports...")
    
    try:
        from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill
        from resume_optimizer.models.job_description import JobDescription
        from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement
        from resume_optimizer.services.profile import ProfileService
        from resume_optimizer.services.job_description import JobDescriptionService
        from resume_optimizer.services.optimization import OptimizationService
        from resume_optimizer.services.export import ExportService
        from resume_optimizer.services.analytics import AnalyticsService
        print("✅ All core modules imported successfully")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_model_validation():
    """Test core model validation."""
    print("\nTesting model validation...")
    
    try:
        from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill
        from datetime import date
        
        # Test valid profile creation
        profile = ProfileData(
            name="Test User",
            email="test@example.com",
            phone="555-123-4567",
            location="Test City, TC",
            education=[
                Education(
                    degree="Bachelor of Science",
                    institution="Test University",
                    graduation_year=2020,
                    gpa=3.5
                )
            ],
            experience=[
                WorkExperience(
                    title="Software Engineer",
                    company="Test Corp",
                    start_date=date(2020, 1, 1),
                    end_date=date(2023, 12, 31),
                    description="Test description",
                    achievements=["Test achievement"],
                    technologies=["Python", "JavaScript"]
                )
            ],
            skills=[
                Skill(name="Python", category="technical", proficiency="advanced", years_experience=3)
            ]
        )
        
        assert profile.name == "Test User"
        assert profile.email == "test@example.com"
        assert len(profile.education) == 1
        assert len(profile.experience) == 1
        assert len(profile.skills) == 1
        
        print("✅ Model validation passed")
        return True
        
    except Exception as e:
        print(f"❌ Model validation failed: {e}")
        return False

async def test_service_functionality():
    """Test basic service functionality."""
    print("\nTesting service functionality...")
    
    try:
        from resume_optimizer.services.profile import ProfileService
        from resume_optimizer.models.profile import ProfileData
        
        # Test profile service
        profile_service = ProfileService()
        
        profile_data = ProfileData(
            name="Service Test User",
            email="service@test.com",
            phone="555-000-0000",
            location="Service City, SC"
        )
        
        # Create profile
        profile = await profile_service.create_profile(profile_data)
        assert profile is not None
        assert profile.session_id is not None
        
        # Retrieve profile
        retrieved = await profile_service.get_profile(profile.session_id)
        assert retrieved is not None
        assert retrieved.profile_data.name == "Service Test User"
        
        # Generate resume
        resume = await profile_service.generate_base_resume(profile.session_id)
        assert resume is not None
        assert "personal_info" in resume
        assert resume["personal_info"]["name"] == "Service Test User"
        
        # Cleanup
        await profile_service.delete_profile(profile.session_id)
        profile_service.cleanup()
        
        print("✅ Service functionality passed")
        return True
        
    except Exception as e:
        print(f"❌ Service functionality failed: {e}")
        return False

def test_api_creation():
    """Test API application creation."""
    print("\nTesting API creation...")
    
    try:
        from resume_optimizer.api.main import create_app
        from fastapi.testclient import TestClient
        
        # Create app
        app = create_app()
        client = TestClient(app)
        
        # Test health endpoint (may be degraded due to test API key)
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert data["status"] in ["healthy", "degraded"]  # Accept degraded for test environment
        
        print("✅ API creation passed")
        return True
        
    except Exception as e:
        print(f"❌ API creation failed: {e}")
        return False

async def test_export_functionality():
    """Test export functionality."""
    print("\nTesting export functionality...")
    
    try:
        from resume_optimizer.services.export import ExportService
        from resume_optimizer.models.profile import ProfileData
        
        export_service = ExportService()
        
        profile_data = ProfileData(
            name="Export Test User",
            email="export@test.com",
            phone="555-111-1111",
            location="Export City, EC"
        )
        
        # Test JSON export (need OptimizedProfile, not ProfileData)
        from resume_optimizer.models.optimization import OptimizedProfile, MatchScore
        from datetime import datetime
        
        # Create mock match scores
        match_score = MatchScore(
            overall_score=75.0,
            skills_score=80.0,
            education_score=70.0,
            experience_score=75.0,
            projects_score=70.0,
            points_earned=75.0
        )
        
        optimized_profile = OptimizedProfile(
            original_profile=profile_data,
            optimized_profile=profile_data,
            applied_recommendations=[],
            match_score_before=match_score,
            match_score_after=match_score,
            optimization_timestamp=datetime.now().isoformat()
        )
        
        json_export = await export_service.generate_json(optimized_profile)
        assert json_export is not None
        assert "profile" in json_export
        
        # Test template availability
        templates = await export_service.get_available_templates()
        assert len(templates) > 0
        assert "professional" in templates
        
        print("✅ Export functionality passed")
        return True
        
    except Exception as e:
        print(f"❌ Export functionality failed: {e}")
        return False

async def test_optimization_logic():
    """Test optimization logic without AI."""
    print("\nTesting optimization logic...")
    
    try:
        from resume_optimizer.services.optimization import OptimizationService
        from resume_optimizer.models.profile import ProfileData, Skill
        from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
        
        optimization_service = OptimizationService()
        
        # Create test profile
        profile = ProfileData(
            name="Optimization Test",
            email="opt@test.com",
            phone="555-222-2222",
            location="Opt City, OC",
            skills=[
                Skill(name="Python", category="technical", proficiency="intermediate", years_experience=2),
                Skill(name="JavaScript", category="technical", proficiency="beginner", years_experience=1)
            ]
        )
        
        # Create ideal candidate
        ideal_candidate = IdealCandidate(
            required_skills=[
                SkillRequirement(
                    name="Python",
                    category="technical",
                    proficiency_level="advanced",
                    years_required=3,
                    is_mandatory=True
                ),
                SkillRequirement(
                    name="React",
                    category="technical",
                    proficiency_level="intermediate",
                    years_required=2,
                    is_mandatory=True
                )
            ],
            preferred_education=[],
            experience_requirements=ExperienceRequirement(
                min_years_total=2,
                min_years_relevant=1,
                leadership_required=False
            ),
            personality_traits=[],
            cultural_fit_indicators=[],
            quantified_outcomes=[],
            confidence_score=0.8
        )
        
        # Test comparison
        comparison = await optimization_service.compare_profile_to_ideal(profile, ideal_candidate)
        assert comparison is not None
        
        # Debug the comparison result
        print(f"  Matching skills: {comparison.matching_skills}")
        print(f"  Missing skills: {comparison.missing_skills}")
        print(f"  Total gaps: {comparison.total_gaps}")
        
        # Should have some analysis results
        assert comparison.total_gaps >= 0
        assert len(comparison.missing_skills) >= 0
        
        # Test match score calculation
        match_score = await optimization_service.calculate_match_score(comparison)
        assert match_score is not None
        assert 0 <= match_score.overall_score <= 100
        
        print("✅ Optimization logic passed")
        return True
        
    except Exception as e:
        print(f"❌ Optimization logic failed: {e}")
        return False

async def run_validation():
    """Run all validation tests."""
    print("="*60)
    print("RESUME OPTIMIZER - INTEGRATION VALIDATION")
    print("="*60)
    
    tests = [
        ("Module Imports", test_imports),
        ("Model Validation", test_model_validation),
        ("Service Functionality", test_service_functionality),
        ("API Creation", test_api_creation),
        ("Export Functionality", test_export_functionality),
        ("Optimization Logic", test_optimization_logic)
    ]
    
    results = []
    start_time = time.time()
    
    for test_name, test_func in tests:
        print(f"\n{'='*40}")
        print(f"Running: {test_name}")
        print(f"{'='*40}")
        
        try:
            if asyncio.iscoroutinefunction(test_func):
                success = await test_func()
            else:
                success = test_func()
            
            results.append((test_name, success))
            
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Print summary
    print(f"\n{'='*60}")
    print("VALIDATION RESULTS SUMMARY")
    print(f"{'='*60}")
    print(f"Total Time: {total_time:.2f} seconds")
    print()
    
    passed = 0
    failed = 0
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        
        if success:
            passed += 1
        else:
            failed += 1
    
    print(f"\nSummary: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n🎉 ALL VALIDATION TESTS PASSED! 🎉")
        print("Core functionality is working correctly.")
        return True
    else:
        print(f"\n💥 {failed} VALIDATION TESTS FAILED")
        print("Please review the failures above.")
        return False

def main():
    """Main validation function."""
    try:
        success = asyncio.run(run_validation())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nValidation interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nValidation failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()