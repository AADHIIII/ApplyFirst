"""Comprehensive error handling and fallback system for the Resume Optimizer platform."""

import logging
import traceback
from typing import Dict, Any, Optional, List, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
import asyncio
from functools import wraps

from ..models.analysis import IdealCandidate, SkillRequirement, EducationRequirement, ExperienceRequirement
from ..models.job_description import JobDescription
from ..models.profile import Profile
from ..models.optimization import MatchScore, Recommendation, OptimizedProfile
from .gemini_client import GeminiAPIError, AuthenticationError, RateLimitError, QuotaExceededError


logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Error severity levels for monitoring and alerting."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FallbackStrategy(Enum):
    """Available fallback strategies when primary services fail."""
    TEMPLATE_ANALYSIS = "template_analysis"
    CACHED_RESPONSE = "cached_response"
    SIMPLIFIED_PROCESSING = "simplified_processing"
    USER_GUIDANCE = "user_guidance"
    GRACEFUL_DEGRADATION = "graceful_degradation"


class ErrorContext:
    """Context information for error handling and recovery."""
    
    def __init__(
        self,
        operation: str,
        user_session_id: Optional[str] = None,
        request_id: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        self.operation = operation
        self.user_session_id = user_session_id
        self.request_id = request_id
        self.additional_data = additional_data or {}
        self.timestamp = datetime.now()
        self.retry_count = 0
        self.fallback_used = None


class RecoveryAction:
    """Represents a recovery action that can be taken when an error occurs."""
    
    def __init__(
        self,
        action_type: str,
        description: str,
        user_message: str,
        technical_details: Optional[str] = None,
        retry_possible: bool = False,
        fallback_available: bool = False
    ):
        self.action_type = action_type
        self.description = description
        self.user_message = user_message
        self.technical_details = technical_details
        self.retry_possible = retry_possible
        self.fallback_available = fallback_available


class ErrorHandlingService:
    """
    Comprehensive error handling service with graceful degradation and fallback mechanisms.
    
    Provides centralized error handling, user-friendly error messages, recovery options,
    and fallback strategies when primary services fail.
    """
    
    def __init__(self):
        """Initialize the error handling service."""
        self._error_counts = {}
        self._circuit_breakers = {}
        self._fallback_handlers = {}
        self._recovery_actions = {}
        
        # Initialize fallback handlers
        self._setup_fallback_handlers()
        self._setup_recovery_actions()
    
    def _setup_fallback_handlers(self):
        """Set up fallback handlers for different service failures."""
        self._fallback_handlers = {
            "job_analysis": self._fallback_job_analysis,
            "profile_optimization": self._fallback_profile_optimization,
            "match_scoring": self._fallback_match_scoring,
            "recommendation_generation": self._fallback_recommendation_generation,
            "export_generation": self._fallback_export_generation,
        }
    
    def _setup_recovery_actions(self):
        """Set up recovery actions for different error types."""
        self._recovery_actions = {
            AuthenticationError: RecoveryAction(
                action_type="configuration_error",
                description="API authentication failed",
                user_message="There's an issue with our AI service configuration. Please try again in a few minutes, or contact support if the problem persists.",
                technical_details="Gemini API key is invalid or expired",
                retry_possible=False,
                fallback_available=True
            ),
            RateLimitError: RecoveryAction(
                action_type="rate_limit",
                description="API rate limit exceeded",
                user_message="Our AI service is currently busy. Please wait a moment and try again.",
                technical_details="Gemini API rate limit exceeded",
                retry_possible=True,
                fallback_available=True
            ),
            QuotaExceededError: RecoveryAction(
                action_type="quota_exceeded",
                description="API quota exceeded",
                user_message="We've reached our daily AI processing limit. We'll use our backup analysis system to help you.",
                technical_details="Gemini API quota exceeded",
                retry_possible=False,
                fallback_available=True
            ),
            ConnectionError: RecoveryAction(
                action_type="connection_error",
                description="Network connection failed",
                user_message="We're having trouble connecting to our services. Please check your internet connection and try again.",
                technical_details="Network connection to external services failed",
                retry_possible=True,
                fallback_available=True
            ),
            TimeoutError: RecoveryAction(
                action_type="timeout",
                description="Request timed out",
                user_message="The request is taking longer than expected. Please try again with a shorter job description or simpler profile.",
                technical_details="Request exceeded timeout threshold",
                retry_possible=True,
                fallback_available=True
            ),
        }
    
    async def handle_error(
        self,
        error: Exception,
        context: ErrorContext,
        fallback_strategy: Optional[FallbackStrategy] = None
    ) -> Dict[str, Any]:
        """
        Handle an error with appropriate recovery actions and fallbacks.
        
        Args:
            error: The exception that occurred
            context: Context information about the error
            fallback_strategy: Optional specific fallback strategy to use
            
        Returns:
            Dict containing error information and recovery options
        """
        # Log the error with context
        await self._log_error(error, context)
        
        # Update error tracking
        self._update_error_tracking(error, context)
        
        # Determine recovery action
        recovery_action = self._get_recovery_action(error)
        
        # Check if circuit breaker should be triggered
        if self._should_trigger_circuit_breaker(context.operation, error):
            await self._trigger_circuit_breaker(context.operation)
        
        # Prepare error response
        error_response = {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "user_message": recovery_action.user_message,
            "recovery_action": {
                "type": recovery_action.action_type,
                "description": recovery_action.description,
                "retry_possible": recovery_action.retry_possible,
                "fallback_available": recovery_action.fallback_available,
            },
            "context": {
                "operation": context.operation,
                "timestamp": context.timestamp.isoformat(),
                "retry_count": context.retry_count,
            },
            "severity": self._determine_severity(error).value,
        }
        
        # Add technical details for debugging (not shown to end users)
        if recovery_action.technical_details:
            error_response["technical_details"] = recovery_action.technical_details
        
        # Add fallback result if available
        if recovery_action.fallback_available and fallback_strategy:
            try:
                fallback_result = await self._execute_fallback(
                    context.operation, 
                    fallback_strategy, 
                    context
                )
                error_response["fallback_result"] = fallback_result
                error_response["fallback_used"] = fallback_strategy.value
                context.fallback_used = fallback_strategy.value
            except Exception as fallback_error:
                logger.error(f"Fallback execution failed: {fallback_error}")
                error_response["fallback_error"] = str(fallback_error)
        
        return error_response
    
    async def _log_error(self, error: Exception, context: ErrorContext):
        """Log error with appropriate level and context information."""
        severity = self._determine_severity(error)
        
        log_data = {
            "operation": context.operation,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "user_session": context.user_session_id,
            "request_id": context.request_id,
            "retry_count": context.retry_count,
            "timestamp": context.timestamp.isoformat(),
            "additional_data": context.additional_data,
        }
        
        if severity == ErrorSeverity.CRITICAL:
            logger.critical(f"Critical error in {context.operation}: {error}", extra=log_data, exc_info=True)
        elif severity == ErrorSeverity.HIGH:
            logger.error(f"High severity error in {context.operation}: {error}", extra=log_data, exc_info=True)
        elif severity == ErrorSeverity.MEDIUM:
            logger.warning(f"Medium severity error in {context.operation}: {error}", extra=log_data)
        else:
            logger.info(f"Low severity error in {context.operation}: {error}", extra=log_data)
    
    def _determine_severity(self, error: Exception) -> ErrorSeverity:
        """Determine the severity level of an error."""
        if isinstance(error, (AuthenticationError, QuotaExceededError)):
            return ErrorSeverity.HIGH
        elif isinstance(error, (RateLimitError, ConnectionError)):
            return ErrorSeverity.MEDIUM
        elif isinstance(error, (TimeoutError, ValueError)):
            return ErrorSeverity.LOW
        elif isinstance(error, GeminiAPIError):
            return ErrorSeverity.MEDIUM
        else:
            return ErrorSeverity.HIGH
    
    def _get_recovery_action(self, error: Exception) -> RecoveryAction:
        """Get the appropriate recovery action for an error type."""
        error_type = type(error)
        
        # Check for exact match first
        if error_type in self._recovery_actions:
            return self._recovery_actions[error_type]
        
        # Check for parent class matches
        for registered_type, action in self._recovery_actions.items():
            if isinstance(error, registered_type):
                return action
        
        # Default recovery action for unknown errors
        return RecoveryAction(
            action_type="unknown_error",
            description="An unexpected error occurred",
            user_message="We encountered an unexpected issue. Please try again, and contact support if the problem persists.",
            technical_details=f"Unhandled error type: {error_type.__name__}",
            retry_possible=True,
            fallback_available=True
        )
    
    def _update_error_tracking(self, error: Exception, context: ErrorContext):
        """Update error tracking for monitoring and circuit breaker logic."""
        error_key = f"{context.operation}:{type(error).__name__}"
        
        if error_key not in self._error_counts:
            self._error_counts[error_key] = {
                "count": 0,
                "first_occurrence": datetime.now(),
                "last_occurrence": datetime.now(),
                "recent_errors": []
            }
        
        error_info = self._error_counts[error_key]
        error_info["count"] += 1
        error_info["last_occurrence"] = datetime.now()
        
        # Keep track of recent errors (last 10 minutes)
        cutoff_time = datetime.now() - timedelta(minutes=10)
        error_info["recent_errors"] = [
            ts for ts in error_info["recent_errors"] 
            if ts > cutoff_time
        ]
        error_info["recent_errors"].append(datetime.now())
    
    def _should_trigger_circuit_breaker(self, operation: str, error: Exception) -> bool:
        """Determine if a circuit breaker should be triggered."""
        error_key = f"{operation}:{type(error).__name__}"
        
        if error_key not in self._error_counts:
            return False
        
        error_info = self._error_counts[error_key]
        
        # Trigger circuit breaker if we have more than 5 errors in the last 10 minutes
        return len(error_info["recent_errors"]) > 5
    
    async def _trigger_circuit_breaker(self, operation: str):
        """Trigger circuit breaker for an operation."""
        if operation not in self._circuit_breakers:
            self._circuit_breakers[operation] = {
                "triggered_at": datetime.now(),
                "reset_at": datetime.now() + timedelta(minutes=5),
                "failure_count": 0
            }
            
            logger.warning(f"Circuit breaker triggered for operation: {operation}")
    
    def is_circuit_breaker_open(self, operation: str) -> bool:
        """Check if circuit breaker is open for an operation."""
        if operation not in self._circuit_breakers:
            return False
        
        breaker = self._circuit_breakers[operation]
        
        # Check if circuit breaker should be reset
        if datetime.now() > breaker["reset_at"]:
            del self._circuit_breakers[operation]
            logger.info(f"Circuit breaker reset for operation: {operation}")
            return False
        
        return True
    
    async def _execute_fallback(
        self,
        operation: str,
        strategy: FallbackStrategy,
        context: ErrorContext
    ) -> Any:
        """Execute a fallback strategy for a failed operation."""
        if operation not in self._fallback_handlers:
            raise ValueError(f"No fallback handler available for operation: {operation}")
        
        fallback_handler = self._fallback_handlers[operation]
        
        logger.info(f"Executing fallback strategy {strategy.value} for operation {operation}")
        
        try:
            return await fallback_handler(strategy, context)
        except Exception as e:
            logger.error(f"Fallback execution failed for {operation}: {e}")
            raise
    
    async def _fallback_job_analysis(
        self, 
        strategy: FallbackStrategy, 
        context: ErrorContext
    ) -> IdealCandidate:
        """Fallback handler for job description analysis."""
        if strategy == FallbackStrategy.TEMPLATE_ANALYSIS:
            return await self._template_based_job_analysis(context)
        elif strategy == FallbackStrategy.SIMPLIFIED_PROCESSING:
            return await self._simplified_job_analysis(context)
        else:
            raise ValueError(f"Unsupported fallback strategy for job analysis: {strategy}")
    
    async def _fallback_profile_optimization(
        self, 
        strategy: FallbackStrategy, 
        context: ErrorContext
    ) -> OptimizedProfile:
        """Fallback handler for profile optimization."""
        if strategy == FallbackStrategy.TEMPLATE_ANALYSIS:
            return await self._template_based_optimization(context)
        else:
            raise ValueError(f"Unsupported fallback strategy for profile optimization: {strategy}")
    
    async def _fallback_match_scoring(
        self, 
        strategy: FallbackStrategy, 
        context: ErrorContext
    ) -> MatchScore:
        """Fallback handler for match scoring."""
        if strategy == FallbackStrategy.SIMPLIFIED_PROCESSING:
            return await self._simplified_match_scoring(context)
        else:
            raise ValueError(f"Unsupported fallback strategy for match scoring: {strategy}")
    
    async def _fallback_recommendation_generation(
        self, 
        strategy: FallbackStrategy, 
        context: ErrorContext
    ) -> List[Recommendation]:
        """Fallback handler for recommendation generation."""
        if strategy == FallbackStrategy.TEMPLATE_ANALYSIS:
            return await self._template_based_recommendations(context)
        else:
            raise ValueError(f"Unsupported fallback strategy for recommendations: {strategy}")
    
    async def _fallback_export_generation(
        self, 
        strategy: FallbackStrategy, 
        context: ErrorContext
    ) -> bytes:
        """Fallback handler for export generation."""
        if strategy == FallbackStrategy.SIMPLIFIED_PROCESSING:
            return await self._simplified_export_generation(context)
        else:
            raise ValueError(f"Unsupported fallback strategy for export: {strategy}")
    
    async def _template_based_job_analysis(self, context: ErrorContext) -> IdealCandidate:
        """Create a template-based job analysis when AI is unavailable."""
        job_description = context.additional_data.get("job_description")
        if not job_description:
            raise ValueError("Job description not provided in context")
        
        # Extract basic information from job description text
        text_lower = job_description.extracted_text.lower()
        
        # Determine experience level
        if any(term in text_lower for term in ["senior", "lead", "principal", "staff"]):
            min_years = 5
            experience_level = "senior"
        elif any(term in text_lower for term in ["junior", "entry", "graduate", "intern"]):
            min_years = 0
            experience_level = "junior"
        else:
            min_years = 2
            experience_level = "mid-level"
        
        # Common technical skills to look for
        tech_skills_map = {
            "python": ["python", "django", "flask", "fastapi"],
            "javascript": ["javascript", "js", "node", "react", "angular", "vue"],
            "java": ["java", "spring", "hibernate"],
            "sql": ["sql", "database", "mysql", "postgresql", "oracle"],
            "cloud": ["aws", "azure", "gcp", "cloud"],
            "devops": ["docker", "kubernetes", "jenkins", "ci/cd", "devops"],
            "api": ["api", "rest", "graphql", "microservices"],
            "git": ["git", "github", "gitlab", "version control"],
        }
        
        # Extract skills found in job description
        found_skills = []
        for skill_category, keywords in tech_skills_map.items():
            if any(keyword in text_lower for keyword in keywords):
                proficiency = "advanced" if experience_level == "senior" else "intermediate"
                found_skills.append(SkillRequirement(
                    name=skill_category.title(),
                    category="technical",
                    proficiency_level=proficiency,
                    is_mandatory=True,
                    years_required=min_years if min_years > 0 else None
                ))
        
        # Add common soft skills
        soft_skills = ["Communication", "Problem Solving", "Team Collaboration"]
        for skill in soft_skills:
            found_skills.append(SkillRequirement(
                name=skill,
                category="soft",
                proficiency_level="intermediate",
                is_mandatory=False
            ))
        
        # Create experience requirements
        experience_req = ExperienceRequirement(
            min_years_total=min_years,
            min_years_relevant=max(0, min_years - 1),
            leadership_required="lead" in text_lower or "manager" in text_lower,
            industry_experience=[],
            role_types=[experience_level],
            company_sizes=[]
        )
        
        # Create education requirements
        education_level = "bachelor"
        if any(term in text_lower for term in ["phd", "doctorate"]):
            education_level = "phd"
        elif any(term in text_lower for term in ["master", "mba"]):
            education_level = "master"
        
        education_req = EducationRequirement(
            degree_level=education_level,
            field_of_study=["Computer Science", "Engineering", "Related Field"],
            is_mandatory=False
        )
        
        # Create ideal candidate
        ideal_candidate = IdealCandidate(
            required_skills=found_skills,
            preferred_education=[education_req],
            experience_requirements=experience_req,
            personality_traits=["analytical thinking", "attention to detail", "adaptability"],
            cultural_fit_indicators=["team player", "continuous learner", "problem solver"],
            quantified_outcomes=["deliver projects on time", "maintain code quality", "collaborate effectively"],
            confidence_score=0.4,  # Lower confidence for template-based analysis
            analysis_notes=[
                "Generated using template-based fallback analysis",
                "AI analysis unavailable - using pattern matching and keywords",
                "Results may be less accurate than AI-powered analysis"
            ]
        )
        
        return ideal_candidate
    
    async def _simplified_job_analysis(self, context: ErrorContext) -> IdealCandidate:
        """Create a simplified job analysis with minimal processing."""
        # Create a very basic ideal candidate profile
        basic_skills = [
            SkillRequirement(
                name="Communication",
                category="soft",
                proficiency_level="intermediate",
                is_mandatory=True
            ),
            SkillRequirement(
                name="Problem Solving",
                category="soft", 
                proficiency_level="intermediate",
                is_mandatory=True
            )
        ]
        
        basic_experience = ExperienceRequirement(
            min_years_total=1,
            min_years_relevant=1,
            leadership_required=False
        )
        
        basic_education = EducationRequirement(
            degree_level="bachelor",
            field_of_study=["Any"],
            is_mandatory=False
        )
        
        return IdealCandidate(
            required_skills=basic_skills,
            preferred_education=[basic_education],
            experience_requirements=basic_experience,
            personality_traits=["adaptable", "motivated"],
            cultural_fit_indicators=["team oriented"],
            quantified_outcomes=["meet expectations"],
            confidence_score=0.2,
            analysis_notes=["Simplified analysis due to service limitations"]
        )
    
    async def _template_based_optimization(self, context: ErrorContext) -> OptimizedProfile:
        """Create template-based profile optimization."""
        profile = context.additional_data.get("profile")
        ideal_candidate = context.additional_data.get("ideal_candidate")
        
        if not profile or not ideal_candidate:
            raise ValueError("Profile and ideal candidate required for optimization")
        
        # Create basic optimized profile with minimal changes
        optimized_profile = OptimizedProfile(
            original_profile=profile,
            optimized_sections={
                "summary": "Experienced professional with strong technical and communication skills.",
                "skills": profile.skills,  # Keep original skills
                "experience": profile.experience,  # Keep original experience
                "projects": profile.projects  # Keep original projects
            },
            applied_recommendations=[],
            optimization_notes=[
                "Template-based optimization applied",
                "Limited optimization due to AI service unavailability"
            ]
        )
        
        return optimized_profile
    
    async def _simplified_match_scoring(self, context: ErrorContext) -> MatchScore:
        """Create simplified match scoring."""
        return MatchScore(
            overall_score=0.7,  # Default moderate score
            skills_score=0.7,
            education_score=0.7,
            experience_score=0.7,
            projects_score=0.7,
            breakdown={
                "technical_skills": 0.7,
                "soft_skills": 0.8,
                "education": 0.6,
                "experience": 0.7,
                "projects": 0.7
            },
            confidence_level=0.3,
            scoring_notes=["Simplified scoring due to service limitations"]
        )
    
    async def _template_based_recommendations(self, context: ErrorContext) -> List[Recommendation]:
        """Generate template-based recommendations."""
        return [
            Recommendation(
                category="skills",
                priority=1,
                action="add",
                description="Consider adding more specific technical skills relevant to the job",
                specific_text="Add relevant programming languages and frameworks",
                impact_score=0.6,
                reasoning="Technical skills are important for most positions"
            ),
            Recommendation(
                category="experience",
                priority=2,
                action="emphasize",
                description="Highlight achievements and quantifiable results in your experience",
                specific_text="Include metrics and specific accomplishments",
                impact_score=0.5,
                reasoning="Quantified achievements demonstrate impact"
            )
        ]
    
    async def _simplified_export_generation(self, context: ErrorContext) -> bytes:
        """Generate simplified export when full export fails."""
        # This would create a basic text-based resume
        # For now, return empty bytes as placeholder
        return b"Basic resume export - full formatting unavailable"
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring."""
        stats = {
            "total_errors": sum(info["count"] for info in self._error_counts.values()),
            "error_types": {},
            "circuit_breakers": list(self._circuit_breakers.keys()),
            "recent_errors": 0
        }
        
        cutoff_time = datetime.now() - timedelta(hours=1)
        
        for error_key, info in self._error_counts.items():
            operation, error_type = error_key.split(":", 1)
            
            if error_type not in stats["error_types"]:
                stats["error_types"][error_type] = {
                    "count": 0,
                    "operations": []
                }
            
            stats["error_types"][error_type]["count"] += info["count"]
            stats["error_types"][error_type]["operations"].append(operation)
            
            # Count recent errors
            recent_count = len([ts for ts in info["recent_errors"] if ts > cutoff_time])
            stats["recent_errors"] += recent_count
        
        return stats
    
    def reset_error_tracking(self):
        """Reset error tracking (useful for testing)."""
        self._error_counts.clear()
        self._circuit_breakers.clear()


# Global error handler instance
_error_handler = None


def get_error_handler() -> ErrorHandlingService:
    """Get or create the global error handler instance."""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandlingService()
    return _error_handler


def with_error_handling(
    operation: str,
    fallback_strategy: Optional[FallbackStrategy] = None,
    max_retries: int = 3,
    retry_delay: float = 1.0
):
    """
    Decorator for adding comprehensive error handling to async functions.
    
    Args:
        operation: Name of the operation for error tracking
        fallback_strategy: Fallback strategy to use on error
        max_retries: Maximum number of retry attempts
        retry_delay: Delay between retries in seconds
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            error_handler = get_error_handler()
            context = ErrorContext(
                operation=operation,
                user_session_id=kwargs.get("session_id"),
                request_id=kwargs.get("request_id"),
                additional_data=kwargs.get("context_data", {})
            )
            
            last_error = None
            
            for attempt in range(max_retries + 1):
                try:
                    # Check circuit breaker
                    if error_handler.is_circuit_breaker_open(operation):
                        raise Exception(f"Circuit breaker open for operation: {operation}")
                    
                    context.retry_count = attempt
                    return await func(*args, **kwargs)
                    
                except Exception as e:
                    last_error = e
                    
                    if attempt == max_retries:
                        # Final attempt failed, handle error
                        error_response = await error_handler.handle_error(
                            e, context, fallback_strategy
                        )
                        
                        # If fallback was successful, return the fallback result
                        if "fallback_result" in error_response:
                            return error_response["fallback_result"]
                        
                        # Otherwise, raise the original error with context
                        raise e
                    
                    # Wait before retry
                    if attempt < max_retries:
                        await asyncio.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
            
            # This should never be reached, but just in case
            raise last_error
        
        return wrapper
    return decorator