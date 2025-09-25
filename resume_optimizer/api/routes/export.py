"""Export and sharing API routes."""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, ValidationError as PydanticValidationError
import io

from ...models.optimization import OptimizedProfile
from ...models.profile import Profile
from ...services.export import ExportService
from ...services.profile import ProfileService
from ..exceptions import ValidationError, ServiceError, SessionError, ExportError
from ..dependencies import get_export_service, get_profile_service, get_session_id


logger = logging.getLogger(__name__)
router = APIRouter()


class ShareRequest(BaseModel):
    """Request model for sharing resume."""
    recipient_email: EmailStr
    message: Optional[str] = None


class ShareLinkRequest(BaseModel):
    """Request model for generating shareable link."""
    expires_hours: Optional[int] = 24


@router.get("/pdf")
async def export_pdf(
    session_id: str = Depends(get_session_id),
    export_service: ExportService = Depends(get_export_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Export current profile as PDF resume.
    
    Args:
        session_id: Session identifier
        export_service: Export service instance
        profile_service: Profile service instance
    
    Returns:
        PDF file as streaming response
    
    Raises:
        SessionError: If no profile exists for session
        ExportError: If PDF generation fails
        ServiceError: If export fails
    """
    try:
        logger.info(f"Exporting PDF for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Generate PDF - create basic optimized profile structure for export
        from resume_optimizer.models.optimization import OptimizedProfile, MatchScore
        from datetime import datetime
        
        # Create basic match score for export
        basic_match_score = MatchScore(
            overall_score=75.0,
            skills_score=75.0,
            experience_score=75.0,
            education_score=75.0,
            projects_score=75.0,
            points_earned=75.0,
            breakdown={"skills": 75.0, "experience": 75.0, "education": 75.0}
        )
        
        basic_optimized = OptimizedProfile(
            original_profile=profile.profile_data,
            optimized_profile=profile.profile_data,
            applied_recommendations=[],
            match_score_before=basic_match_score,
            match_score_after=basic_match_score,
            optimization_timestamp=datetime.now().isoformat()
        )
        pdf_bytes = await export_service.generate_pdf(basic_optimized, template)
        
        # Create streaming response
        pdf_stream = io.BytesIO(pdf_bytes)
        
        logger.info("PDF export completed successfully")
        
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=resume_{session_id[:8]}.pdf"
            }
        )
        
    except SessionError:
        raise
    except Exception as e:
        logger.error(f"PDF export error: {e}")
        raise ExportError(f"Failed to export PDF: {e}")


@router.get("/pdf/optimized")
async def export_optimized_pdf(
    optimized_profile: OptimizedProfile,
    session_id: str = Depends(get_session_id),
    export_service: ExportService = Depends(get_export_service)
):
    """Export optimized profile as PDF resume.
    
    Args:
        optimized_profile: Optimized profile data
        session_id: Session identifier
        export_service: Export service instance
    
    Returns:
        PDF file as streaming response
    
    Raises:
        ValidationError: If optimized profile is invalid
        ExportError: If PDF generation fails
        ServiceError: If export fails
    """
    try:
        logger.info(f"Exporting optimized PDF for session {session_id}")
        
        # Generate PDF from optimized profile
        pdf_bytes = await export_service.generate_pdf(optimized_profile)
        
        logger.info("Optimized PDF export completed successfully")
        
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=resume_optimized_{session_id[:8]}.pdf"
            }
        )
        
    except PydanticValidationError as e:
        logger.error(f"Optimized profile validation error: {e}")
        raise ValidationError(f"Invalid optimized profile: {e}")
    except Exception as e:
        logger.error(f"Optimized PDF export error: {e}")
        raise ExportError(f"Failed to export optimized PDF: {e}")


@router.get("/json")
async def export_json(
    session_id: str = Depends(get_session_id),
    export_service: ExportService = Depends(get_export_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Export current profile as JSON data.
    
    Args:
        session_id: Session identifier
        export_service: Export service instance
        profile_service: Profile service instance
    
    Returns:
        JSON representation of the profile
    
    Raises:
        SessionError: If no profile exists for session
        ExportError: If JSON generation fails
        ServiceError: If export fails
    """
    try:
        logger.info(f"Exporting JSON for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Generate JSON
        json_data = await export_service.generate_json(profile)
        
        logger.info("JSON export completed successfully")
        return json_data
        
    except SessionError:
        raise
    except Exception as e:
        logger.error(f"JSON export error: {e}")
        raise ExportError(f"Failed to export JSON: {e}")


@router.post("/share")
async def share_resume(
    share_request: ShareRequest,
    session_id: str = Depends(get_session_id),
    export_service: ExportService = Depends(get_export_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Share resume via email.
    
    Args:
        share_request: Share request with recipient email
        session_id: Session identifier
        export_service: Export service instance
        profile_service: Profile service instance
    
    Returns:
        Success message with sharing details
    
    Raises:
        SessionError: If no profile exists for session
        ValidationError: If share request is invalid
        ExportError: If sharing fails
        ServiceError: If email sending fails
    """
    try:
        logger.info(f"Sharing resume for session {session_id} to {share_request.recipient_email}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Generate PDF
        pdf_bytes = await export_service.generate_pdf(profile)
        
        # Send email
        success = await export_service.send_email(
            pdf_bytes, 
            str(share_request.recipient_email),
            share_request.message
        )
        
        if not success:
            raise ExportError("Failed to send email")
        
        logger.info("Resume shared successfully")
        
        return {
            "message": "Resume shared successfully",
            "recipient": str(share_request.recipient_email),
            "timestamp": "2024-01-01T00:00:00Z"
        }
        
    except SessionError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Share request validation error: {e}")
        raise ValidationError(f"Invalid share request: {e}")
    except Exception as e:
        logger.error(f"Resume sharing error: {e}")
        raise ExportError(f"Failed to share resume: {e}")


@router.post("/share-link")
async def create_share_link(
    share_link_request: ShareLinkRequest,
    session_id: str = Depends(get_session_id),
    export_service: ExportService = Depends(get_export_service),
    profile_service: ProfileService = Depends(get_profile_service)
):
    """Create shareable link for resume.
    
    Args:
        share_link_request: Share link request with expiration
        session_id: Session identifier
        export_service: Export service instance
        profile_service: Profile service instance
    
    Returns:
        Shareable link with expiration details
    
    Raises:
        SessionError: If no profile exists for session
        ValidationError: If share link request is invalid
        ExportError: If link generation fails
        ServiceError: If link creation fails
    """
    try:
        logger.info(f"Creating share link for session {session_id}")
        
        # Get user profile
        profile = await profile_service.get_profile(session_id)
        if not profile:
            raise SessionError("No profile found for session")
        
        # Generate JSON data for sharing
        resume_data = await export_service.generate_json(profile)
        
        # Create shareable link
        share_link = await export_service.create_shareable_link(
            resume_data, 
            share_link_request.expires_hours or 24
        )
        
        logger.info("Share link created successfully")
        
        return {
            "share_link": share_link,
            "expires_hours": share_link_request.expires_hours or 24,
            "created_at": "2024-01-01T00:00:00Z"
        }
        
    except SessionError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Share link request validation error: {e}")
        raise ValidationError(f"Invalid share link request: {e}")
    except Exception as e:
        logger.error(f"Share link creation error: {e}")
        raise ExportError(f"Failed to create share link: {e}")


@router.get("/templates")
async def get_available_templates():
    """Get list of available resume templates.
    
    Returns:
        List of available template names and descriptions
    """
    try:
        logger.info("Getting available resume templates")
        
        templates = [
            {
                "name": "professional",
                "display_name": "Professional",
                "description": "Clean, traditional layout suitable for corporate environments"
            },
            {
                "name": "modern",
                "display_name": "Modern",
                "description": "Contemporary design with subtle colors and modern typography"
            },
            {
                "name": "minimal",
                "display_name": "Minimal",
                "description": "Simple, clean layout focusing on content over design"
            }
        ]
        
        return {"templates": templates}
        
    except Exception as e:
        logger.error(f"Template listing error: {e}")
        raise ServiceError(f"Failed to get available templates: {e}")