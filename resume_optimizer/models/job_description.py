"""Job description related data models."""

import uuid
from datetime import datetime
from typing import List, Optional, Dict
from pydantic import BaseModel, Field, field_validator, HttpUrl


class ParsedSections(BaseModel):
    """Parsed sections from a job description."""
    
    title: Optional[str] = Field(None, description="Job title")
    company: Optional[str] = Field(None, description="Company name")
    location: Optional[str] = Field(None, description="Job location")
    requirements: List[str] = Field(default_factory=list, description="Job requirements")
    responsibilities: List[str] = Field(default_factory=list, description="Job responsibilities")
    qualifications: List[str] = Field(default_factory=list, description="Required qualifications")
    preferred_qualifications: List[str] = Field(default_factory=list, description="Preferred qualifications")
    benefits: List[str] = Field(default_factory=list, description="Job benefits")
    salary_range: Optional[str] = Field(None, description="Salary information")
    employment_type: Optional[str] = Field(None, description="Employment type (full-time, part-time, etc.)")
    experience_level: Optional[str] = Field(None, description="Required experience level")
    
    @field_validator("employment_type")
    @classmethod
    def validate_employment_type(cls, v):
        if v:
            valid_types = ["full-time", "part-time", "contract", "temporary", "internship", "freelance"]
            if v.lower() not in valid_types:
                # Don't raise error, just normalize common variations
                type_mapping = {
                    "full time": "full-time",
                    "part time": "part-time",
                    "ft": "full-time",
                    "pt": "part-time"
                }
                return type_mapping.get(v.lower(), v.lower())
            return v.lower()
        return v


class ParsedJobDescription(BaseModel):
    """Structured representation of a parsed job description."""
    
    raw_text: str = Field(..., min_length=50, description="Original job description text")
    cleaned_text: str = Field(..., min_length=50, description="Cleaned and normalized text")
    sections: ParsedSections = Field(..., description="Parsed sections")
    keywords: List[str] = Field(default_factory=list, description="Extracted keywords")
    required_skills: List[str] = Field(default_factory=list, description="Required skills")
    preferred_skills: List[str] = Field(default_factory=list, description="Preferred skills")
    
    @field_validator("cleaned_text")
    @classmethod
    def validate_cleaned_text(cls, v, info):
        if info.data.get("raw_text") and len(v) > len(info.data["raw_text"]) * 1.5:
            raise ValueError("Cleaned text should not be significantly longer than raw text")
        return v


class JobDescription(BaseModel):
    """Complete job description with metadata."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier")
    title: str = Field(..., min_length=1, description="Job title")
    company: str = Field(..., min_length=1, description="Company name")
    raw_text: str = Field(..., min_length=50, description="Original job description text")
    extracted_text: str = Field(..., min_length=50, description="Extracted and cleaned text")
    source_url: Optional[HttpUrl] = Field(None, description="Source URL if extracted from web")
    parsed_sections: ParsedSections = Field(..., description="Parsed job description sections")
    
    # Metadata
    extraction_method: str = Field(default="manual", description="How the JD was obtained")
    extraction_success: bool = Field(default=True, description="Whether extraction was successful")
    processing_notes: List[str] = Field(default_factory=list, description="Processing notes and warnings")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="Creation timestamp")
    
    @field_validator("extraction_method")
    @classmethod
    def validate_extraction_method(cls, v):
        valid_methods = ["manual", "url_scraping", "file_upload", "api"]
        if v not in valid_methods:
            raise ValueError(f"Extraction method must be one of: {', '.join(valid_methods)}")
        return v
    
    @field_validator("extracted_text")
    @classmethod
    def validate_extracted_text(cls, v, info):
        if info.data.get("raw_text"):
            # Extracted text should be reasonably similar in length to raw text
            raw_len = len(info.data["raw_text"])
            extracted_len = len(v)
            
            if extracted_len < raw_len * 0.3:
                raise ValueError("Extracted text seems too short compared to raw text")
            elif extracted_len > raw_len * 2:
                raise ValueError("Extracted text seems too long compared to raw text")
        
        return v
    
    def add_processing_note(self, note: str):
        """Add a processing note to the job description."""
        if note not in self.processing_notes:
            self.processing_notes.append(note)
    
    @property
    def has_warnings(self) -> bool:
        """Check if there are any processing warnings."""
        return len(self.processing_notes) > 0 or not self.extraction_success