"""Comprehensive tests for error handling and fallback mechanisms."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from resume_optimizer.services.error_handler import (
    ErrorHandlingService, ErrorContext, FallbackStrategy, ErrorSeverity,
    RecoveryAction, with_error_handling
)
from resume_optimizer.services.gemini_client import (
    GeminiAPIError, AuthenticationError, RateLimitError, QuotaExceededError
)
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement


class TestErrorHandlingService:
    """Test suite for the ErrorHandlingService."""
    
    @pytest.fixture
    def error_handler(self):
        """Create a fresh error handler for each test."""
        return ErrorHandlingService()
    
    @pytest.fixture
    def sample_job_description(self):
        """Create a sample job description for testing."""
        return JobDescription(
            title="Software Engineer",
            company="Test Company",
            raw_text="We are looking for a software engineer with Python experience.",
            extracted_text="We are looking for a software engineer with Python experience.",
            source_url=None,
            parsed_sections=ParsedSections(),
            extraction_method="manual",
            extraction_success=True,
            processing_notes=[]
        )
    
    @pytest.fixture
    def error_context(self):
        """Create a sample error context."""
        return ErrorContext(
            operation="test_operation",
            user_session_id="test_session",
            request_id="test_request",
            additional_data={"test": "data"}
        )
    
    def test_error_severity_determination(self, error_handler):
        """Test error severity classification."""
        # Test critical errors
        auth_error = AuthenticationError("Invalid API key")
        assert error_handler._determine_severity(auth_error) == ErrorSeverity.HIGH
        
        quota_error = QuotaExceededError("Quota exceeded")
        assert error_handler._determine_severity(quota_error) == ErrorSeverity.HIGH
        
        # Test medium severity errors
        rate_limit_error = RateLimitError("Rate limit exceeded")
        assert error_handler._determine_severity(rate_limit_error) == ErrorSeverity.MEDIUM
        
        connection_error = ConnectionError("Connection failed")
        assert error_handler._determine_severity(connection_error) == ErrorSeverity.MEDIUM
        
        # Test low severity errors
        timeout_error = TimeoutError("Request timed out")
        assert error_handler._determine_severity(timeout_error) == ErrorSeverity.LOW
        
        value_error = ValueError("Invalid input")
        assert error_handler._determine_severity(value_error) == ErrorSeverity.LOW
    
    def test_recovery_action_selection(self, error_handler):
        """Test recovery action selection for different error types."""
        # Test authentication error
        auth_error = AuthenticationError("Invalid API key")
        recovery = error_handler._get_recovery_action(auth_error)
        assert recovery.action_type == "configuration_error"
        assert not recovery.retry_possible
        assert recovery.fallback_available
        
        # Test rate limit error
        rate_error = RateLimitError("Rate limit exceeded")
        recovery = error_handler._get_recovery_action(rate_error)
        assert recovery.action_type == "rate_limit"
        assert recovery.retry_possible
        assert recovery.fallback_available
        
        # Test unknown error
        unknown_error = RuntimeError("Unknown error")
        recovery = error_handler._get_recovery_action(unknown_error)
        assert recovery.action_type == "unknown_error"
        assert recovery.retry_possible
        assert recovery.fallback_available
    
    @pytest.mark.asyncio
    async def test_error_tracking(self, error_handler, error_context):
        """Test error tracking and statistics."""
        # Generate some errors
        error1 = ValueError("Test error 1")
        error2 = ValueError("Test error 2")
        error3 = ConnectionError("Connection error")
        
        await error_handler.handle_error(error1, error_context)
        await error_handler.handle_error(error2, error_context)
        await error_handler.handle_error(error3, error_context)
        
        # Check error statistics
        stats = error_handler.get_error_statistics()
        assert stats["total_errors"] == 3
        assert "ValueError" in stats["error_types"]
        assert "ConnectionError" in stats["error_types"]
        assert stats["error_types"]["ValueError"]["count"] == 2
        assert stats["error_types"]["ConnectionError"]["count"] == 1
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_logic(self, error_handler, error_context):
        """Test circuit breaker triggering and reset."""
        # Generate multiple errors to trigger circuit breaker
        error = ValueError("Repeated error")
        
        # Generate 6 errors (should trigger circuit breaker)
        for _ in range(6):
            await error_handler.handle_error(error, error_context)
        
        # Check if circuit breaker is triggered
        assert error_handler.is_circuit_breaker_open("test_operation")
        
        # Test circuit breaker reset (would normally take 5 minutes)
        error_handler._circuit_breakers["test_operation"]["reset_at"] = datetime.now() - timedelta(seconds=1)
        assert not error_handler.is_circuit_breaker_open("test_operation")
    
    @pytest.mark.asyncio
    async def test_template_based_job_analysis_fallback(self, error_handler, sample_job_description):
        """Test template-based job analysis fallback."""
        context = ErrorContext(
            operation="job_analysis",
            additional_data={"job_description": sample_job_description}
        )
        
        result = await error_handler._template_based_job_analysis(context)
        
        assert isinstance(result, IdealCandidate)
        assert len(result.required_skills) > 0
        assert result.confidence_score < 0.5  # Lower confidence for fallback
        assert "template-based fallback" in " ".join(result.analysis_notes).lower()
        
        # Check if Python skill was detected
        python_skills = [skill for skill in result.required_skills if "python" in skill.name.lower()]
        assert len(python_skills) > 0
    
    @pytest.mark.asyncio
    async def test_simplified_job_analysis_fallback(self, error_handler):
        """Test simplified job analysis fallback."""
        context = ErrorContext(operation="job_analysis")
        
        result = await error_handler._simplified_job_analysis(context)
        
        assert isinstance(result, IdealCandidate)
        assert len(result.required_skills) >= 2  # At least communication and problem solving
        assert result.confidence_score == 0.2  # Very low confidence
        assert "simplified analysis" in " ".join(result.analysis_notes).lower()
    
    @pytest.mark.asyncio
    async def test_fallback_execution(self, error_handler, sample_job_description):
        """Test fallback strategy execution."""
        context = ErrorContext(
            operation="job_analysis",
            additional_data={"job_description": sample_job_description}
        )
        
        # Test template analysis fallback
        result = await error_handler._execute_fallback(
            "job_analysis",
            FallbackStrategy.TEMPLATE_ANALYSIS,
            context
        )
        
        assert isinstance(result, IdealCandidate)
        assert result.confidence_score < 0.5
        
        # Test simplified processing fallback
        result = await error_handler._execute_fallback(
            "job_analysis",
            FallbackStrategy.SIMPLIFIED_PROCESSING,
            context
        )
        
        assert isinstance(result, IdealCandidate)
        assert result.confidence_score == 0.2
    
    @pytest.mark.asyncio
    async def test_error_response_structure(self, error_handler, error_context):
        """Test the structure of error responses."""
        error = RateLimitError("Rate limit exceeded")
        
        response = await error_handler.handle_error(
            error, 
            error_context, 
            FallbackStrategy.TEMPLATE_ANALYSIS
        )
        
        # Check required fields
        assert "error_type" in response
        assert "error_message" in response
        assert "user_message" in response
        assert "recovery_action" in response
        assert "context" in response
        assert "severity" in response
        
        # Check recovery action structure
        recovery = response["recovery_action"]
        assert "type" in recovery
        assert "description" in recovery
        assert "retry_possible" in recovery
        assert "fallback_available" in recovery
        
        # Check context structure
        context = response["context"]
        assert "operation" in context
        assert "timestamp" in context
        assert "retry_count" in context


class TestErrorHandlingDecorator:
    """Test suite for the error handling decorator."""
    
    @pytest.mark.asyncio
    async def test_successful_operation(self):
        """Test decorator with successful operation."""
        @with_error_handling(
            operation="test_operation",
            max_retries=2
        )
        async def successful_function():
            return "success"
        
        result = await successful_function()
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_retry_logic(self):
        """Test retry logic in decorator."""
        call_count = 0
        
        @with_error_handling(
            operation="test_operation",
            max_retries=2,
            retry_delay=0.01  # Fast retry for testing
        )
        async def failing_then_succeeding_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary failure")
            return "success"
        
        result = await failing_then_succeeding_function()
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_fallback_execution_in_decorator(self):
        """Test fallback execution through decorator."""
        @with_error_handling(
            operation="job_analysis",
            fallback_strategy=FallbackStrategy.SIMPLIFIED_PROCESSING,
            max_retries=1
        )
        async def always_failing_function():
            raise GeminiAPIError("API failure")
        
        # Mock the fallback handler
        with patch('resume_optimizer.services.error_handler.get_error_handler') as mock_handler:
            mock_error_handler = Mock()
            mock_error_handler.is_circuit_breaker_open.return_value = False
            mock_error_handler.handle_error = AsyncMock(return_value={
                "fallback_result": "fallback_success"
            })
            mock_handler.return_value = mock_error_handler
            
            result = await always_failing_function()
            assert result == "fallback_success"
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_in_decorator(self):
        """Test circuit breaker behavior in decorator."""
        @with_error_handling(
            operation="test_operation",
            max_retries=1
        )
        async def function_with_circuit_breaker():
            return "success"
        
        # Mock circuit breaker as open
        with patch('resume_optimizer.services.error_handler.get_error_handler') as mock_handler:
            mock_error_handler = Mock()
            mock_error_handler.is_circuit_breaker_open.return_value = True
            mock_handler.return_value = mock_error_handler
            
            with pytest.raises(Exception, match="Circuit breaker open"):
                await function_with_circuit_breaker()


class TestErrorRecoveryScenarios:
    """Test suite for specific error recovery scenarios."""
    
    @pytest.mark.asyncio
    async def test_gemini_api_quota_exceeded_recovery(self):
        """Test recovery when Gemini API quota is exceeded."""
        from resume_optimizer.services.analysis import AnalysisService
        
        # Mock Gemini client to raise quota exceeded error
        with patch('resume_optimizer.services.analysis.GeminiClient') as mock_client_class:
            mock_client = Mock()
            mock_client.generate_structured_content = AsyncMock(
                side_effect=QuotaExceededError("Quota exceeded")
            )
            mock_client_class.return_value = mock_client
            
            # Mock cache to return None (no cached result)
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
                    
                    job_description = JobDescription(
                        title="Software Engineer",
                        company="Test Company",
                        raw_text="Python developer needed",
                        extracted_text="Python developer needed",
                        source_url=None,
                        parsed_sections=ParsedSections(),
                        extraction_method="manual",
                        extraction_success=True,
                        processing_notes=[]
                    )
                    
                    # Should use fallback analysis instead of raising error
                    result = await analysis_service.analyze_job_description(job_description)
                    
                    assert isinstance(result, IdealCandidate)
                    assert result.confidence_score < 0.5  # Fallback has lower confidence
                    assert any("fallback" in note.lower() for note in result.analysis_notes)
    
    @pytest.mark.asyncio
    async def test_url_extraction_failure_recovery(self):
        """Test recovery when URL extraction fails."""
        from resume_optimizer.services.job_description import JobDescriptionService
        
        # Mock connection pool to raise connection error
        with patch('resume_optimizer.services.job_description.get_connection_pool_manager') as mock_pool:
            mock_pool_instance = Mock()
            mock_pool_instance.request_with_retry = AsyncMock(
                side_effect=ConnectionError("Connection failed")
            )
            mock_pool.return_value = mock_pool_instance
            
            service = JobDescriptionService()
            
            # Should raise error that can be handled by error handler
            with pytest.raises(Exception):
                await service.process_url_input("https://example.com/job")
    
    @pytest.mark.asyncio
    async def test_export_service_failure_recovery(self):
        """Test recovery when export service fails."""
        # This would test export service fallbacks
        # Implementation depends on export service structure
        pass
    
    @pytest.mark.asyncio
    async def test_multiple_service_failures(self):
        """Test behavior when multiple services fail simultaneously."""
        error_handler = ErrorHandlingService()
        
        # Simulate multiple concurrent failures
        errors = [
            (GeminiAPIError("API Error"), ErrorContext("job_analysis")),
            (ConnectionError("Connection Error"), ErrorContext("url_extraction")),
            (TimeoutError("Timeout"), ErrorContext("export_generation"))
        ]
        
        results = []
        for error, context in errors:
            result = await error_handler.handle_error(error, context)
            results.append(result)
        
        # All errors should be handled gracefully
        assert len(results) == 3
        for result in results:
            assert "user_message" in result
            assert "recovery_action" in result
    
    def test_error_statistics_accuracy(self):
        """Test accuracy of error statistics collection."""
        error_handler = ErrorHandlingService()
        
        # Reset tracking
        error_handler.reset_error_tracking()
        
        # Generate known errors
        context1 = ErrorContext("operation1")
        context2 = ErrorContext("operation2")
        
        # Simulate errors without async handling
        error_handler._update_error_tracking(ValueError("Error 1"), context1)
        error_handler._update_error_tracking(ValueError("Error 2"), context1)
        error_handler._update_error_tracking(ConnectionError("Error 3"), context2)
        
        stats = error_handler.get_error_statistics()
        
        assert stats["total_errors"] == 3
        assert stats["error_types"]["ValueError"]["count"] == 2
        assert stats["error_types"]["ConnectionError"]["count"] == 1
        assert "operation1" in stats["error_types"]["ValueError"]["operations"]
        assert "operation2" in stats["error_types"]["ConnectionError"]["operations"]


if __name__ == "__main__":
    pytest.main([__file__])