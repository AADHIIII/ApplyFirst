"""Profile management API routes."""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import ValidationError as PydanticValidationError

from ...models.profile import ProfileData, Profile
from pydantic import BaseModel
from ...services.profile import ProfileService
from ..exceptions import ValidationError, ServiceError, SessionError
from ..dependencies import get_profile_service, get_session_id


logger = logging.getLogger(__name__)
router = APIRouter()


class ProfileResponse(ProfileData):
    """Profile response model with metadata."""
    id: str
    session_id: str
    created_at: str
    updated_at: str


@router.post("/", response_model=ProfileResponse)
async def create_profile(
    profile_data: ProfileData,
    session_id: str = Depends(get_session_id),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Create a new user profile.
    
    Args:
        profile_data: The profile data to create
        session_id: Session identifier
        profile_service: Profile service instance
    
    Returns:
        Created profile with generated ID and metadata
    
    Raises:
        ValidationError: If profile data is invalid
        ServiceError: If profile creation fails
    """
    try:
        logger.info(f"Creating profile for session {session_id}")
        profile = await profile_service.create_profile(profile_data, session_id)
        logger.info(f"Profile created successfully: {profile.id}")
        
        # Create flattened response
        response = ProfileResponse(
            id=profile.id,
            session_id=profile.session_id,
            created_at=profile.created_at.isoformat(),
            updated_at=profile.updated_at.isoformat(),
            **profile.profile_data.model_dump()
        )
        return response
        
    except PydanticValidationError as e:
        logger.error(f"Profile validation error: {e}")
        raise ValidationError(f"Invalid profile data: {e}")
    except Exception as e:
        logger.error(f"Profile creation error: {e}")
        raise ServiceError(f"Failed to create profile: {e}")


@router.get("/", response_model=Optional[ProfileResponse])
async def get_profile(
    session_id: str = Depends(get_session_id),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Get the current user profile for the session.
    
    Args:
        session_id: Session identifier
        profile_service: Profile service instance
    
    Returns:
        User profile if exists, None otherwise
    
    Raises:
        SessionError: If session is invalid
        ServiceError: If profile retrieval fails
    """
    try:
        logger.info(f"Retrieving profile for session {session_id}")
        profile = await profile_service.get_profile(session_id)
        
        if profile:
            logger.info(f"Profile found: {profile.id}")
            # Create flattened response
            response = ProfileResponse(
                id=profile.id,
                session_id=profile.session_id,
                created_at=profile.created_at.isoformat(),
                updated_at=profile.updated_at.isoformat(),
                **profile.profile_data.model_dump()
            )
            return response
        else:
            logger.info("No profile found for session")
            return None
        
    except Exception as e:
        logger.error(f"Profile retrieval error: {e}")
        raise ServiceError(f"Failed to retrieve profile: {e}")


@router.put("/", response_model=ProfileResponse)
async def update_profile(
    profile_data: ProfileData,
    session_id: str = Depends(get_session_id),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Update the current user profile.
    
    Args:
        profile_data: Updated profile data
        session_id: Session identifier
        profile_service: Profile service instance
    
    Returns:
        Updated profile
    
    Raises:
        ValidationError: If profile data is invalid
        SessionError: If no profile exists for session
        ServiceError: If profile update fails
    """
    try:
        logger.info(f"Updating profile for session {session_id}")
        
        # Check if profile exists
        existing_profile = await profile_service.get_profile(session_id)
        if not existing_profile:
            raise SessionError("No profile found for session")
        
        # Update profile
        updated_profile = await profile_service.update_profile(session_id, profile_data.model_dump())
        logger.info(f"Profile updated successfully: {updated_profile.id}")
        
        # Create flattened response
        response = ProfileResponse(
            id=updated_profile.id,
            session_id=updated_profile.session_id,
            created_at=updated_profile.created_at.isoformat(),
            updated_at=updated_profile.updated_at.isoformat(),
            **updated_profile.profile_data.model_dump()
        )
        return response
        
    except PydanticValidationError as e:
        logger.error(f"Profile validation error: {e}")
        raise ValidationError(f"Invalid profile data: {e}")
    except SessionError:
        raise
    except Exception as e:
        logger.error(f"Profile update error: {e}")
        raise ServiceError(f"Failed to update profile: {e}")


@router.delete("/")
async def delete_profile(
    session_id: str = Depends(get_session_id),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Delete the current user profile.
    
    Args:
        session_id: Session identifier
        profile_service: Profile service instance
    
    Returns:
        Success message
    
    Raises:
        SessionError: If no profile exists for session
        ServiceError: If profile deletion fails
    """
    try:
        logger.info(f"Deleting profile for session {session_id}")
        
        # Check if profile exists
        existing_profile = await profile_service.get_profile(session_id)
        if not existing_profile:
            raise SessionError("No profile found for session")
        
        # Delete profile
        await profile_service.delete_profile(session_id)
        logger.info("Profile deleted successfully")
        
        return {"message": "Profile deleted successfully"}
        
    except SessionError:
        raise
    except Exception as e:
        logger.error(f"Profile deletion error: {e}")
        raise ServiceError(f"Failed to delete profile: {e}")


@router.get("/resume-template")
async def get_resume_template(
    session_id: str = Depends(get_session_id),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Get the generated resume template for the current profile.
    
    Args:
        session_id: Session identifier
        profile_service: Profile service instance
    
    Returns:
        Resume template data
    
    Raises:
        SessionError: If no profile exists for session
        ServiceError: If template generation fails
    """
    try:
        logger.info(f"Generating resume template for session {session_id}")
        
        # Get profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Generate template
        template = await profile_service.generate_base_resume(profile)
        logger.info("Resume template generated successfully")
        
        return template
        
    except SessionError:
        raise
    except Exception as e:
        logger.error(f"Template generation error: {e}")
        raise ServiceError(f"Failed to generate resume template: {e}")