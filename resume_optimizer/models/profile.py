"""Profile-related data models."""

import uuid
from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, EmailStr


class Education(BaseModel):
    """Educational background information."""
    
    degree: str = Field(..., min_length=1, description="Degree name")
    institution: str = Field(..., min_length=1, description="Educational institution")
    graduation_year: int = Field(..., ge=1950, le=2030, description="Year of graduation")
    gpa: Optional[float] = Field(None, ge=0.0, le=4.0, description="GPA score")
    relevant_coursework: List[str] = Field(default_factory=list, description="Relevant courses")
    
    @field_validator("graduation_year")
    @classmethod
    def validate_graduation_year(cls, v):
        current_year = date.today().year
        if v > current_year + 10:
            raise ValueError("Graduation year cannot be more than 10 years in the future")
        return v


class WorkExperience(BaseModel):
    """Work experience information."""
    
    title: str = Field(..., min_length=1, description="Job title")
    company: str = Field(..., min_length=1, description="Company name")
    start_date: date = Field(..., description="Employment start date")
    end_date: Optional[date] = Field(None, description="Employment end date")
    description: str = Field(..., min_length=10, description="Job description")
    achievements: List[str] = Field(default_factory=list, description="Key achievements")
    technologies: List[str] = Field(default_factory=list, description="Technologies used")
    
    @field_validator("end_date")
    @classmethod
    def validate_end_date(cls, v, info):
        if v and info.data.get("start_date") and v < info.data["start_date"]:
            raise ValueError("End date cannot be before start date")
        return v


class Project(BaseModel):
    """Project information."""
    
    name: str = Field(..., min_length=1, description="Project name")
    description: str = Field(..., min_length=10, description="Project description")
    technologies: List[str] = Field(default_factory=list, description="Technologies used")
    url: Optional[str] = Field(None, description="Project URL")
    start_date: Optional[date] = Field(None, description="Project start date")
    end_date: Optional[date] = Field(None, description="Project end date")
    achievements: List[str] = Field(default_factory=list, description="Project achievements")
    
    @field_validator("end_date")
    @classmethod
    def validate_project_end_date(cls, v, info):
        if v and info.data.get("start_date") and info.data["start_date"] and v < info.data["start_date"]:
            raise ValueError("Project end date cannot be before start date")
        return v


class Skill(BaseModel):
    """Skill information."""
    
    name: str = Field(..., min_length=1, description="Skill name")
    category: str = Field(..., description="Skill category")
    proficiency: str = Field(..., description="Proficiency level")
    years_experience: Optional[int] = Field(None, ge=0, le=50, description="Years of experience")
    
    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        valid_categories = ["technical", "soft", "language", "certification"]
        if v.lower() not in valid_categories:
            raise ValueError(f"Category must be one of: {', '.join(valid_categories)}")
        return v.lower()
    
    @field_validator("proficiency")
    @classmethod
    def validate_proficiency(cls, v):
        valid_levels = ["beginner", "intermediate", "advanced", "expert"]
        if v.lower() not in valid_levels:
            raise ValueError(f"Proficiency must be one of: {', '.join(valid_levels)}")
        return v.lower()


class Award(BaseModel):
    """Award or recognition information."""
    
    name: str = Field(..., min_length=1, description="Award name")
    issuer: str = Field(..., min_length=1, description="Award issuer")
    date_received: date = Field(..., description="Date award was received")
    description: Optional[str] = Field(None, description="Award description")


class ProfileData(BaseModel):
    """Complete user profile data for resume generation."""
    
    # Personal Information
    name: str = Field(..., min_length=1, description="Full name")
    email: EmailStr = Field(..., description="Email address")
    phone: str = Field(..., min_length=10, description="Phone number")
    location: str = Field(..., min_length=1, description="Location")
    
    # Professional Information
    education: List[Education] = Field(default_factory=list, description="Educational background")
    experience: List[WorkExperience] = Field(default_factory=list, description="Work experience")
    projects: List[Project] = Field(default_factory=list, description="Projects")
    skills: List[Skill] = Field(default_factory=list, description="Skills")
    hobbies: List[str] = Field(default_factory=list, description="Hobbies and interests")
    awards: List[Award] = Field(default_factory=list, description="Awards and recognitions")
    
    # Optional fields
    summary: Optional[str] = Field(None, description="Professional summary")
    linkedin_url: Optional[str] = Field(None, description="LinkedIn profile URL")
    github_url: Optional[str] = Field(None, description="GitHub profile URL")
    portfolio_url: Optional[str] = Field(None, description="Portfolio website URL")
    
    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        # Remove all non-digit characters for validation
        digits_only = ''.join(filter(str.isdigit, v))
        if len(digits_only) < 10:
            raise ValueError("Phone number must contain at least 10 digits")
        return v


class Profile(BaseModel):
    """Profile with metadata for session management."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier")
    session_id: str = Field(..., description="Session identifier")
    profile_data: ProfileData = Field(..., description="User profile data")
    created_at: date = Field(default_factory=date.today, description="Profile creation date")
    updated_at: date = Field(default_factory=date.today, description="Last update date")
    
    def update_timestamp(self):
        """Update the last modified timestamp."""
        self.updated_at = date.today()