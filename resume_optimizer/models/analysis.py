"""Analysis and ideal candidate data models."""

from typing import List, Optional, Dict
from pydantic import BaseModel, Field, field_validator


class SkillRequirement(BaseModel):
    """Required skill with proficiency level."""
    
    name: str = Field(..., min_length=1, description="Skill name")
    category: str = Field(..., description="Skill category")
    proficiency_level: str = Field(..., description="Required proficiency level")
    years_required: Optional[int] = Field(None, ge=0, le=20, description="Years of experience required")
    is_mandatory: bool = Field(default=True, description="Whether this skill is mandatory")
    alternatives: List[str] = Field(default_factory=list, description="Alternative skills that could substitute")
    
    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        valid_categories = ["technical", "soft", "language", "certification", "domain"]
        if v.lower() not in valid_categories:
            raise ValueError(f"Category must be one of: {', '.join(valid_categories)}")
        return v.lower()
    
    @field_validator("proficiency_level")
    @classmethod
    def validate_proficiency(cls, v):
        valid_levels = ["beginner", "intermediate", "advanced", "expert"]
        if v.lower() not in valid_levels:
            raise ValueError(f"Proficiency must be one of: {', '.join(valid_levels)}")
        return v.lower()


class EducationRequirement(BaseModel):
    """Educational requirement specification."""
    
    degree_level: str = Field(..., description="Required degree level")
    field_of_study: List[str] = Field(default_factory=list, description="Preferred fields of study")
    is_mandatory: bool = Field(default=True, description="Whether degree is mandatory")
    alternatives: List[str] = Field(default_factory=list, description="Alternative qualifications")
    preferred_institutions: List[str] = Field(default_factory=list, description="Preferred institutions")
    
    @field_validator("degree_level")
    @classmethod
    def validate_degree_level(cls, v):
        valid_levels = ["high_school", "associate", "bachelor", "master", "phd", "certification"]
        if v.lower() not in valid_levels:
            raise ValueError(f"Degree level must be one of: {', '.join(valid_levels)}")
        return v.lower()


class ExperienceRequirement(BaseModel):
    """Experience requirement specification."""
    
    min_years_total: int = Field(default=0, ge=0, le=30, description="Minimum total years of experience")
    min_years_relevant: int = Field(default=0, ge=0, le=30, description="Minimum relevant years of experience")
    industry_experience: List[str] = Field(default_factory=list, description="Preferred industry experience")
    role_types: List[str] = Field(default_factory=list, description="Relevant role types")
    company_sizes: List[str] = Field(default_factory=list, description="Preferred company sizes")
    leadership_required: bool = Field(default=False, description="Whether leadership experience is required")
    
    @field_validator("min_years_relevant")
    @classmethod
    def validate_relevant_years(cls, v, info):
        if info.data.get("min_years_total") and v > info.data["min_years_total"]:
            raise ValueError("Relevant years cannot exceed total years")
        return v


class ProjectType(BaseModel):
    """Ideal project type specification."""
    
    name: str = Field(..., min_length=1, description="Project type name")
    description: str = Field(..., min_length=10, description="Project description")
    technologies: List[str] = Field(default_factory=list, description="Relevant technologies")
    complexity_level: str = Field(..., description="Project complexity level")
    team_size: Optional[str] = Field(None, description="Ideal team size")
    duration: Optional[str] = Field(None, description="Typical project duration")
    outcomes: List[str] = Field(default_factory=list, description="Expected project outcomes")
    
    @field_validator("complexity_level")
    @classmethod
    def validate_complexity(cls, v):
        valid_levels = ["simple", "moderate", "complex", "enterprise"]
        if v.lower() not in valid_levels:
            raise ValueError(f"Complexity level must be one of: {', '.join(valid_levels)}")
        return v.lower()


class IdealCandidate(BaseModel):
    """Complete ideal candidate profile generated from job description analysis."""
    
    # Core Requirements
    required_skills: List[SkillRequirement] = Field(default_factory=list, description="Required skills")
    preferred_education: List[EducationRequirement] = Field(default_factory=list, description="Education requirements")
    experience_requirements: ExperienceRequirement = Field(..., description="Experience requirements")
    
    # Project and Work Style
    ideal_projects: List[ProjectType] = Field(default_factory=list, description="Ideal project types")
    work_environment: List[str] = Field(default_factory=list, description="Preferred work environment")
    
    # Soft Skills and Culture
    personality_traits: List[str] = Field(default_factory=list, description="Desired personality traits")
    cultural_fit_indicators: List[str] = Field(default_factory=list, description="Cultural fit indicators")
    communication_style: List[str] = Field(default_factory=list, description="Preferred communication style")
    
    # Performance Expectations
    quantified_outcomes: List[str] = Field(default_factory=list, description="Expected quantified outcomes")
    success_metrics: List[str] = Field(default_factory=list, description="Success measurement criteria")
    
    # Additional Context
    industry_context: Optional[str] = Field(None, description="Industry-specific context")
    role_progression: List[str] = Field(default_factory=list, description="Expected career progression")
    
    # Analysis Metadata
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Analysis confidence score")
    analysis_notes: List[str] = Field(default_factory=list, description="Analysis notes and assumptions")
    
    def add_analysis_note(self, note: str):
        """Add an analysis note."""
        if note not in self.analysis_notes:
            self.analysis_notes.append(note)
    
    @property
    def total_required_skills(self) -> int:
        """Get total number of required skills."""
        return len([skill for skill in self.required_skills if skill.is_mandatory])
    
    @property
    def total_preferred_skills(self) -> int:
        """Get total number of preferred skills."""
        return len([skill for skill in self.required_skills if not skill.is_mandatory])
    
    def get_skills_by_category(self, category: str) -> List[SkillRequirement]:
        """Get skills filtered by category."""
        return [skill for skill in self.required_skills if skill.category == category.lower()]