"""Comprehensive logging and monitoring service for the Resume Optimizer platform."""

import logging
import logging.handlers
import json
import os
import sys
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
import asyncio
from collections import defaultdict, deque

from ..config import get_settings


class LogLevel(Enum):
    """Log levels for structured logging."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCategory(Enum):
    """Categories for organizing log messages."""
    API = "api"
    SERVICE = "service"
    ERROR = "error"
    PERFORMANCE = "performance"
    SECURITY = "security"
    USER_ACTION = "user_action"
    SYSTEM = "system"


class StructuredLogFormatter(logging.Formatter):
    """Custom formatter for structured JSON logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception information if present
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": self.formatException(record.exc_info) if record.exc_info else None
            }
        
        # Add extra fields from the log record
        extra_fields = {}
        for key, value in record.__dict__.items():
            if key not in {
                'name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename',
                'module', 'lineno', 'funcName', 'created', 'msecs', 'relativeCreated',
                'thread', 'threadName', 'processName', 'process', 'getMessage', 'exc_info',
                'exc_text', 'stack_info', 'message'
            }:
                extra_fields[key] = value
        
        if extra_fields:
            log_entry["extra"] = extra_fields
        
        return json.dumps(log_entry, default=str, ensure_ascii=False)


class LoggingService:
    """
    Comprehensive logging service with structured logging, monitoring, and analytics.
    
    Provides centralized logging configuration, performance monitoring, error tracking,
    and log analytics for the Resume Optimizer platform.
    """
    
    def __init__(self):
        """Initialize the logging service."""
        self.settings = get_settings()
        self._loggers = {}
        self._log_stats = defaultdict(int)
        self._recent_logs = deque(maxlen=1000)  # Keep last 1000 log entries
        self._performance_metrics = defaultdict(list)
        self._error_patterns = defaultdict(int)
        
        # Setup logging configuration
        self._setup_logging()
    
    def _setup_logging(self):
        """Set up logging configuration with structured formatting."""
        # Create logs directory if it doesn't exist
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG if self.settings.debug else logging.INFO)
        
        # Remove existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Console handler with structured formatting
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        if self.settings.debug:
            # Use simple formatting for development
            console_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
        else:
            # Use structured JSON formatting for production
            console_formatter = StructuredLogFormatter()
        
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # File handler for all logs
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / "resume_optimizer.log",
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(StructuredLogFormatter())
        root_logger.addHandler(file_handler)
        
        # Error-specific file handler
        error_handler = logging.handlers.RotatingFileHandler(
            log_dir / "errors.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=10
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(StructuredLogFormatter())
        root_logger.addHandler(error_handler)
        
        # Performance metrics file handler
        performance_handler = logging.handlers.RotatingFileHandler(
            log_dir / "performance.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=5
        )
        performance_handler.setLevel(logging.INFO)
        performance_handler.setFormatter(StructuredLogFormatter())
        
        # Create performance logger
        perf_logger = logging.getLogger("performance")
        perf_logger.addHandler(performance_handler)
        perf_logger.propagate = False
        
        # Setup custom log handler for statistics
        stats_handler = LogStatsHandler(self)
        stats_handler.setLevel(logging.DEBUG)
        root_logger.addHandler(stats_handler)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get or create a logger with the specified name."""
        if name not in self._loggers:
            logger = logging.getLogger(name)
            self._loggers[name] = logger
        return self._loggers[name]
    
    def log_api_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        response_time: float,
        user_session: Optional[str] = None,
        request_id: Optional[str] = None,
        error: Optional[str] = None
    ):
        """Log API request with structured data."""
        logger = self.get_logger("api")
        
        log_data = {
            "category": LogCategory.API.value,
            "method": method,
            "endpoint": endpoint,
            "status_code": status_code,
            "response_time_ms": round(response_time * 1000, 2),
            "user_session": user_session,
            "request_id": request_id,
        }
        
        if error:
            log_data["error"] = error
            logger.error(f"API request failed: {method} {endpoint}", extra=log_data)
        else:
            logger.info(f"API request: {method} {endpoint}", extra=log_data)
        
        # Track performance metrics
        self._performance_metrics[f"api_{endpoint}"].append(response_time)
    
    def log_service_operation(
        self,
        service: str,
        operation: str,
        duration: float,
        success: bool,
        details: Optional[Dict[str, Any]] = None,
        user_session: Optional[str] = None
    ):
        """Log service operation with performance metrics."""
        logger = self.get_logger(f"service.{service}")
        
        log_data = {
            "category": LogCategory.SERVICE.value,
            "service": service,
            "operation": operation,
            "duration_ms": round(duration * 1000, 2),
            "success": success,
            "user_session": user_session,
        }
        
        if details:
            log_data.update(details)
        
        if success:
            logger.info(f"Service operation completed: {service}.{operation}", extra=log_data)
        else:
            logger.error(f"Service operation failed: {service}.{operation}", extra=log_data)
        
        # Track performance metrics
        self._performance_metrics[f"service_{service}_{operation}"].append(duration)
    
    def log_error(
        self,
        error: Exception,
        context: Dict[str, Any],
        severity: str = "ERROR",
        user_session: Optional[str] = None,
        request_id: Optional[str] = None
    ):
        """Log error with comprehensive context information."""
        logger = self.get_logger("error")
        
        error_type = type(error).__name__
        error_message = str(error)
        
        log_data = {
            "category": LogCategory.ERROR.value,
            "error_type": error_type,
            "error_message": error_message,
            "severity": severity,
            "context": context,
            "user_session": user_session,
            "request_id": request_id,
        }
        
        # Track error patterns
        error_pattern = f"{error_type}:{context.get('operation', 'unknown')}"
        self._error_patterns[error_pattern] += 1
        
        if severity == "CRITICAL":
            logger.critical(f"Critical error: {error_message}", extra=log_data, exc_info=True)
        elif severity == "ERROR":
            logger.error(f"Error: {error_message}", extra=log_data, exc_info=True)
        else:
            logger.warning(f"Warning: {error_message}", extra=log_data)
    
    def log_user_action(
        self,
        action: str,
        user_session: str,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True
    ):
        """Log user action for analytics and monitoring."""
        logger = self.get_logger("user_action")
        
        log_data = {
            "category": LogCategory.USER_ACTION.value,
            "action": action,
            "user_session": user_session,
            "success": success,
            "timestamp": datetime.now().isoformat(),
        }
        
        if details:
            log_data["details"] = details
        
        logger.info(f"User action: {action}", extra=log_data)
    
    def log_performance_metric(
        self,
        metric_name: str,
        value: float,
        unit: str = "ms",
        tags: Optional[Dict[str, str]] = None
    ):
        """Log performance metric for monitoring."""
        perf_logger = logging.getLogger("performance")
        
        log_data = {
            "category": LogCategory.PERFORMANCE.value,
            "metric_name": metric_name,
            "value": value,
            "unit": unit,
            "timestamp": datetime.now().isoformat(),
        }
        
        if tags:
            log_data["tags"] = tags
        
        perf_logger.info(f"Performance metric: {metric_name}={value}{unit}", extra=log_data)
        
        # Store for analytics
        self._performance_metrics[metric_name].append(value)
    
    def log_security_event(
        self,
        event_type: str,
        description: str,
        severity: str = "WARNING",
        user_session: Optional[str] = None,
        ip_address: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Log security-related events."""
        logger = self.get_logger("security")
        
        log_data = {
            "category": LogCategory.SECURITY.value,
            "event_type": event_type,
            "description": description,
            "severity": severity,
            "user_session": user_session,
            "ip_address": ip_address,
            "timestamp": datetime.now().isoformat(),
        }
        
        if additional_data:
            log_data["additional_data"] = additional_data
        
        if severity == "CRITICAL":
            logger.critical(f"Security event: {event_type} - {description}", extra=log_data)
        elif severity == "ERROR":
            logger.error(f"Security event: {event_type} - {description}", extra=log_data)
        else:
            logger.warning(f"Security event: {event_type} - {description}", extra=log_data)
    
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get comprehensive log statistics for monitoring."""
        now = datetime.now()
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)
        
        # Calculate recent log counts
        recent_logs_hour = [log for log in self._recent_logs if log["timestamp"] > hour_ago]
        recent_logs_day = [log for log in self._recent_logs if log["timestamp"] > day_ago]
        
        # Calculate performance statistics
        performance_stats = {}
        for metric_name, values in self._performance_metrics.items():
            if values:
                recent_values = values[-100:]  # Last 100 measurements
                performance_stats[metric_name] = {
                    "count": len(recent_values),
                    "avg": sum(recent_values) / len(recent_values),
                    "min": min(recent_values),
                    "max": max(recent_values),
                    "p95": sorted(recent_values)[int(len(recent_values) * 0.95)] if len(recent_values) > 20 else max(recent_values)
                }
        
        # Error pattern analysis
        top_error_patterns = sorted(
            self._error_patterns.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        return {
            "total_logs": len(self._recent_logs),
            "logs_last_hour": len(recent_logs_hour),
            "logs_last_day": len(recent_logs_day),
            "log_levels": dict(self._log_stats),
            "performance_metrics": performance_stats,
            "top_error_patterns": dict(top_error_patterns),
            "error_rate_hour": len([log for log in recent_logs_hour if log.get("level") in ["ERROR", "CRITICAL"]]) / max(len(recent_logs_hour), 1),
            "error_rate_day": len([log for log in recent_logs_day if log.get("level") in ["ERROR", "CRITICAL"]]) / max(len(recent_logs_day), 1),
        }
    
    def get_health_metrics(self) -> Dict[str, Any]:
        """Get health metrics for system monitoring."""
        stats = self.get_log_statistics()
        
        # Determine health status based on error rates and performance
        error_rate_hour = stats["error_rate_hour"]
        
        if error_rate_hour > 0.1:  # More than 10% errors
            health_status = "unhealthy"
        elif error_rate_hour > 0.05:  # More than 5% errors
            health_status = "degraded"
        else:
            health_status = "healthy"
        
        return {
            "status": health_status,
            "error_rate_hour": error_rate_hour,
            "total_logs_hour": stats["logs_last_hour"],
            "top_errors": list(stats["top_error_patterns"].keys())[:3],
            "timestamp": datetime.now().isoformat(),
        }
    
    def clear_metrics(self):
        """Clear metrics (useful for testing)."""
        self._log_stats.clear()
        self._recent_logs.clear()
        self._performance_metrics.clear()
        self._error_patterns.clear()


class LogStatsHandler(logging.Handler):
    """Custom log handler for collecting statistics."""
    
    def __init__(self, logging_service: LoggingService):
        super().__init__()
        self.logging_service = logging_service
    
    def emit(self, record: logging.LogRecord):
        """Process log record for statistics."""
        try:
            # Update log level statistics
            self.logging_service._log_stats[record.levelname] += 1
            
            # Store recent log entry
            log_entry = {
                "timestamp": datetime.fromtimestamp(record.created),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
            
            # Add extra fields if present
            if hasattr(record, 'category'):
                log_entry["category"] = record.category
            if hasattr(record, 'user_session'):
                log_entry["user_session"] = record.user_session
            
            self.logging_service._recent_logs.append(log_entry)
            
        except Exception:
            # Ignore errors in statistics collection to avoid logging loops
            pass


# Global logging service instance
_logging_service = None


def get_logging_service() -> LoggingService:
    """Get or create the global logging service instance."""
    global _logging_service
    if _logging_service is None:
        _logging_service = LoggingService()
    return _logging_service


def setup_logging():
    """Setup logging configuration for the application."""
    logging_service = get_logging_service()
    return logging_service


# Convenience functions for common logging operations
def log_api_request(method: str, endpoint: str, status_code: int, response_time: float, **kwargs):
    """Log API request."""
    get_logging_service().log_api_request(method, endpoint, status_code, response_time, **kwargs)


def log_service_operation(service: str, operation: str, duration: float, success: bool, **kwargs):
    """Log service operation."""
    get_logging_service().log_service_operation(service, operation, duration, success, **kwargs)


def log_error(error: Exception, context: Dict[str, Any], **kwargs):
    """Log error."""
    get_logging_service().log_error(error, context, **kwargs)


def log_user_action(action: str, user_session: str, **kwargs):
    """Log user action."""
    get_logging_service().log_user_action(action, user_session, **kwargs)


def log_performance_metric(metric_name: str, value: float, **kwargs):
    """Log performance metric."""
    get_logging_service().log_performance_metric(metric_name, value, **kwargs)


def log_security_event(event_type: str, description: str, **kwargs):
    """Log security event."""
    get_logging_service().log_security_event(event_type, description, **kwargs)