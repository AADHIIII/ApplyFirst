"""Optimization and scoring data models."""

from typing import List, Dict, Optional
from pydantic import BaseModel, Field, field_validator
from .profile import ProfileData
from .analysis import IdealCandidate


class MatchScore(BaseModel):
    """Detailed match score breakdown."""
    
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Overall match percentage")
    skills_score: float = Field(..., ge=0.0, le=100.0, description="Skills match score")
    education_score: float = Field(..., ge=0.0, le=100.0, description="Education match score")
    experience_score: float = Field(..., ge=0.0, le=100.0, description="Experience match score")
    projects_score: float = Field(..., ge=0.0, le=100.0, description="Projects match score")
    
    # Detailed breakdown
    breakdown: Dict[str, float] = Field(default_factory=dict, description="Detailed score breakdown")
    
    # Scoring metadata
    total_possible_points: int = Field(default=100, description="Total possible points")
    points_earned: float = Field(..., ge=0.0, description="Points earned")
    
    # Category weights used in calculation
    weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "skills": 0.4,
            "experience": 0.3,
            "education": 0.15,
            "projects": 0.15
        },
        description="Weights used for score calculation"
    )
    
    @field_validator("overall_score")
    @classmethod
    def validate_overall_score(cls, v, info):
        # Overall score should be reasonable based on component scores
        required_keys = ["skills_score", "education_score", "experience_score", "projects_score"]
        if all(key in info.data for key in required_keys):
            component_scores = [
                info.data["skills_score"],
                info.data["education_score"], 
                info.data["experience_score"],
                info.data["projects_score"]
            ]
            avg_score = sum(component_scores) / len(component_scores)
            
            # Allow some variance but overall should be in reasonable range
            if abs(v - avg_score) > 20:
                raise ValueError("Overall score seems inconsistent with component scores")
        
        return v
    
    @property
    def grade_letter(self) -> str:
        """Get letter grade based on overall score."""
        if self.overall_score >= 90:
            return "A"
        elif self.overall_score >= 80:
            return "B"
        elif self.overall_score >= 70:
            return "C"
        elif self.overall_score >= 60:
            return "D"
        else:
            return "F"
    
    @property
    def match_quality(self) -> str:
        """Get qualitative match assessment."""
        if self.overall_score >= 85:
            return "Excellent Match"
        elif self.overall_score >= 70:
            return "Good Match"
        elif self.overall_score >= 55:
            return "Fair Match"
        else:
            return "Poor Match"


class Recommendation(BaseModel):
    """Specific optimization recommendation."""
    
    category: str = Field(..., description="Resume section category")
    priority: int = Field(..., ge=1, le=5, description="Priority level (1=highest)")
    action: str = Field(..., description="Recommended action")
    description: str = Field(..., min_length=10, description="Detailed recommendation description")
    specific_text: Optional[str] = Field(None, description="Specific text to add/modify")
    impact_score: float = Field(..., ge=0.0, le=10.0, description="Expected impact score")
    
    # Context and reasoning
    reasoning: str = Field(..., min_length=10, description="Why this recommendation is important")
    examples: List[str] = Field(default_factory=list, description="Example implementations")
    
    # Implementation details
    section_target: str = Field(..., description="Specific resume section to modify")
    difficulty: str = Field(default="easy", description="Implementation difficulty")
    
    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        valid_categories = ["skills", "experience", "projects", "summary", "education", "awards", "formatting"]
        if v.lower() not in valid_categories:
            raise ValueError(f"Category must be one of: {', '.join(valid_categories)}")
        return v.lower()
    
    @field_validator("action")
    @classmethod
    def validate_action(cls, v):
        valid_actions = ["add", "modify", "remove", "emphasize", "reorder", "expand"]
        if v.lower() not in valid_actions:
            raise ValueError(f"Action must be one of: {', '.join(valid_actions)}")
        return v.lower()
    
    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v):
        valid_difficulties = ["easy", "moderate", "hard"]
        if v.lower() not in valid_difficulties:
            raise ValueError(f"Difficulty must be one of: {', '.join(valid_difficulties)}")
        return v.lower()
    
    @property
    def is_high_priority(self) -> bool:
        """Check if this is a high priority recommendation."""
        return self.priority <= 2
    
    @property
    def is_high_impact(self) -> bool:
        """Check if this is a high impact recommendation."""
        return self.impact_score >= 7.0


class Comparison(BaseModel):
    """Detailed comparison between profile and ideal candidate."""
    
    # Gap Analysis
    missing_skills: List[str] = Field(default_factory=list, description="Skills missing from profile")
    skill_gaps: Dict[str, str] = Field(default_factory=dict, description="Skills with proficiency gaps")
    experience_gaps: List[str] = Field(default_factory=list, description="Experience gaps identified")
    education_gaps: List[str] = Field(default_factory=list, description="Education gaps identified")
    
    # Strengths
    matching_skills: List[str] = Field(default_factory=list, description="Skills that match well")
    exceeding_requirements: List[str] = Field(default_factory=list, description="Areas where profile exceeds requirements")
    unique_strengths: List[str] = Field(default_factory=list, description="Unique strengths not in job requirements")
    
    # Detailed Analysis
    keyword_matches: Dict[str, int] = Field(default_factory=dict, description="Keyword match counts")
    cultural_fit_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Cultural fit assessment")
    
    # Metadata
    analysis_timestamp: str = Field(..., description="When analysis was performed")
    confidence_level: float = Field(default=0.0, ge=0.0, le=1.0, description="Analysis confidence")
    
    @property
    def total_gaps(self) -> int:
        """Get total number of gaps identified."""
        return len(self.missing_skills) + len(self.skill_gaps) + len(self.experience_gaps) + len(self.education_gaps)
    
    @property
    def total_strengths(self) -> int:
        """Get total number of strengths identified."""
        return len(self.matching_skills) + len(self.exceeding_requirements) + len(self.unique_strengths)


class OptimizedProfile(BaseModel):
    """Profile with applied optimizations."""
    
    original_profile: ProfileData = Field(..., description="Original profile data")
    optimized_profile: ProfileData = Field(..., description="Profile with optimizations applied")
    applied_recommendations: List[Recommendation] = Field(default_factory=list, description="Recommendations that were applied")
    
    # Optimization Results
    match_score_before: MatchScore = Field(..., description="Match score before optimization")
    match_score_after: MatchScore = Field(..., description="Match score after optimization")
    improvement_summary: Dict[str, float] = Field(default_factory=dict, description="Improvement summary by category")
    
    # Metadata
    optimization_timestamp: str = Field(..., description="When optimization was performed")
    optimization_notes: List[str] = Field(default_factory=list, description="Optimization process notes")
    
    @property
    def overall_improvement(self) -> float:
        """Calculate overall improvement percentage."""
        return self.match_score_after.overall_score - self.match_score_before.overall_score
    
    @property
    def recommendations_applied_count(self) -> int:
        """Get count of applied recommendations."""
        return len(self.applied_recommendations)
    
    def add_optimization_note(self, note: str):
        """Add an optimization note."""
        if note not in self.optimization_notes:
            self.optimization_notes.append(note)