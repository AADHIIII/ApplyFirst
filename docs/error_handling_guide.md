# Comprehensive Error Handling and Fallback System

## Overview

The Resume Optimizer platform implements a comprehensive error handling and fallback system designed to provide graceful degradation when services fail, user-friendly error messages, and robust recovery mechanisms. This system ensures that users can continue to use the platform even when external services (like the Gemini API) are unavailable.

## Key Components

### 1. Error Handling Service (`error_handler.py`)

The central error handling service provides:

- **Centralized Error Management**: All errors are processed through a single service
- **Fallback Strategies**: Multiple fallback mechanisms for different failure scenarios
- **Circuit Breaker Pattern**: Prevents cascading failures by temporarily disabling failing services
- **User-Friendly Messages**: Converts technical errors into actionable user guidance
- **Error Tracking**: Comprehensive statistics and monitoring of error patterns

#### Key Features:

```python
from resume_optimizer.services.error_handler import (
    get_error_handler, ErrorContext, FallbackStrategy, with_error_handling
)

# Decorator for automatic error handling
@with_error_handling(
    operation="job_analysis",
    fallback_strategy=FallbackStrategy.TEMPLATE_ANALYSIS,
    max_retries=2
)
async def analyze_job_description(job_description):
    # Your service logic here
    pass
```

### 2. Logging Service (`logging_service.py`)

Comprehensive logging system that provides:

- **Structured JSON Logging**: Machine-readable logs for monitoring and analysis
- **Multiple Log Levels**: Debug, Info, Warning, Error, Critical
- **Categorized Logging**: API, Service, Error, Performance, Security, User Action logs
- **Performance Metrics**: Automatic tracking of response times and throughput
- **Log Analytics**: Built-in statistics and health metrics

#### Usage Examples:

```python
from resume_optimizer.services.logging_service import (
    log_api_request, log_service_operation, log_error, log_user_action
)

# Log API requests
log_api_request("GET", "/api/profile", 200, 0.123, user_session="session123")

# Log service operations
log_service_operation("analysis", "job_description_analysis", 1.5, True, 
                     details={"job_title": "Software Engineer"})

# Log errors with context
log_error(exception, {"operation": "optimization", "user_input": "data"})

# Log user actions
log_user_action("profile_created", "session123", {"profile_type": "engineer"})
```

### 3. Fallback Strategies

The system implements multiple fallback strategies:

#### Template-Based Analysis
When AI analysis fails, the system uses pattern matching and keyword extraction:

```python
# Automatically detects skills, experience level, and requirements
# from job description text using predefined patterns
ideal_candidate = await error_handler._template_based_job_analysis(context)
```

#### Simplified Processing
Provides basic functionality when full processing isn't available:

```python
# Returns minimal but functional results
simplified_result = await error_handler._simplified_job_analysis(context)
```

#### Graceful Degradation
Services continue to operate with reduced functionality rather than failing completely.

## Error Types and Recovery Actions

### 1. Authentication Errors
- **Cause**: Invalid or expired API keys
- **User Message**: "There's an issue with our AI service configuration. Please try again in a few minutes."
- **Recovery**: Use template-based fallback analysis
- **Retry**: Not recommended (configuration issue)

### 2. Rate Limit Errors
- **Cause**: Too many API requests in a short time
- **User Message**: "Our AI service is currently busy. Please wait a moment and try again."
- **Recovery**: Automatic retry with exponential backoff
- **Fallback**: Template-based analysis if retries fail

### 3. Quota Exceeded Errors
- **Cause**: Daily API usage limits reached
- **User Message**: "We've reached our daily AI processing limit. We'll use our backup analysis system."
- **Recovery**: Immediate fallback to template-based analysis
- **Retry**: Not applicable until quota resets

### 4. Network Errors
- **Cause**: Connection timeouts, DNS failures, etc.
- **User Message**: "We're having trouble connecting to our services. Please check your connection and try again."
- **Recovery**: Retry with exponential backoff
- **Fallback**: Template-based processing

### 5. Timeout Errors
- **Cause**: Requests taking too long to complete
- **User Message**: "The request is taking longer than expected. Please try again with simpler input."
- **Recovery**: Retry with shorter timeout
- **Fallback**: Simplified processing

## Circuit Breaker Pattern

The system implements circuit breakers to prevent cascading failures:

```python
# Circuit breaker triggers after 5 failures in 10 minutes
if error_handler.is_circuit_breaker_open("operation_name"):
    # Use fallback immediately instead of attempting the operation
    return fallback_result
```

### Circuit Breaker States:
1. **Closed**: Normal operation, requests pass through
2. **Open**: Failures detected, requests blocked for 5 minutes
3. **Half-Open**: Testing if service has recovered

## Monitoring and Analytics

### Error Statistics
```python
stats = error_handler.get_error_statistics()
# Returns:
# {
#     "total_errors": 150,
#     "error_types": {
#         "RateLimitError": {"count": 45, "operations": ["job_analysis"]},
#         "ConnectionError": {"count": 23, "operations": ["url_extraction"]}
#     },
#     "circuit_breakers": ["gemini_api"],
#     "recent_errors": 12
# }
```

