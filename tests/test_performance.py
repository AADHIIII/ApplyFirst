"""Performance tests to ensure 5-minute completion target."""

import asyncio
import time
import pytest
from datetime import datetime, timedelta
from typing import Dict, Any

from resume_optimizer.services.analysis import AnalysisService
from resume_optimizer.services.optimization import OptimizationService
from resume_optimizer.services.job_description import JobDescriptionService
from resume_optimizer.services.profile import ProfileService
from resume_optimizer.services.export import ExportService
from resume_optimizer.services.cache import get_memory_cache, get_gemini_cache
from resume_optimizer.services.connection_pool import get_connection_pool_manager
from resume_optimizer.services.progress_tracker import get_progress_manager, ProgressContext
from resume_optimizer.models.profile import ProfileData, Skill, WorkExperience, Education, Project
from resume_optimizer.models.job_description import JobDescription


class TestPerformanceOptimization:
    """Test suite for performance optimization features."""
    
    @pytest.fixture
    def sample_profile_data(self):
        """Create sample profile data for testing."""
        return ProfileData(
            name="John Doe",
            email="john.doe@example.com",
            phone="555-012-3456",
            location="San Francisco, CA",
            summary="Experienced software engineer with 5 years in web development",
            skills=[
                Skill(name="Python", category="technical", proficiency="advanced"),
                Skill(name="JavaScript", category="technical", proficiency="intermediate"),
                Skill(name="React", category="technical", proficiency="intermediate"),
                Skill(name="SQL", category="technical", proficiency="advanced"),
            ],
            experience=[
                WorkExperience(
                    title="Senior Software Engineer",
                    company="Tech Corp",
                    start_date=datetime(2020, 1, 1).date(),
                    end_date=None,
                    description="Lead development of web applications",
                    achievements=["Improved performance by 40%", "Led team of 3 developers"],
                    technologies=["Python", "React", "PostgreSQL"]
                )
            ],
            education=[
                Education(
                    degree="Bachelor of Science in Computer Science",
                    institution="University of California",
                    graduation_year=2019,
                    gpa=3.7
                )
            ],
            projects=[
                Project(
                    name="E-commerce Platform",
                    description="Built scalable e-commerce platform",
                    technologies=["Python", "Django", "React"],
                    achievements=["Handled 10k+ concurrent users"]
                )
            ]
        )
    
    @pytest.fixture
    def sample_job_description(self):
        """Create sample job description for testing."""
        from resume_optimizer.models.job_description import ParsedSections
        
        raw_text = "We are looking for a Senior Python Developer with 5+ years of experience in Python, Django, React, and SQL. Must have experience with web applications and team leadership. Requirements: Python, Django, React, SQL, 5+ years experience."
        
        return JobDescription(
            title="Senior Python Developer",
            company="Example Corp",
            raw_text=raw_text,
            extracted_text=raw_text,
            source_url=None,
            parsed_sections=ParsedSections(),
            extraction_method="manual",
            extraction_success=True
        )
    
    @pytest.mark.asyncio
    async def test_cache_performance(self):
        """Test that caching improves performance significantly."""
        cache = get_memory_cache()
        
        # Clear cache first
        await cache.clear()
        
        # Test cache miss (first call)
        start_time = time.time()
        await cache.set("test_key", {"large_data": "x" * 10000}, ttl_minutes=5)
        cache_set_time = time.time() - start_time
        
        # Test cache hit (second call)
        start_time = time.time()
        result = await cache.get("test_key")
        cache_get_time = time.time() - start_time
        
        assert result is not None
        assert cache_get_time < cache_set_time  # Cache retrieval should be faster
        assert cache_get_time < 0.01  # Should be very fast (< 10ms)
    
    @pytest.mark.asyncio
    async def test_gemini_cache_effectiveness(self):
        """Test that Gemini API responses are cached effectively."""
        gemini_cache = get_gemini_cache()
        
        # Test prompt caching
        prompt = "Analyze this job description for key requirements"
        mock_response = {
            "text": "Analysis result",
            "usage": {"tokens": 100},
            "finish_reason": "STOP"
        }
        
        # Cache the response
        start_time = time.time()
        await gemini_cache.cache_response(prompt, mock_response, ttl_minutes=60)
        cache_time = time.time() - start_time
        
        # Retrieve from cache
        start_time = time.time()
        cached_result = await gemini_cache.get_response(prompt)
        retrieval_time = time.time() - start_time
        
        assert cached_result == mock_response
        assert retrieval_time < cache_time
        assert retrieval_time < 0.005  # Very fast retrieval
    
    @pytest.mark.asyncio
    async def test_connection_pool_performance(self):
        """Test that connection pooling improves HTTP request performance."""
        pool_manager = get_connection_pool_manager()
        
        # Test multiple requests using connection pool
        urls = [
            "https://httpbin.org/delay/0.1",
            "https://httpbin.org/delay/0.1",
            "https://httpbin.org/delay/0.1"
        ]
        
        # Sequential requests without pool optimization
        start_time = time.time()
        for url in urls:
            try:
                response = await pool_manager.request_with_retry("GET", url, max_retries=1)
                assert response.status_code == 200
            except Exception:
                pass  # Skip if external service unavailable
        sequential_time = time.time() - start_time
        
        # Parallel requests with connection pool
        start_time = time.time()
        tasks = []
        for url in urls:
            task = asyncio.create_task(
                pool_manager.request_with_retry("GET", url, max_retries=1)
            )
            tasks.append(task)
        
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        except Exception:
            pass  # Skip if external service unavailable
        
        parallel_time = time.time() - start_time
        
        # Parallel should be faster (or at least not significantly slower)
        assert parallel_time <= sequential_time * 1.2  # Allow 20% margin
    
    @pytest.mark.asyncio
    async def test_progress_tracking_overhead(self):
        """Test that progress tracking doesn't add significant overhead."""
        progress_manager = get_progress_manager()
        
        # Test without progress tracking
        start_time = time.time()
        for i in range(100):
            await asyncio.sleep(0.001)  # Simulate work
        no_tracking_time = time.time() - start_time
        
        # Test with progress tracking
        tracker_id = await progress_manager.create_tracker("test", ["step1", "step2"])
        await progress_manager.start_tracker(tracker_id)
        
        start_time = time.time()
        await progress_manager.start_step(tracker_id, 0)
        for i in range(100):
            await asyncio.sleep(0.001)  # Simulate work
            await progress_manager.update_step_progress(tracker_id, 0, i / 100.0)
        await progress_manager.complete_step(tracker_id, 0)
        tracking_time = time.time() - start_time
        
        # Progress tracking overhead should be minimal (< 50% increase)
        overhead_ratio = tracking_time / no_tracking_time
        assert overhead_ratio < 1.5, f"Progress tracking overhead too high: {overhead_ratio:.2f}x"
    
    @pytest.mark.asyncio
    async def test_end_to_end_performance_target(self, sample_profile_data, sample_job_description):
        """Test that complete workflow meets 5-minute target."""
        
        # Initialize services (mock external dependencies)
        profile_service = ProfileService()
        optimization_service = OptimizationService()
        
        # Mock export service to avoid PDF generation dependencies
        class MockExportService:
            async def generate_pdf(self, profile):
                await asyncio.sleep(0.1)  # Simulate processing
                return b"mock_pdf_data"
        
        export_service = MockExportService()
        
        # Start timing
        workflow_start = time.time()
        
        async with ProgressContext("End-to-End Performance Test", [
            "Profile Processing",
            "Job Description Analysis", 
            "Profile Optimization",
            "Resume Generation",
            "Export Creation"
        ]) as progress:
            
            # Step 1: Process profile
            await progress.start_step("Profile Processing")
            profile = await profile_service.create_profile(sample_profile_data)
            await progress.update_progress(1.0)
            
            # Step 2: Analyze job description (mock to avoid API calls)
            await progress.start_step("Job Description Analysis")
            from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
            ideal_candidate = IdealCandidate(
                required_skills=[
                    SkillRequirement(name="Python", category="technical", proficiency_level="advanced", is_mandatory=True),
                    SkillRequirement(name="Django", category="technical", proficiency_level="intermediate", is_mandatory=True),
                ],
                experience_requirements=ExperienceRequirement(min_years_total=5, min_years_relevant=3),
                confidence_score=0.9
            )
            await progress.update_progress(1.0)
            
            # Step 3: Optimize profile
            await progress.start_step("Profile Optimization")
            comparison = await optimization_service.compare_profile_to_ideal(
                sample_profile_data, ideal_candidate, progress.id
            )
            match_score = await optimization_service.calculate_match_score(comparison)
            recommendations = await optimization_service.generate_recommendations(
                comparison, sample_profile_data, ideal_candidate
            )
            optimized_profile = await optimization_service.apply_optimizations(
                sample_profile_data, recommendations
            )
            await progress.update_progress(1.0)
            
            # Step 4: Generate resume
            await progress.start_step("Resume Generation")
            # Mock resume generation
            await asyncio.sleep(0.1)  # Simulate processing time
            await progress.update_progress(1.0)
            
            # Step 5: Export
            await progress.start_step("Export Creation")
            pdf_data = await export_service.generate_pdf(optimized_profile)
            await progress.update_progress(1.0)
        
        # Calculate total time
        total_time = time.time() - workflow_start
        
        # Assert performance target (5 minutes = 300 seconds)
        assert total_time < 300, f"Workflow took {total_time:.2f}s, exceeding 5-minute target"
        
        # For CI/CD, use a more reasonable target (30 seconds)
        assert total_time < 30, f"Workflow took {total_time:.2f}s, exceeding 30-second CI target"
        
        # Verify all components worked
        assert profile is not None
        assert ideal_candidate is not None
        assert comparison is not None
        assert match_score is not None
        assert len(recommendations) > 0
        assert optimized_profile is not None
        assert len(pdf_data) > 0
    
    @pytest.mark.asyncio
    async def test_parallel_processing_optimization(self, sample_profile_data):
        """Test that parallel processing improves performance."""
        optimization_service = OptimizationService()
        
        # Create mock ideal candidate
        from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
        ideal_candidate = IdealCandidate(
            required_skills=[
                SkillRequirement(name="Python", category="technical", proficiency_level="advanced", is_mandatory=True),
                SkillRequirement(name="JavaScript", category="technical", proficiency_level="intermediate", is_mandatory=True),
                SkillRequirement(name="React", category="technical", proficiency_level="intermediate", is_mandatory=False),
            ],
            experience_requirements=ExperienceRequirement(min_years_total=5, min_years_relevant=3),
            confidence_score=0.9
        )
        
        # Test parallel optimization
        start_time = time.time()
        comparison = await optimization_service.compare_profile_to_ideal(
            sample_profile_data, ideal_candidate
        )
        parallel_time = time.time() - start_time
        
        # Verify results
        assert comparison is not None
        assert len(comparison.matching_skills) > 0
        
        # Performance should be reasonable (< 1 second for this test)
        assert parallel_time < 1.0, f"Parallel processing took {parallel_time:.2f}s"
    
    @pytest.mark.asyncio
    async def test_cache_hit_ratio_optimization(self):
        """Test that cache hit ratios are optimized for common operations."""
        cache = get_memory_cache()
        await cache.clear()
        
        # Simulate repeated operations with same data
        test_data = {"analysis": "result", "score": 85.5}
        cache_key = "test_analysis_123"
        
        # First access (cache miss)
        result1 = await cache.get(cache_key)
        assert result1 is None
        
        await cache.set(cache_key, test_data, ttl_minutes=30)
        
        # Subsequent accesses (cache hits)
        for i in range(10):
            result = await cache.get(cache_key)
            assert result == test_data
        
        # Check cache statistics
        stats = await cache.get_stats()
        assert stats['total_entries'] >= 1
        assert stats['utilization'] > 0
    
    @pytest.mark.asyncio
    async def test_memory_usage_optimization(self):
        """Test that memory usage remains reasonable during operations."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform memory-intensive operations
        cache = get_memory_cache()
        
        # Add many cache entries
        for i in range(1000):
            await cache.set(f"key_{i}", {"data": "x" * 1000}, ttl_minutes=1)
        
        current_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = current_memory - initial_memory
        
        # Memory increase should be reasonable (< 100MB for this test)
        assert memory_increase < 100, f"Memory usage increased by {memory_increase:.1f}MB"
        
        # Clean up
        await cache.clear()
    
    @pytest.mark.asyncio
    async def test_concurrent_operations_performance(self, sample_profile_data):
        """Test performance under concurrent operations."""
        optimization_service = OptimizationService()
        
        # Create mock ideal candidate
        from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
        ideal_candidate = IdealCandidate(
            required_skills=[
                SkillRequirement(name="Python", category="technical", proficiency_level="advanced", is_mandatory=True),
            ],
            experience_requirements=ExperienceRequirement(min_years_total=3, min_years_relevant=2),
            confidence_score=0.8
        )
        
        # Run multiple concurrent optimizations
        start_time = time.time()
        
        tasks = []
        for i in range(5):  # 5 concurrent operations
            task = asyncio.create_task(
                optimization_service.compare_profile_to_ideal(sample_profile_data, ideal_candidate)
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        concurrent_time = time.time() - start_time
        
        # Verify all operations completed successfully
        assert len(results) == 5
        for result in results:
            assert result is not None
        
        # Concurrent operations should complete reasonably quickly
        assert concurrent_time < 5.0, f"Concurrent operations took {concurrent_time:.2f}s"


if __name__ == "__main__":
    # Run performance tests
    pytest.main([__file__, "-v", "--tb=short"])