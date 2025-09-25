"""Tests for the comprehensive logging service."""

import pytest
import json
import logging
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import tempfile
import os

from resume_optimizer.services.logging_service import (
    LoggingService, StructuredLogFormatter, LogLevel, LogCategory,
    get_logging_service, setup_logging
)


class TestStructuredLogFormatter:
    """Test suite for the StructuredLogFormatter."""
    
    def test_basic_log_formatting(self):
        """Test basic log record formatting."""
        formatter = StructuredLogFormatter()
        
        # Create a log record
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        # Check required fields
        assert "timestamp" in log_data
        assert log_data["level"] == "INFO"
        assert log_data["logger"] == "test_logger"
        assert log_data["message"] == "Test message"
        assert log_data["module"] == "test_module"
        assert log_data["function"] == "test_function"
        assert log_data["line"] == 42
    
    def test_log_formatting_with_exception(self):
        """Test log formatting with exception information."""
        formatter = StructuredLogFormatter()
        
        try:
            raise ValueError("Test exception")
        except ValueError:
            import sys
            exc_info = sys.exc_info()
        
        record = logging.LogRecord(
            name="test_logger",
            level=logging.ERROR,
            pathname="/test/path.py",
            lineno=42,
            msg="Error occurred",
            args=(),
            exc_info=exc_info
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        # Check exception information
        assert "exception" in log_data
        assert log_data["exception"]["type"] == "ValueError"
        assert log_data["exception"]["message"] == "Test exception"
        assert "traceback" in log_data["exception"]
    
    def test_log_formatting_with_extra_fields(self):
        """Test log formatting with extra fields."""
        formatter = StructuredLogFormatter()
        
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="/test/path.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        # Add extra fields
        record.user_session = "session123"
        record.request_id = "request456"
        record.category = "api"
        
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        # Check extra fields
        assert "extra" in log_data
        assert log_data["extra"]["user_session"] == "session123"
        assert log_data["extra"]["request_id"] == "request456"
        assert log_data["extra"]["category"] == "api"


class TestLoggingService:
    """Test suite for the LoggingService."""
    
    @pytest.fixture
    def temp_log_dir(self):
        """Create a temporary directory for log files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Change to temp directory for testing
            original_cwd = os.getcwd()
            os.chdir(temp_dir)
            yield temp_dir
            os.chdir(original_cwd)
    
    @pytest.fixture
    def logging_service(self, temp_log_dir):
        """Create a logging service instance for testing."""
        with patch('resume_optimizer.services.logging_service.get_settings') as mock_settings:
            mock_settings.return_value = Mock(debug=True)
            service = LoggingService()
            return service
    
    def test_logger_creation(self, logging_service):
        """Test logger creation and retrieval."""
        logger1 = logging_service.get_logger("test_logger")
        logger2 = logging_service.get_logger("test_logger")
        logger3 = logging_service.get_logger("another_logger")
        
        # Same name should return same logger
        assert logger1 is logger2
        
        # Different name should return different logger
        assert logger1 is not logger3
        
        # Check logger names
        assert logger1.name == "test_logger"
        assert logger3.name == "another_logger"
    
    def test_api_request_logging(self, logging_service):
        """Test API request logging."""
        # Mock the logger to capture log calls
        with patch.object(logging_service, 'get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Log successful API request
            logging_service.log_api_request(
                method="GET",
                endpoint="/api/test",
                status_code=200,
                response_time=0.123,
                user_session="session123",
                request_id="request456"
            )
            
            # Check that info was called for successful request
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            
            # Check log message
            assert "GET /api/test" in call_args[0][0]
            
            # Check extra data
            extra_data = call_args[1]["extra"]
            assert extra_data["method"] == "GET"
            assert extra_data["endpoint"] == "/api/test"
            assert extra_data["status_code"] == 200
            assert extra_data["response_time_ms"] == 123.0
            assert extra_data["user_session"] == "session123"
            assert extra_data["request_id"] == "request456"
    
    def test_api_request_logging_with_error(self, logging_service):
        """Test API request logging with error."""
        with patch.object(logging_service, 'get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Log failed API request
            logging_service.log_api_request(
                method="POST",
                endpoint="/api/test",
                status_code=500,
                response_time=0.456,
                error="Internal server error"
            )
            
            # Check that error was called for failed request
            mock_logger.error.assert_called_once()
            call_args = mock_logger.error.call_args
            
            # Check log message
            assert "POST /api/test" in call_args[0][0]
            
            # Check extra data includes error
            extra_data = call_args[1]["extra"]
            assert extra_data["error"] == "Internal server error"
    
    def test_service_operation_logging(self, logging_service):
        """Test service operation logging."""
        with patch.object(logging_service, 'get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Log successful service operation
            logging_service.log_service_operation(
                service="analysis",
                operation="job_description_analysis",
                duration=1.234,
                success=True,
                details={"job_title": "Software Engineer"},
                user_session="session123"
            )
            
            # Check that info was called for successful operation
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            
            # Check log message
            assert "analysis.job_description_analysis" in call_args[0][0]
            
            # Check extra data
            extra_data = call_args[1]["extra"]
            assert extra_data["service"] == "analysis"
            assert extra_data["operation"] == "job_description_analysis"
            assert extra_data["duration_ms"] == 1234.0
            assert extra_data["success"] is True
            assert extra_data["job_title"] == "Software Engineer"
    
    def test_error_logging(self, logging_service):
        """Test error logging."""
        with patch.object(logging_service, 'get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Create test error
            error = ValueError("Test error message")
            context = {
                "operation": "test_operation",
                "user_input": "test_input"
            }
            
            # Log error
            logging_service.log_error(
                error=error,
                context=context,
                severity="ERROR",
                user_session="session123",
                request_id="request456"
            )
            
            # Check that error was called
            mock_logger.error.assert_called_once()
            call_args = mock_logger.error.call_args
            
            # Check log message
            assert "Test error message" in call_args[0][0]
            
            # Check extra data
            extra_data = call_args[1]["extra"]
            assert extra_data["error_type"] == "ValueError"
            assert extra_data["error_message"] == "Test error message"
            assert extra_data["severity"] == "ERROR"
            assert extra_data["context"] == context
            assert extra_data["user_session"] == "session123"
            assert extra_data["request_id"] == "request456"
    
    def test_user_action_logging(self, logging_service):
        """Test user action logging."""
        with patch.object(logging_service, 'get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Log user action
            logging_service.log_user_action(
                action="profile_created",
                user_session="session123",
                details={"profile_type": "software_engineer"},
                success=True
            )
            
            # Check that info was called
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            
            # Check log message
            assert "profile_created" in call_args[0][0]
            
            # Check extra data
            extra_data = call_args[1]["extra"]
            assert extra_data["action"] == "profile_created"
            assert extra_data["user_session"] == "session123"
            assert extra_data["success"] is True
            assert extra_data["details"]["profile_type"] == "software_engineer"
    
    def test_performance_metric_logging(self, logging_service):
        """Test performance metric logging."""
        # Mock performance logger
        with patch('logging.getLogger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Log performance metric
            logging_service.log_performance_metric(
                metric_name="api_response_time",
                value=123.45,
                unit="ms",
                tags={"endpoint": "/api/test", "method": "GET"}
            )
            
            # Check that info was called
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            
            # Check log message
            assert "api_response_time=123.45ms" in call_args[0][0]
            
            # Check extra data
            extra_data = call_args[1]["extra"]
            assert extra_data["metric_name"] == "api_response_time"
            assert extra_data["value"] == 123.45
            assert extra_data["unit"] == "ms"
            assert extra_data["tags"]["endpoint"] == "/api/test"
    
    def test_security_event_logging(self, logging_service):
        """Test security event logging."""
        with patch.object(logging_service, 'get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Log security event
            logging_service.log_security_event(
                event_type="suspicious_activity",
                description="Multiple failed login attempts",
                severity="WARNING",
                user_session="session123",
                ip_address="192.168.1.100",
                additional_data={"attempt_count": 5}
            )
            
            # Check that warning was called
            mock_logger.warning.assert_called_once()
            call_args = mock_logger.warning.call_args
            
            # Check log message
            assert "suspicious_activity" in call_args[0][0]
            assert "Multiple failed login attempts" in call_args[0][0]
            
            # Check extra data
            extra_data = call_args[1]["extra"]
            assert extra_data["event_type"] == "suspicious_activity"
            assert extra_data["severity"] == "WARNING"
            assert extra_data["ip_address"] == "192.168.1.100"
            assert extra_data["additional_data"]["attempt_count"] == 5
    
    def test_log_statistics_collection(self, logging_service):
        """Test log statistics collection."""
        # Simulate some log entries
        logging_service._log_stats["INFO"] = 10
        logging_service._log_stats["ERROR"] = 2
        logging_service._log_stats["WARNING"] = 3
        
        # Add some recent logs
        now = datetime.now()
        logging_service._recent_logs.extend([
            {"timestamp": now - timedelta(minutes=30), "level": "INFO"},
            {"timestamp": now - timedelta(minutes=15), "level": "ERROR"},
            {"timestamp": now - timedelta(hours=2), "level": "WARNING"},
        ])
        
        # Add some performance metrics
        logging_service._performance_metrics["api_response_time"] = [100, 150, 200, 120, 180]
        
        # Add some error patterns
        logging_service._error_patterns["ValueError:test_operation"] = 3
        logging_service._error_patterns["ConnectionError:api_request"] = 1
        
        stats = logging_service.get_log_statistics()
        
        # Check basic statistics
        assert stats["total_logs"] == 3
        assert stats["logs_last_hour"] == 2  # Two logs within last hour
        assert stats["log_levels"]["INFO"] == 10
        assert stats["log_levels"]["ERROR"] == 2
        
        # Check performance metrics
        assert "api_response_time" in stats["performance_metrics"]
        perf_stats = stats["performance_metrics"]["api_response_time"]
        assert perf_stats["count"] == 5
        assert perf_stats["avg"] == 150.0  # (100+150+200+120+180)/5
        assert perf_stats["min"] == 100
        assert perf_stats["max"] == 200
        
        # Check error patterns
        assert "ValueError:test_operation" in stats["top_error_patterns"]
        assert stats["top_error_patterns"]["ValueError:test_operation"] == 3
    
    def test_health_metrics(self, logging_service):
        """Test health metrics calculation."""
        # Setup test data
        now = datetime.now()
        
        # Add logs with some errors
        logging_service._recent_logs.extend([
            {"timestamp": now - timedelta(minutes=30), "level": "INFO"},
            {"timestamp": now - timedelta(minutes=25), "level": "INFO"},
            {"timestamp": now - timedelta(minutes=20), "level": "ERROR"},
            {"timestamp": now - timedelta(minutes=15), "level": "INFO"},
            {"timestamp": now - timedelta(minutes=10), "level": "ERROR"},
        ])
        
        health = logging_service.get_health_metrics()
        
        # Check health status calculation
        assert "status" in health
        assert "error_rate_hour" in health
        assert "total_logs_hour" in health
        assert "timestamp" in health
        
        # Error rate should be 2/5 = 0.4 (40%)
        assert health["error_rate_hour"] == 0.4
        assert health["total_logs_hour"] == 5
        
        # With 40% error rate, status should be "unhealthy"
        assert health["status"] == "unhealthy"
    
    def test_metrics_clearing(self, logging_service):
        """Test metrics clearing functionality."""
        # Add some test data
        logging_service._log_stats["INFO"] = 5
        logging_service._recent_logs.append({"timestamp": datetime.now(), "level": "INFO"})
        logging_service._performance_metrics["test_metric"] = [1, 2, 3]
        logging_service._error_patterns["TestError:operation"] = 2
        
        # Clear metrics
        logging_service.clear_metrics()
        
        # Check that all metrics are cleared
        assert len(logging_service._log_stats) == 0
        assert len(logging_service._recent_logs) == 0
        assert len(logging_service._performance_metrics) == 0
        assert len(logging_service._error_patterns) == 0


class TestLoggingServiceIntegration:
    """Integration tests for the logging service."""
    
    def test_setup_logging_function(self):
        """Test the setup_logging function."""
        with patch('resume_optimizer.services.logging_service.get_settings') as mock_settings:
            mock_settings.return_value = Mock(debug=False)
            
            service = setup_logging()
            
            assert isinstance(service, LoggingService)
    
    def test_get_logging_service_singleton(self):
        """Test that get_logging_service returns singleton."""
        # Clear any existing instance
        import resume_optimizer.services.logging_service as logging_module
        logging_module._logging_service = None
        
        with patch('resume_optimizer.services.logging_service.get_settings') as mock_settings:
            mock_settings.return_value = Mock(debug=False)
            
            service1 = get_logging_service()
            service2 = get_logging_service()
            
            assert service1 is service2
    
    def test_convenience_functions(self):
        """Test convenience logging functions."""
        with patch('resume_optimizer.services.logging_service.get_logging_service') as mock_get_service:
            mock_service = Mock()
            mock_get_service.return_value = mock_service
            
            from resume_optimizer.services.logging_service import (
                log_api_request, log_service_operation, log_error,
                log_user_action, log_performance_metric, log_security_event
            )
            
            # Test each convenience function
            log_api_request("GET", "/test", 200, 0.1)
            mock_service.log_api_request.assert_called_once_with("GET", "/test", 200, 0.1)
            
            log_service_operation("test", "operation", 0.1, True)
            mock_service.log_service_operation.assert_called_once_with("test", "operation", 0.1, True)
            
            error = ValueError("test")
            context = {"test": "data"}
            log_error(error, context)
            mock_service.log_error.assert_called_once_with(error, context)
            
            log_user_action("test_action", "session123")
            mock_service.log_user_action.assert_called_once_with("test_action", "session123")
            
            log_performance_metric("test_metric", 123.45)
            mock_service.log_performance_metric.assert_called_once_with("test_metric", 123.45)
            
            log_security_event("test_event", "test description")
            mock_service.log_security_event.assert_called_once_with("test_event", "test description")


if __name__ == "__main__":
    pytest.main([__file__])