### Health Metrics
```python
health = logging_service.get_health_metrics()
# Returns:
# {
#     "status": "healthy|degraded|unhealthy",
#     "error_rate_hour": 0.05,
#     "total_logs_hour": 1250,
#     "top_errors": ["RateLimitError", "TimeoutError"],
#     "timestamp": "2024-01-01T12:00:00Z"
# }
```

## API Integration

### Enhanced Exception Handlers

The FastAPI application includes comprehensive exception handlers:

```python
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    # Logs error with full context
    # Returns user-friendly error response
    # Includes recovery suggestions
    pass
```

### Health Check Endpoints

- **`/health`**: Basic health status with service availability
- **`/health/detailed`**: Comprehensive metrics and statistics

## Best Practices

### 1. Service Implementation
```python
@with_error_handling(
    operation="service_operation",
    fallback_strategy=FallbackStrategy.TEMPLATE_ANALYSIS,
    max_retries=3
)
async def your_service_method(self, data, session_id=None, request_id=None):
    # Always include session_id and request_id for error tracking
    # Log start of operation
    # Perform main logic
    # Log completion with metrics
    pass
```

### 2. Error Context
Always provide rich context when handling errors:

```python
context = ErrorContext(
    operation="job_analysis",
    user_session_id=session_id,
    request_id=request_id,
    additional_data={
        "job_title": job_description.title,
        "text_length": len(job_description.text),
        "user_input_type": "url" or "text"
    }
)
```

### 3. User Communication
- Use clear, non-technical language
- Provide actionable next steps
- Indicate when the issue is temporary vs. permanent
- Offer alternative approaches when possible

### 4. Logging Strategy
```python
# Log user actions for analytics
log_user_action("feature_used", session_id, {"feature": "job_analysis"})

# Log performance metrics
log_performance_metric("job_analysis_duration", duration_ms, 
                      tags={"complexity": "high"})

# Log errors with full context
log_error(exception, error_context, severity="ERROR", 
          user_session=session_id, request_id=request_id)
```

## Testing Error Scenarios

### Unit Tests
```python
@pytest.mark.asyncio
async def test_gemini_api_failure_recovery():
    # Mock Gemini API to fail
    # Verify fallback is used
    # Check error logging
    # Validate user-friendly response
    pass
```

### Integration Tests
```python
@pytest.mark.asyncio
async def test_end_to_end_error_recovery():
    # Test complete workflow with service failures
    # Verify graceful degradation
    # Check that users can still complete tasks
    pass
```

### Load Testing
```python
def test_error_handling_under_load():
    # Generate high error rates
    # Verify circuit breakers trigger
    # Check system stability
    # Validate error statistics accuracy
    pass
```

## Configuration

### Environment Variables
```bash
# Logging configuration
LOG_LEVEL=INFO
LOG_FORMAT=json  # or 'simple' for development

# Error handling configuration
MAX_RETRIES=3
CIRCUIT_BREAKER_THRESHOLD=5
CIRCUIT_BREAKER_TIMEOUT=300  # 5 minutes

# Fallback configuration
ENABLE_TEMPLATE_FALLBACK=true
FALLBACK_CONFIDENCE_THRESHOLD=0.5
```

### Settings
```python
class Settings(BaseSettings):
    # Error handling settings
    max_retries: int = 3
    circuit_breaker_threshold: int = 5
    circuit_breaker_timeout_minutes: int = 5
    
    # Logging settings
    log_level: str = "INFO"
    structured_logging: bool = True
    log_retention_days: int = 30
```

## Monitoring and Alerting

### Key Metrics to Monitor
1. **Error Rate**: Percentage of requests resulting in errors
2. **Response Time**: P95 response times for each service
3. **Fallback Usage**: Frequency of fallback strategy usage
4. **Circuit Breaker Triggers**: When and why circuit breakers activate
5. **User Impact**: How errors affect user completion rates

### Alert Thresholds
- Error rate > 10% for 5 minutes
- Circuit breaker triggered
- Fallback usage > 50% for 10 minutes
- Critical errors (authentication, configuration)

### Dashboard Metrics
```python
# Example monitoring dashboard data
{
    "error_rate_1h": 0.05,
    "avg_response_time_ms": 250,
    "fallback_usage_rate": 0.15,
    "active_circuit_breakers": [],
    "top_error_types": ["RateLimitError", "TimeoutError"],
    "user_completion_rate": 0.92
}
```

## Recovery Procedures

### 1. High Error Rate
1. Check service health endpoints
2. Review error logs for patterns
3. Verify external service status (Gemini API)
4. Consider enabling additional fallbacks
5. Scale resources if needed

### 2. Circuit Breaker Activation
1. Identify root cause of failures
2. Fix underlying issue
3. Reset circuit breaker if needed
4. Monitor recovery metrics

### 3. Fallback Quality Issues
1. Review fallback algorithm accuracy
2. Update template patterns
3. Improve keyword extraction
4. Enhance user feedback collection

This comprehensive error handling system ensures that the Resume Optimizer platform remains reliable and user-friendly even when facing various failure scenarios, providing a robust foundation for production deployment.