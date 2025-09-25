"""Integration tests for comprehensive error handling and recovery validation."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
import httpx

from resume_optimizer.services.analysis import AnalysisService
from resume_optimizer.services.job_description import JobDescriptionService
from resume_optimizer.services.optimization import OptimizationService
from resume_optimizer.services.export import ExportService
from resume_optimizer.services.gemini_client import (
    GeminiClient, AuthenticationError, RateLimitError, QuotaExceededError
)
from resume_optimizer.services.error_handler import get_error_handler, ErrorContext, FallbackStrategy
from resume_optimizer.services.logging_service import get_logging_service
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.models.profile import Profile, PersonalInfo, Education, WorkExperience
from resume_optimizer.models.analysis import IdealCandidate


class TestEndToEndErrorRecovery:
    """Test end-to-end error recovery scenarios."""
    
    @pytest.fixture
    def sample_profile(self):
        """Create a sample profile for testing."""
        return Profile(
            personal_info=PersonalInfo(
                name="John Doe",
                email="john@example.com",
                phone="123-456-7890",
                location="San Francisco, CA"
            ),
            education=[
                Education(
                    degree="Bachelor of Science",
                    institution="University of California",
                    graduation_year=2020,
                    field_of_study="Computer Science"
                )
            ],
            experience=[
                WorkExperience(
                    title="Software Engineer",
                    company="Tech Corp",
                    start_date="2020-01-01",
                    end_date="2023-01-01",
                    description="Developed web applications using Python and React",
                    achievements=["Improved performance by 30%", "Led team of 3 developers"]
                )
            ],
            skills=["Python", "JavaScript", "React", "SQL"],
            projects=[],
            hobbies=["Reading", "Hiking"],
            awards=[]
        )
    
    @pytest.fixture
    def sample_job_description(self):
        """Create a sample job description for testing."""
        return JobDescription(
            title="Senior Software Engineer",
            company="Tech Company",
            raw_text="We are looking for a senior software engineer with 5+ years of experience in Python, JavaScript, and React. Must have experience with databases and API development.",
            extracted_text="We are looking for a senior software engineer with 5+ years of experience in Python, JavaScript, and React. Must have experience with databases and API development.",
            source_url=None,
            parsed_sections=ParsedSections(),
            extraction_method="manual",
            extraction_success=True,
            processing_notes=[]
        )
    
    @pytest.mark.asyncio
    async def test_complete_workflow_with_gemini_failure(self, sample_profile, sample_job_description):
        """Test complete workflow when Gemini API fails and fallbacks are used."""
        # Mock Gemini client to fail
        with patch('resume_optimizer.services.gemini_client.GeminiClient') as mock_client_class:
            mock_client = Mock()
            mock_client.generate_structured_content = AsyncMock(
                side_effect=QuotaExceededError("API quota exceeded")
            )
            mock_client.health_check = AsyncMock(return_value=False)
            mock_client_class.return_value = mock_client
            
            # Mock caches to return None
            with patch('resume_optimizer.services.analysis.get_memory_cache') as mock_cache:
                mock_cache_instance = Mock()
                mock_cache_instance.get = AsyncMock(return_value=None)
                mock_cache_instance.set = AsyncMock()
                mock_cache.return_value = mock_cache_instance
                
                # Mock progress manager
                with patch('resume_optimizer.services.analysis.get_progress_manager') as mock_progress:
                    mock_progress_instance = Mock()
                    mock_progress_instance.update_step_progress = AsyncMock()
                    mock_progress_instance.fail_step = AsyncMock()
                    mock_progress.return_value = mock_progress_instance
                    
                    # Test analysis service with fallback
                    analysis_service = AnalysisService()
                    
                    # Should use fallback analysis instead of failing
                    ideal_candidate = await analysis_service.analyze_job_description(
                        sample_job_description,
                        session_id="test_session"
                    )
                    
                    # Verify fallback was used
                    assert isinstance(ideal_candidate, IdealCandidate)
                    assert ideal_candidate.confidence_score < 0.5  # Fallback has lower confidence
                    assert any("fallback" in note.lower() for note in ideal_candidate.analysis_notes)
                    
                    # Test optimization service with fallback
                    with patch('resume_optimizer.services.optimization.OptimizationService') as mock_opt_service:
                        mock_opt_instance = Mock()
                        mock_opt_service.return_value = mock_opt_instance
                        
                        # Mock optimization to use fallback
                        mock_opt_instance.optimize_profile = AsyncMock(
                            return_value=Mock(
                                optimized_sections={"summary": "Fallback summary"},
                                applied_recommendations=[],
                                optimization_notes=["Fallback optimization used"]
                            )
                        )
                        
                        optimization_service = OptimizationService()
                        result = await optimization_service.optimize_profile(
                            sample_profile,
                            ideal_candidate,
                            session_id="test_session"
                        )
                        
                        # Verify optimization completed with fallback
                        assert "Fallback" in result.optimization_notes[0]
    
    @pytest.mark.asyncio
    async def test_url_extraction_with_network_failures(self):
        """Test URL extraction with various network failure scenarios."""
        # Mock connection pool to simulate different network failures
        with patch('resume_optimizer.services.job_description.get_connection_pool_manager') as mock_pool:
            mock_pool_instance = Mock()
            
            # Test connection timeout
            mock_pool_instance.request_with_retry = AsyncMock(
                side_effect=httpx.TimeoutException("Request timed out")
            )
            mock_pool.return_value = mock_pool_instance
            
            service = JobDescriptionService()
            
            with pytest.raises(Exception):
                await service.process_url_input(
                    "https://example.com/job",
                    session_id="test_session"
                )
            
            # Test connection error
            mock_pool_instance.request_with_retry = AsyncMock(
                side_effect=httpx.ConnectError("Connection failed")
            )
            
            with pytest.raises(Exception):
                await service.process_url_input(
                    "https://example.com/job",
                    session_id="test_session"
                )
            
            # Test HTTP error
            mock_pool_instance.request_with_retry = AsyncMock(
                side_effect=httpx.HTTPStatusError(
                    "404 Not Found",
                    request=Mock(),
                    response=Mock(status_code=404)
                )
            )
            
            with pytest.raises(Exception):
                await service.process_url_input(
                    "https://example.com/job",
                    session_id="test_session"
                )
    
    @pytest.mark.asyncio
    async def test_multiple_concurrent_failures(self, sample_job_description):
        """Test system behavior under multiple concurrent failures."""
        error_handler = get_error_handler()
        
        # Simulate multiple concurrent operations failing
        async def failing_operation(operation_name, error_type):
            context = ErrorContext(
                operation=operation_name,
                user_session_id="test_session",
                additional_data={"job_description": sample_job_description}
            )
            
            if error_type == "auth":
                error = AuthenticationError("Invalid API key")
            elif error_type == "rate_limit":
                error = RateLimitError("Rate limit exceeded")
            elif error_type == "quota":
                error = QuotaExceededError("Quota exceeded")
            else:
                error = ConnectionError("Connection failed")
            
            return await error_handler.handle_error(
                error, 
                context, 
                FallbackStrategy.TEMPLATE_ANALYSIS
            )
        
        # Run multiple failing operations concurrently
        tasks = [
            failing_operation("job_analysis_1", "auth"),
            failing_operation("job_analysis_2", "rate_limit"),
            failing_operation("job_analysis_3", "quota"),
            failing_operation("url_extraction_1", "connection"),
            failing_operation("url_extraction_2", "connection"),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All operations should complete (either with fallback or error handling)
        assert len(results) == 5
        
        # Check that error statistics are properly tracked
        stats = error_handler.get_error_statistics()
        assert stats["total_errors"] >= 5
        assert "AuthenticationError" in stats["error_types"]
        assert "RateLimitError" in stats["error_types"]
        assert "QuotaExceededError" in stats["error_types"]
        assert "ConnectionError" in stats["error_types"]
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_behavior(self, sample_job_description):
        """Test circuit breaker behavior under repeated failures."""
        error_handler = get_error_handler()
        
        # Reset error tracking
        error_handler.reset_error_tracking()
        
        context = ErrorContext(
            operation="test_circuit_breaker",
            user_session_id="test_session",
            additional_data={"job_description": sample_job_description}
        )
        
        # Generate multiple failures to trigger circuit breaker
        error = ConnectionError("Repeated connection failure")
        
        for i in range(7):  # More than the threshold (5)
            await error_handler.handle_error(error, context)
        
        # Circuit breaker should now be open
        assert error_handler.is_circuit_breaker_open("test_circuit_breaker")
        
        # Verify that subsequent operations are blocked
        with pytest.raises(Exception, match="Circuit breaker open"):
            @error_handler.with_error_handling(
                operation="test_circuit_breaker",
                max_retries=1
            )
            async def test_function():
                return "success"
            
            await test_function()
    
    @pytest.mark.asyncio
    async def test_logging_during_error_scenarios(self, sample_job_description):
        """Test that comprehensive logging occurs during error scenarios."""
        logging_service = get_logging_service()
        
        # Clear existing metrics
        logging_service.clear_metrics()
        
        # Mock Gemini client to fail
        with patch('resume_optimizer.services.gemini_client.GeminiClient') as mock_client_class:
            mock_client = Mock()
            mock_client.generate_structured_content = AsyncMock(
                side_effect=RateLimitError("Rate limit exceeded")
            )
            mock_client_class.return_value = mock_client
            
            # Mock cache
            with patch('resume_optimizer.services.analysis.get_memory_cache') as mock_cache:
                mock_cache_instance = Mock()
                mock_cache_instance.get = AsyncMock(return_value=None)
                mock_cache_instance.set = AsyncMock()
                mock_cache.return_value = mock_cache_instance
                
                # Mock progress manager
                with patch('resume_optimizer.services.analysis.get_progress_manager') as mock_progress:
                    mock_progress_instance = Mock()
                    mock_progress_instance.update_step_progress = AsyncMock()
                    mock_progress_instance.fail_step = AsyncMock()
                    mock_progress.return_value = mock_progress_instance
                    
                    analysis_service = AnalysisService()
                    
                    # This should trigger error logging and fallback
                    result = await analysis_service.analyze_job_description(
                        sample_job_description,
                        session_id="test_session",
                        request_id="test_request"
                    )
                    
                    # Verify logging occurred
                    stats = logging_service.get_log_statistics()
                    
                    # Should have logged the error and service operations
                    assert stats["total_logs"] > 0
                    
                    # Should have error entries
                    error_logs = [log for log in logging_service._recent_logs 
                                if log.get("level") in ["ERROR", "WARNING"]]
                    assert len(error_logs) > 0
    
    @pytest.mark.asyncio
    async def test_user_friendly_error_messages(self):
        """Test that user-friendly error messages are generated."""
        error_handler = get_error_handler()
        
        test_cases = [
            (AuthenticationError("Invalid API key"), "AI service configuration"),
            (RateLimitError("Rate limit exceeded"), "AI service is currently busy"),
            (QuotaExceededError("Quota exceeded"), "daily AI processing limit"),
            (ConnectionError("Network error"), "trouble connecting to our services"),
            (TimeoutError("Request timeout"), "taking longer than expected"),
        ]
        
        for error, expected_message_part in test_cases:
            context = ErrorContext(
                operation="test_operation",
                user_session_id="test_session"
            )
            
            response = await error_handler.handle_error(error, context)
            
            # Check that user message is friendly and contains expected content
            user_message = response["user_message"].lower()
            assert expected_message_part.lower() in user_message
            
            # Check that technical details are separate from user message
            assert "technical_details" in response or "error_type" in response
            
            # Verify recovery action is provided
            assert "recovery_action" in response
            recovery = response["recovery_action"]
            assert "retry_possible" in recovery
            assert "fallback_available" in recovery
    
    @pytest.mark.asyncio
    async def test_fallback_quality_validation(self, sample_job_description):
        """Test that fallback results meet minimum quality standards."""
        error_handler = get_error_handler()
        
        context = ErrorContext(
            operation="job_analysis",
            additional_data={"job_description": sample_job_description}
        )
        
        # Test template-based fallback
        result = await error_handler._template_based_job_analysis(context)
        
        # Validate fallback quality
        assert isinstance(result, IdealCandidate)
        assert len(result.required_skills) > 0  # Should extract some skills
        assert result.experience_requirements is not None
        assert len(result.preferred_education) > 0
        assert result.confidence_score < 0.5  # Should indicate lower confidence
        assert len(result.analysis_notes) > 0  # Should explain it's a fallback
        
        # Check that Python skill was detected from job description
        skill_names = [skill.name.lower() for skill in result.required_skills]
        assert any("python" in name for name in skill_names)
        
        # Test simplified fallback
        simplified_result = await error_handler._simplified_job_analysis(context)
        
        assert isinstance(simplified_result, IdealCandidate)
        assert len(simplified_result.required_skills) >= 2  # At least basic skills
        assert simplified_result.confidence_score == 0.2  # Very low confidence
        assert "simplified" in " ".join(simplified_result.analysis_notes).lower()
    
    def test_error_statistics_accuracy_under_load(self):
        """Test error statistics accuracy under high load."""
        error_handler = get_error_handler()
        error_handler.reset_error_tracking()
        
        # Simulate high error load
        operations = ["op1", "op2", "op3"]
        error_types = [ValueError, ConnectionError, TimeoutError]
        
        expected_counts = {}
        
        for i in range(100):  # Generate 100 errors
            operation = operations[i % len(operations)]
            error_type = error_types[i % len(error_types)]
            
            context = ErrorContext(operation=operation)
            error = error_type(f"Error {i}")
            
            key = f"{operation}:{error_type.__name__}"
            expected_counts[key] = expected_counts.get(key, 0) + 1
            
            error_handler._update_error_tracking(error, context)
        
        # Verify statistics accuracy
        stats = error_handler.get_error_statistics()
        
        assert stats["total_errors"] == 100
        
        # Check individual error type counts
        for error_type in error_types:
            type_name = error_type.__name__
            assert type_name in stats["error_types"]
            # Each error type should appear ~33 times (100/3)
            assert 30 <= stats["error_types"][type_name]["count"] <= 40
    
    @pytest.mark.asyncio
    async def test_recovery_after_service_restoration(self, sample_job_description):
        """Test system recovery after services are restored."""
        # Mock Gemini client to initially fail, then succeed
        call_count = 0
        
        async def mock_generate_content(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:  # First two calls fail
                raise RateLimitError("Rate limit exceeded")
            else:  # Subsequent calls succeed
                return {
                    "text": '{"required_skills": [{"name": "Python", "category": "technical", "proficiency_level": "intermediate", "is_mandatory": true}], "preferred_education": [{"degree_level": "bachelor", "field_of_study": ["Computer Science"], "is_mandatory": false}], "experience_requirements": {"min_years_total": 3, "min_years_relevant": 2, "leadership_required": false}, "personality_traits": ["problem-solving"], "cultural_fit_indicators": ["team player"], "quantified_outcomes": ["deliver on time"], "confidence_score": 0.8, "analysis_notes": ["AI analysis"]}',
                    "parsed_data": {
                        "required_skills": [{"name": "Python", "category": "technical", "proficiency_level": "intermediate", "is_mandatory": True}],
                        "preferred_education": [{"degree_level": "bachelor", "field_of_study": ["Computer Science"], "is_mandatory": False}],
                        "experience_requirements": {"min_years_total": 3, "min_years_relevant": 2, "leadership_required": False},
                        "personality_traits": ["problem-solving"],
                        "cultural_fit_indicators": ["team player"],
                        "quantified_outcomes": ["deliver on time"],
                        "confidence_score": 0.8,
                        "analysis_notes": ["AI analysis"]
                    }
                }
        
        with patch('resume_optimizer.services.gemini_client.GeminiClient') as mock_client_class:
            mock_client = Mock()
            mock_client.generate_structured_content = mock_generate_content
            mock_client_class.return_value = mock_client
            
            # Mock cache
            with patch('resume_optimizer.services.analysis.get_memory_cache') as mock_cache:
                mock_cache_instance = Mock()
                mock_cache_instance.get = AsyncMock(return_value=None)
                mock_cache_instance.set = AsyncMock()
                mock_cache.return_value = mock_cache_instance
                
                # Mock progress manager
                with patch('resume_optimizer.services.analysis.get_progress_manager') as mock_progress:
                    mock_progress_instance = Mock()
                    mock_progress_instance.update_step_progress = AsyncMock()
                    mock_progress_instance.fail_step = AsyncMock()
                    mock_progress.return_value = mock_progress_instance
                    
                    analysis_service = AnalysisService()
                    
                    # First call should use fallback due to rate limit
                    result1 = await analysis_service.analyze_job_description(
                        sample_job_description,
                        session_id="test_session"
                    )
                    
                    # Should be fallback result (low confidence)
                    assert result1.confidence_score < 0.5
                    
                    # Third call should succeed with AI analysis
                    result2 = await analysis_service.analyze_job_description(
                        sample_job_description,
                        session_id="test_session"
                    )
                    
                    # Should be AI result (high confidence)
                    assert result2.confidence_score >= 0.8


if __name__ == "__main__":
    pytest.main([__file__])