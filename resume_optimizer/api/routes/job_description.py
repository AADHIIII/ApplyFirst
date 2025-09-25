"""Job description processing API routes."""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, HttpUrl, ValidationError as PydanticValidationError

from ...models.job_description import JobDescription, ParsedJobDescription
from ...models.analysis import IdealCandidate
from ...services.job_description import JobDescriptionService
from ...services.analysis import AnalysisService
from ..exceptions import ValidationError, ServiceError, WebScrapingError, GeminiAPIError
from ..dependencies import get_job_description_service, get_analysis_service, get_session_id


logger = logging.getLogger(__name__)
router = APIRouter()


class JobDescriptionTextInput(BaseModel):
    """Input model for text-based job description."""
    text: str
    title: Optional[str] = ""
    company: Optional[str] = ""


class JobDescriptionURLInput(BaseModel):
    """Input model for URL-based job description."""
    url: HttpUrl
    title: Optional[str] = ""
    company: Optional[str] = ""


@router.post("/text", response_model=JobDescription)
async def process_text_job_description(
    input_data: JobDescriptionTextInput,
    session_id: str = Depends(get_session_id),
    jd_service: JobDescriptionService = Depends(get_job_description_service)
):
    """Process job description from raw text input.
    
    Args:
        input_data: Job description text and metadata
        session_id: Session identifier
        jd_service: Job description service instance
    
    Returns:
        Processed job description with parsed sections
    
    Raises:
        ValidationError: If input data is invalid
        ServiceError: If processing fails
    """
    try:
        logger.info(f"Processing text job description for session {session_id}")
        
        if not input_data.text.strip():
            raise ValidationError("Job description text cannot be empty")
        
        job_description = await jd_service.process_text_input(
            text=input_data.text,
            title=input_data.title or "",
            company=input_data.company or ""
        )
        
        logger.info(f"Job description processed successfully: {job_description.id}")
        return job_description
        
    except ValidationError:
        raise
    except PydanticValidationError as e:
        logger.error(f"Input validation error: {e}")
        raise ValidationError(f"Invalid input data: {e}")
    except Exception as e:
        logger.error(f"Job description processing error: {e}")
        raise ServiceError(f"Failed to process job description: {e}")


@router.post("/url", response_model=JobDescription)
async def process_url_job_description(
    input_data: JobDescriptionURLInput,
    session_id: str = Depends(get_session_id),
    jd_service: JobDescriptionService = Depends(get_job_description_service)
):
    """Process job description from URL input.
    
    Args:
        input_data: Job description URL and metadata
        session_id: Session identifier
        jd_service: Job description service instance
    
    Returns:
        Processed job description with extracted and parsed content
    
    Raises:
        ValidationError: If input data is invalid
        WebScrapingError: If URL extraction fails
        ServiceError: If processing fails
    """
    try:
        logger.info(f"Processing URL job description for session {session_id}: {input_data.url}")
        
        job_description = await jd_service.process_url_input(
            url=str(input_data.url),
            title=input_data.title or "",
            company=input_data.company or ""
        )
        
        logger.info(f"Job description processed successfully: {job_description.id}")
        return job_description
        
    except PydanticValidationError as e:
        logger.error(f"Input validation error: {e}")
        raise ValidationError(f"Invalid input data: {e}")
    except Exception as e:
        logger.error(f"URL job description processing error: {e}")
        # Check if it's a web scraping specific error
        if "extraction" in str(e).lower() or "url" in str(e).lower():
            raise WebScrapingError(f"Failed to extract job description from URL: {e}")
        raise ServiceError(f"Failed to process job description: {e}")


@router.post("/analyze", response_model=IdealCandidate)
async def analyze_job_description(
    job_description: JobDescription,
    session_id: str = Depends(get_session_id),
    analysis_service: AnalysisService = Depends(get_analysis_service)
):
    """Analyze job description to generate ideal candidate profile.
    
    Args:
        job_description: Job description to analyze
        session_id: Session identifier
        analysis_service: Analysis service instance
    
    Returns:
        Ideal candidate profile based on job description analysis
    
    Raises:
        ValidationError: If job description is invalid
        GeminiAPIError: If AI analysis fails
        ServiceError: If analysis fails
    """
    try:
        logger.info(f"Analyzing job description for session {session_id}: {job_description.id}")
        
        if not job_description.extracted_text.strip():
            raise ValidationError("Job description text is empty or invalid")
        
        ideal_candidate = await analysis_service.analyze_job_description(job_description)
        
        logger.info(f"Job description analysis completed successfully")
        return ideal_candidate
        
    except PydanticValidationError as e:
        logger.error(f"Job description validation error: {e}")
        raise ValidationError(f"Invalid job description: {e}")
    except Exception as e:
        logger.error(f"Job description analysis error: {e}")
        # Check if it's a Gemini API specific error
        if "gemini" in str(e).lower() or "api" in str(e).lower():
            raise GeminiAPIError(f"AI analysis failed: {e}")
        raise ServiceError(f"Failed to analyze job description: {e}")


@router.get("/extract-preview")
async def preview_url_extraction(
    url: HttpUrl,
    session_id: str = Depends(get_session_id),
    jd_service: JobDescriptionService = Depends(get_job_description_service)
):
    """Preview job description extraction from URL without full processing.
    
    Args:
        url: URL to extract from
        session_id: Session identifier
        jd_service: Job description service instance
    
    Returns:
        Preview of extracted content
    
    Raises:
        ValidationError: If URL is invalid
        WebScrapingError: If extraction fails
        ServiceError: If preview generation fails
    """
    try:
        logger.info(f"Previewing URL extraction for session {session_id}: {url}")
        
        extracted_text = await jd_service.extract_from_url(str(url))
        
        # Return preview (first 500 characters)
        preview_text = extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text
        
        return {
            "url": str(url),
            "preview": preview_text,
            "full_length": len(extracted_text),
            "success": True
        }
        
    except Exception as e:
        logger.error(f"URL extraction preview error: {e}")
        raise WebScrapingError(f"Failed to extract content from URL: {e}")