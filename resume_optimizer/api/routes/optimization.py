"""Optimization and scoring API routes."""

import logging
from typing import List

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, ValidationError as PydanticValidationError

from ...models.profile import Profile
from ...models.analysis import IdealCandidate
from ...models.optimization import MatchScore, Recommendation, Comparison, OptimizedProfile
from ...services.optimization import OptimizationService
from ...services.profile import ProfileService
from ...services.performance_coordinator import get_performance_coordinator
from ...services.progress_tracker import get_progress_manager
from ..exceptions import ValidationError, ServiceError, SessionError
from ..dependencies import get_optimization_service, get_profile_service, get_session_id


logger = logging.getLogger(__name__)
router = APIRouter()


class OptimizationRequest(BaseModel):
    """Request model for profile optimization."""
    ideal_candidate: IdealCandidate


@router.post("/compare", response_model=Comparison)
async def compare_profile_to_ideal(
    request_data: OptimizationRequest,
    session_id: str = Depends(get_session_id),
    optimization_service: OptimizationService = Depends(get_optimization_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Compare user profile against ideal candidate profile.
    
    Args:
        request_data: Optimization request with ideal candidate
        session_id: Session identifier
        optimization_service: Optimization service instance
        profile_service: Profile service instance
    
    Returns:
        Detailed comparison analysis between profile and ideal candidate
    
    Raises:
        SessionError: If no profile exists for session
        ValidationError: If request data is invalid
        ServiceError: If comparison fails
    """
    try:
        logger.info(f"Comparing profile to ideal candidate for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Perform comparison
        comparison = await optimization_service.compare_profile_to_ideal(
            profile, request_data.ideal_candidate
        )
        
        logger.info("Profile comparison completed successfully")
        return comparison
        
    except SessionError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Request validation error: {e}")
        raise ValidationError(f"Invalid request data: {e}")
    except Exception as e:
        logger.error(f"Profile comparison error: {e}")
        raise ServiceError(f"Failed to compare profile: {e}")


@router.post("/score", response_model=MatchScore)
async def calculate_match_score(
    request_data: OptimizationRequest,
    session_id: str = Depends(get_session_id),
    optimization_service: OptimizationService = Depends(get_optimization_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Calculate match score between user profile and ideal candidate.
    
    Args:
        request_data: Optimization request with ideal candidate
        session_id: Session identifier
        optimization_service: Optimization service instance
        profile_service: Profile service instance
    
    Returns:
        Match score with category breakdowns
    
    Raises:
        SessionError: If no profile exists for session
        ValidationError: If request data is invalid
        ServiceError: If scoring fails
    """
    try:
        logger.info(f"Calculating match score for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Compare profiles first
        comparison = await optimization_service.compare_profile_to_ideal(
            profile, request_data.ideal_candidate
        )
        
        # Calculate match score
        match_score = await optimization_service.calculate_match_score(comparison)
        
        logger.info(f"Match score calculated: {match_score.overall_score:.2f}")
        return match_score
        
    except SessionError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Request validation error: {e}")
        raise ValidationError(f"Invalid request data: {e}")
    except Exception as e:
        logger.error(f"Match score calculation error: {e}")
        raise ServiceError(f"Failed to calculate match score: {e}")


@router.post("/recommendations", response_model=List[Recommendation])
async def generate_recommendations(
    request_data: OptimizationRequest,
    session_id: str = Depends(get_session_id),
    optimization_service: OptimizationService = Depends(get_optimization_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Generate optimization recommendations for user profile.
    
    Args:
        request_data: Optimization request with ideal candidate
        session_id: Session identifier
        optimization_service: Optimization service instance
        profile_service: Profile service instance
    
    Returns:
        List of prioritized recommendations (top 5 most impactful)
    
    Raises:
        SessionError: If no profile exists for session
        ValidationError: If request data is invalid
        ServiceError: If recommendation generation fails
    """
    try:
        logger.info(f"Generating recommendations for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Compare profiles first
        comparison = await optimization_service.compare_profile_to_ideal(
            profile, request_data.ideal_candidate
        )
        
        # Generate recommendations
        recommendations = await optimization_service.generate_recommendations(comparison)
        
        logger.info(f"Generated {len(recommendations)} recommendations")
        return recommendations
        
    except SessionError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Request validation error: {e}")
        raise ValidationError(f"Invalid request data: {e}")
    except Exception as e:
        logger.error(f"Recommendation generation error: {e}")
        raise ServiceError(f"Failed to generate recommendations: {e}")


@router.post("/optimize", response_model=OptimizedProfile)
async def optimize_profile(
    request_data: OptimizationRequest,
    session_id: str = Depends(get_session_id),
    optimization_service: OptimizationService = Depends(get_optimization_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Generate optimized profile based on ideal candidate analysis.
    
    Args:
        request_data: Optimization request with ideal candidate
        session_id: Session identifier
        optimization_service: Optimization service instance
        profile_service: Profile service instance
    
    Returns:
        Optimized profile with applied recommendations
    
    Raises:
        SessionError: If no profile exists for session
        ValidationError: If request data is invalid
        ServiceError: If optimization fails
    """
    try:
        logger.info(f"Optimizing profile for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Use performance coordinator for optimized workflow
        performance_coordinator = get_performance_coordinator()
        progress_manager = get_progress_manager()
        
        # Create progress tracker for this optimization
        tracker_id = await progress_manager.create_tracker(
            "Profile Optimization", 
            ["Compare Profile", "Generate Recommendations", "Apply Optimizations"]
        )
        await progress_manager.start_tracker(tracker_id)
        
        try:
            # Step 1: Compare with progress tracking
            await progress_manager.start_step(tracker_id, 0)
            comparison = await optimization_service.compare_profile_to_ideal(
                profile, request_data.ideal_candidate, tracker_id
            )
            await progress_manager.complete_step(tracker_id, 0)
            
            # Step 2: Generate recommendations with progress tracking
            await progress_manager.start_step(tracker_id, 1)
            recommendations = await optimization_service.generate_recommendations(
                comparison, profile, request_data.ideal_candidate
            )
            await progress_manager.complete_step(tracker_id, 1)
            
            # Step 3: Apply optimizations with progress tracking
            await progress_manager.start_step(tracker_id, 2)
            optimized_profile = await optimization_service.apply_optimizations(
                profile, recommendations
            )
            await progress_manager.complete_step(tracker_id, 2)
            
            logger.info("Profile optimization completed successfully")
            return optimized_profile
            
        except Exception as e:
            # Mark current step as failed
            current_tracker = await progress_manager.get_tracker(tracker_id)
            if current_tracker and current_tracker.current_step:
                step_index = next(
                    (i for i, step in enumerate(current_tracker.steps) if step.is_active),
                    0
                )
                await progress_manager.fail_step(tracker_id, step_index, str(e))
            raise
        
    except SessionError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Request validation error: {e}")
        raise ValidationError(f"Invalid request data: {e}")
    except Exception as e:
        logger.error(f"Profile optimization error: {e}")
        raise ServiceError(f"Failed to optimize profile: {e}")


@router.get("/status")
async def get_optimization_status(
    session_id: str = Depends(get_session_id),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Get optimization status for the current session.
    
    Args:
        session_id: Session identifier
        profile_service: Profile service instance
    
    Returns:
        Optimization status information
    
    Raises:
        ServiceError: If status retrieval fails
    """
    try:
        logger.info(f"Getting optimization status for session {session_id}")
        
        # Check if profile exists
        profile = await profile_service.get_profile(session_id)
        has_profile = profile is not None
        
        # Get performance status
        performance_coordinator = get_performance_coordinator()
        performance_status = await performance_coordinator.get_performance_status()
        
        return {
            "session_id": session_id,
            "has_profile": has_profile,
            "profile_id": profile.id if profile else None,
            "ready_for_optimization": has_profile,
            "performance_status": performance_status,
            "timestamp": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        logger.error(f"Status retrieval error: {e}")
        raise ServiceError(f"Failed to get optimization status: {e}")


@router.get("/performance")
async def get_performance_metrics():
    """Get current performance metrics and optimization status.
    
    Returns:
        Performance metrics including cache hit ratios, response times, etc.
    """
    try:
        performance_coordinator = get_performance_coordinator()
        performance_status = await performance_coordinator.get_performance_status()
        
        return {
            "performance_metrics": performance_status,
            "optimization_features": {
                "caching": "enabled",
                "connection_pooling": "enabled", 
                "progress_tracking": "enabled",
                "parallel_processing": "enabled"
            },
            "target_completion_time": "300 seconds (5 minutes)",
            "current_performance_grade": performance_status.get("optimization_level", "unknown")
        }
        
    except Exception as e:
        logger.error(f"Performance metrics retrieval error: {e}")
        raise ServiceError(f"Failed to get performance metrics: {e}")