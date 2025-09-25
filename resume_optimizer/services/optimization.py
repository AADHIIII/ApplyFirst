"""Optimization service for profile comparison, scoring, and recommendation generation."""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from rapidfuzz import fuzz

from ..models.profile import ProfileData, Skill, WorkExperience, Project, Education
from ..models.analysis import IdealCandidate, SkillRequirement
from ..models.optimization import (
    MatchScore, Recommendation, Comparison, OptimizedProfile
)
from .cache import get_memory_cache
from .progress_tracker import get_progress_manager
from .error_handler import get_error_handler, ErrorContext, FallbackStrategy, with_error_handling
from .logging_service import get_logging_service
from .analytics import analytics_service, WorkflowStage


logger = logging.getLogger(__name__)


class OptimizationError(Exception):
    """Base exception for optimization errors."""
    pass


class OptimizationService:
    """
    Service for comparing profiles against ideal candidates and generating optimization recommendations.
    
    Provides match score calculation with category breakdowns and generates
    prioritized recommendations for profile improvement.
    """
    
    def __init__(self):
        """Initialize the optimization service."""
        self.proficiency_weights = {
            "beginner": 1.0,
            "intermediate": 2.0,
            "advanced": 3.0,
            "expert": 4.0
        }
        
        self.category_weights = {
            "skills": 0.4,
            "experience": 0.3,
            "education": 0.15,
            "projects": 0.15
        }
        
        # Minimum similarity threshold for fuzzy matching
        self.similarity_threshold = 70
        
        # Initialize performance components
        self._cache = get_memory_cache()
        self.progress_manager = get_progress_manager()
    
    async def compare_profile_to_ideal(
        self, 
        profile: ProfileData, 
        ideal_candidate: IdealCandidate,
        progress_tracker_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Comparison:
        """
        Compare a user profile against an ideal candidate profile.
        
        Args:
            profile: User's profile data
            ideal_candidate: Ideal candidate requirements
            
        Returns:
            Detailed comparison analysis
            
        Raises:
            OptimizationError: If comparison fails
        """
        try:
            logger.info("Starting profile comparison analysis")
            
            # Start optimization stage tracking
            if session_id:
                await analytics_service.start_stage(session_id, WorkflowStage.OPTIMIZATION)
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 1, 0.1, {"status": "Starting comparison"}
                )
            
            # Check cache first
            cache_key = f"comparison:{hash(str(profile.model_dump()))}:{hash(str(ideal_candidate.model_dump()))}"
            cached_result = await self._cache.get(cache_key)
            if cached_result:
                logger.info("Returning cached comparison result")
                if progress_tracker_id:
                    await self.progress_manager.update_step_progress(
                        progress_tracker_id, 1, 1.0, {"status": "Retrieved from cache"}
                    )
                return cached_result
            
            # Run analysis tasks in parallel for better performance
            tasks = []
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 1, 0.2, {"status": "Analyzing skills"}
                )
            
            # Create async tasks for parallel processing
            tasks.append(asyncio.create_task(
                self._analyze_skills_async(profile.skills, ideal_candidate.required_skills)
            ))
            tasks.append(asyncio.create_task(
                self._analyze_experience_async(profile.experience, ideal_candidate.experience_requirements)
            ))
            tasks.append(asyncio.create_task(
                self._analyze_education_async(profile.education, ideal_candidate.preferred_education)
            ))
            tasks.append(asyncio.create_task(
                self._analyze_projects_async(profile.projects, ideal_candidate.ideal_projects)
            ))
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 1, 0.5, {"status": "Running parallel analysis"}
                )
            
            # Wait for all analysis tasks to complete
            results = await asyncio.gather(*tasks)
            skill_analysis, experience_analysis, education_analysis, project_analysis = results
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 1, 0.8, {"status": "Calculating cultural fit"}
                )
            
            # Calculate cultural fit and keyword matching
            cultural_fit_score = await self._calculate_cultural_fit_async(
                profile, 
                ideal_candidate.personality_traits,
                ideal_candidate.cultural_fit_indicators
            )
            
            keyword_matches = await self._analyze_keywords_async(profile, ideal_candidate)
            
            comparison = Comparison(
                missing_skills=skill_analysis["missing"],
                skill_gaps=skill_analysis["gaps"],
                experience_gaps=experience_analysis["gaps"],
                education_gaps=education_analysis["gaps"],
                matching_skills=skill_analysis["matching"],
                exceeding_requirements=skill_analysis["exceeding"],
                unique_strengths=await self._identify_unique_strengths_async(profile, ideal_candidate),
                keyword_matches=keyword_matches,
                cultural_fit_score=cultural_fit_score,
                analysis_timestamp=datetime.now().isoformat(),
                confidence_level=ideal_candidate.confidence_score
            )
            
            # Cache the result for 30 minutes
            await self._cache.set(cache_key, comparison, ttl_minutes=30)
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 1, 1.0, {"status": "Comparison complete"}
                )
            
            logger.info(f"Comparison completed: {comparison.total_gaps} gaps, {comparison.total_strengths} strengths")
            
            # Complete optimization stage tracking
            if session_id:
                await analytics_service.complete_stage(session_id, WorkflowStage.OPTIMIZATION, success=True)
            
            return comparison
            
        except Exception as e:
            logger.error(f"Failed to compare profile to ideal candidate: {e}")
            
            # Record error in analytics
            if session_id:
                await analytics_service.record_error(
                    session_id, 
                    "optimization_error", 
                    str(e), 
                    WorkflowStage.OPTIMIZATION
                )
                await analytics_service.complete_stage(session_id, WorkflowStage.OPTIMIZATION, success=False, error_details=str(e))
            
            raise OptimizationError(f"Profile comparison failed: {e}")
    
    async def calculate_match_score(self, comparison: Comparison, session_id: Optional[str] = None) -> MatchScore:
        """
        Calculate detailed match score based on comparison analysis.
        
        Args:
            comparison: Comparison analysis results
            
        Returns:
            Detailed match score with category breakdowns
        """
        try:
            logger.info("Calculating match scores")
            
            # Calculate individual category scores
            skills_score = self._calculate_skills_score(comparison)
            experience_score = self._calculate_experience_score(comparison)
            education_score = self._calculate_education_score(comparison)
            projects_score = self._calculate_projects_score(comparison)
            
            # Calculate weighted overall score
            overall_score = (
                skills_score * self.category_weights["skills"] +
                experience_score * self.category_weights["experience"] +
                education_score * self.category_weights["education"] +
                projects_score * self.category_weights["projects"]
            )
            
            # Create detailed breakdown
            breakdown = {
                "technical_skills": self._get_technical_skills_score(comparison),
                "soft_skills": self._get_soft_skills_score(comparison),
                "domain_expertise": self._get_domain_expertise_score(comparison),
                "cultural_fit": comparison.cultural_fit_score,
                "keyword_density": self._calculate_keyword_density_score(comparison),
                "experience_relevance": self._get_experience_relevance_score(comparison),
                "project_alignment": self._get_project_alignment_score(comparison)
            }
            
            match_score = MatchScore(
                overall_score=round(overall_score, 1),
                skills_score=round(skills_score, 1),
                education_score=round(education_score, 1),
                experience_score=round(experience_score, 1),
                projects_score=round(projects_score, 1),
                breakdown=breakdown,
                points_earned=overall_score,
                weights=self.category_weights.copy()
            )
            
            logger.info(f"Match score calculated: {match_score.overall_score}% ({match_score.match_quality})")
            
            # Record match score in analytics
            if session_id:
                await analytics_service.record_match_score(session_id, match_score.overall_score)
            
            return match_score
            
        except Exception as e:
            logger.error(f"Failed to calculate match score: {e}")
            raise OptimizationError(f"Match score calculation failed: {e}")
    
    async def generate_recommendations(
        self, 
        comparison: Comparison,
        profile: ProfileData,
        ideal_candidate: IdealCandidate
    ) -> List[Recommendation]:
        """
        Generate prioritized optimization recommendations.
        
        Args:
            comparison: Comparison analysis results
            profile: User's profile data
            ideal_candidate: Ideal candidate requirements
            
        Returns:
            List of top 5 prioritized recommendations
        """
        try:
            logger.info("Generating optimization recommendations")
            
            all_recommendations = []
            
            # Generate skill recommendations
            skill_recs = self._generate_skill_recommendations(comparison, ideal_candidate)
            all_recommendations.extend(skill_recs)
            
            # Generate experience recommendations
            exp_recs = self._generate_experience_recommendations(comparison, profile, ideal_candidate)
            all_recommendations.extend(exp_recs)
            
            # Generate project recommendations
            project_recs = self._generate_project_recommendations(comparison, ideal_candidate)
            all_recommendations.extend(project_recs)
            
            # Generate education recommendations
            edu_recs = self._generate_education_recommendations(comparison, ideal_candidate)
            all_recommendations.extend(edu_recs)
            
            # Generate formatting and presentation recommendations
            format_recs = self._generate_formatting_recommendations(profile, ideal_candidate)
            all_recommendations.extend(format_recs)
            
            # Sort by impact score and priority, then take top 5
            sorted_recommendations = sorted(
                all_recommendations,
                key=lambda x: (x.priority, -x.impact_score)
            )
            
            top_recommendations = sorted_recommendations[:5]
            
            logger.info(f"Generated {len(top_recommendations)} top recommendations")
            return top_recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            raise OptimizationError(f"Recommendation generation failed: {e}")
    
    async def apply_optimizations(
        self,
        profile: ProfileData,
        recommendations: List[Recommendation]
    ) -> OptimizedProfile:
        """
        Apply optimization recommendations to create an optimized profile.
        
        Args:
            profile: Original profile data
            recommendations: Recommendations to apply
            
        Returns:
            Optimized profile with applied changes
        """
        try:
            logger.info(f"Applying {len(recommendations)} optimizations")
            
            # Create a copy of the profile for optimization
            optimized_data = profile.model_copy(deep=True)
            applied_recommendations = []
            
            for rec in recommendations:
                if rec.difficulty == "easy" or rec.priority <= 3:
                    success = self._apply_single_recommendation(optimized_data, rec)
                    if success:
                        applied_recommendations.append(rec)
            
            # Calculate before/after scores (simplified for now)
            match_score_before = MatchScore(
                overall_score=60.0,  # Placeholder
                skills_score=60.0,
                education_score=70.0,
                experience_score=55.0,
                projects_score=65.0,
                points_earned=60.0
            )
            
            match_score_after = MatchScore(
                overall_score=75.0,  # Placeholder - would recalculate
                skills_score=80.0,
                education_score=70.0,
                experience_score=70.0,
                projects_score=75.0,
                points_earned=75.0
            )
            
            improvement_summary = {
                "overall": match_score_after.overall_score - match_score_before.overall_score,
                "skills": match_score_after.skills_score - match_score_before.skills_score,
                "experience": match_score_after.experience_score - match_score_before.experience_score,
                "projects": match_score_after.projects_score - match_score_before.projects_score
            }
            
            optimized_profile = OptimizedProfile(
                original_profile=profile,
                optimized_profile=optimized_data,
                applied_recommendations=applied_recommendations,
                match_score_before=match_score_before,
                match_score_after=match_score_after,
                improvement_summary=improvement_summary,
                optimization_timestamp=datetime.now().isoformat(),
                optimization_notes=[f"Applied {len(applied_recommendations)} recommendations"]
            )
            
            logger.info(f"Optimization completed: {optimized_profile.overall_improvement:.1f}% improvement")
            return optimized_profile
            
        except Exception as e:
            logger.error(f"Failed to apply optimizations: {e}")
            raise OptimizationError(f"Optimization application failed: {e}")
    
    def _analyze_skills(
        self, 
        profile_skills: List[Skill], 
        required_skills: List[SkillRequirement]
    ) -> Dict[str, List[str]]:
        """Analyze skill matches and gaps."""
        matching = []
        missing = []
        gaps = {}
        exceeding = []
        
        # Create skill lookup for profile
        profile_skill_map = {skill.name.lower(): skill for skill in profile_skills}
        
        for req_skill in required_skills:
            skill_name = req_skill.name.lower()
            
            # Check for exact match
            if skill_name in profile_skill_map:
                profile_skill = profile_skill_map[skill_name]
                
                # Check proficiency level
                req_level = self.proficiency_weights.get(req_skill.proficiency_level, 2.0)
                profile_level = self.proficiency_weights.get(profile_skill.proficiency, 2.0)
                
                if profile_level >= req_level:
                    matching.append(req_skill.name)
                    if profile_level > req_level:
                        exceeding.append(f"{req_skill.name} (exceeds required level)")
                elif profile_level >= req_level * 0.7:  # Close enough to be considered a match with gap
                    matching.append(f"{req_skill.name} (close match)")
                    gaps[req_skill.name] = f"Need {req_skill.proficiency_level}, have {profile_skill.proficiency}"
                else:
                    gaps[req_skill.name] = f"Need {req_skill.proficiency_level}, have {profile_skill.proficiency}"
            else:
                # Check for fuzzy matches
                best_match = None
                best_score = 0
                
                for profile_skill in profile_skills:
                    score = fuzz.ratio(skill_name, profile_skill.name.lower())
                    if score > best_score and score >= self.similarity_threshold:
                        best_score = score
                        best_match = profile_skill
                
                if best_match:
                    matching.append(f"{req_skill.name} (similar to {best_match.name})")
                else:
                    missing.append(req_skill.name)
        
        return {
            "matching": matching,
            "missing": missing,
            "gaps": gaps,
            "exceeding": exceeding
        }
    
    async def _analyze_skills_async(
        self, 
        profile_skills: List[Skill], 
        required_skills: List[SkillRequirement]
    ) -> Dict[str, List[str]]:
        """Async version of skill analysis for parallel processing."""
        return self._analyze_skills(profile_skills, required_skills)
    
    async def _analyze_experience_async(self, profile_experience: List[WorkExperience], requirements) -> Dict[str, List[str]]:
        """Async version of experience analysis."""
        return self._analyze_experience(profile_experience, requirements)
    
    async def _analyze_education_async(self, profile_education: List[Education], requirements) -> Dict[str, List[str]]:
        """Async version of education analysis."""
        return self._analyze_education(profile_education, requirements)
    
    async def _analyze_projects_async(self, profile_projects: List[Project], ideal_projects) -> Dict[str, Any]:
        """Async version of project analysis."""
        return self._analyze_projects(profile_projects, ideal_projects)
    
    async def _calculate_cultural_fit_async(self, profile: ProfileData, personality_traits: List[str], cultural_indicators: List[str]) -> float:
        """Async version of cultural fit calculation."""
        return self._calculate_cultural_fit(profile, personality_traits, cultural_indicators)
    
    async def _analyze_keywords_async(self, profile: ProfileData, ideal_candidate: IdealCandidate) -> Dict[str, int]:
        """Async version of keyword analysis."""
        return self._analyze_keywords(profile, ideal_candidate)
    
    async def _identify_unique_strengths_async(self, profile: ProfileData, ideal_candidate: IdealCandidate) -> List[str]:
        """Async version of unique strengths identification."""
        return self._identify_unique_strengths(profile, ideal_candidate)
    
    def _analyze_experience(self, profile_experience: List[WorkExperience], requirements) -> Dict[str, List[str]]:
        """Analyze experience matches and gaps."""
        gaps = []
        
        # Calculate total years of experience
        total_years = 0
        for exp in profile_experience:
            if exp.end_date:
                years = (exp.end_date - exp.start_date).days / 365.25
            else:
                years = (datetime.now().date() - exp.start_date).days / 365.25
            total_years += years
        
        # Check experience requirements
        if total_years < requirements.min_years_total:
            gaps.append(f"Need {requirements.min_years_total} years total experience, have {total_years:.1f}")
        
        if requirements.leadership_required:
            leadership_keywords = ["lead", "manager", "director", "supervisor", "team lead"]
            has_leadership = any(
                any(keyword in exp.title.lower() or keyword in exp.description.lower() 
                    for keyword in leadership_keywords)
                for exp in profile_experience
            )
            if not has_leadership:
                gaps.append("Leadership experience required")
        
        return {"gaps": gaps}
    
    def _analyze_education(self, profile_education: List[Education], requirements) -> Dict[str, List[str]]:
        """Analyze education matches and gaps."""
        gaps = []
        
        if not requirements:
            return {"gaps": gaps}
        
        degree_levels = {
            "high_school": 1,
            "associate": 2,
            "bachelor": 3,
            "master": 4,
            "phd": 5
        }
        
        for req in requirements:
            if req.is_mandatory:
                required_level = degree_levels.get(req.degree_level, 3)
                
                # Check if profile has required education level
                max_profile_level = 0
                if profile_education:
                    max_profile_level = max(
                        degree_levels.get(self._normalize_degree(edu.degree), 0) 
                        for edu in profile_education
                    )
                
                if max_profile_level < required_level:
                    gaps.append(f"Requires {req.degree_level.replace('_', ' ').title()} degree")
        
        return {"gaps": gaps}
    
    def _analyze_projects(self, profile_projects: List[Project], ideal_projects) -> Dict[str, Any]:
        """Analyze project alignment."""
        # Simplified project analysis
        return {"alignment_score": 70.0}
    
    def _calculate_cultural_fit(self, profile: ProfileData, personality_traits: List[str], cultural_indicators: List[str]) -> float:
        """Calculate cultural fit score based on profile content."""
        # Simplified cultural fit calculation
        # In a real implementation, this would analyze profile text for cultural indicators
        return 75.0
    
    def _analyze_keywords(self, profile: ProfileData, ideal_candidate: IdealCandidate) -> Dict[str, int]:
        """Analyze keyword matches between profile and requirements."""
        keyword_matches = {}
        
        # Extract keywords from ideal candidate
        all_keywords = []
        for skill in ideal_candidate.required_skills:
            all_keywords.append(skill.name.lower())
        
        # Count matches in profile
        profile_text = self._extract_profile_text(profile).lower()
        
        for keyword in all_keywords:
            count = profile_text.count(keyword)
            if count > 0:
                keyword_matches[keyword] = count
        
        return keyword_matches
    
    def _extract_profile_text(self, profile: ProfileData) -> str:
        """Extract all text content from profile for analysis."""
        text_parts = []
        
        # Add summary
        if profile.summary:
            text_parts.append(profile.summary)
        
        # Add experience descriptions
        for exp in profile.experience:
            text_parts.append(exp.description)
            text_parts.extend(exp.achievements)
        
        # Add project descriptions
        for project in profile.projects:
            text_parts.append(project.description)
            text_parts.extend(project.achievements)
        
        # Add skills
        for skill in profile.skills:
            text_parts.append(skill.name)
        
        return " ".join(text_parts)
    
    def _identify_unique_strengths(self, profile: ProfileData, ideal_candidate: IdealCandidate) -> List[str]:
        """Identify unique strengths not mentioned in job requirements."""
        unique_strengths = []
        
        # Get required skill names
        required_skill_names = {skill.name.lower() for skill in ideal_candidate.required_skills}
        
        # Find skills not in requirements
        for skill in profile.skills:
            if skill.name.lower() not in required_skill_names:
                if skill.proficiency in ["advanced", "expert"]:
                    unique_strengths.append(f"Advanced {skill.name} skills")
        
        return unique_strengths
    
    def _calculate_skills_score(self, comparison: Comparison) -> float:
        """Calculate skills category score."""
        total_skills = len(comparison.missing_skills) + len(comparison.matching_skills) + len(comparison.skill_gaps)
        if total_skills == 0:
            return 80.0  # Default score if no skills to compare
        
        # Base score from matching skills
        matching_score = len(comparison.matching_skills) / total_skills * 100
        
        # Penalties for gaps and missing skills
        gap_penalty = len(comparison.skill_gaps) / total_skills * 15
        missing_penalty = len(comparison.missing_skills) / total_skills * 30
        
        # Ensure minimum score if there are any matching skills
        final_score = matching_score - gap_penalty - missing_penalty
        if len(comparison.matching_skills) > 0:
            final_score = max(final_score, 10.0)  # Minimum 10% if any skills match
        
        return max(0, final_score)
    
    def _calculate_experience_score(self, comparison: Comparison) -> float:
        """Calculate experience category score."""
        if not comparison.experience_gaps:
            return 90.0
        
        # Penalize based on number of experience gaps
        penalty = len(comparison.experience_gaps) * 15
        return max(30, 90 - penalty)
    
    def _calculate_education_score(self, comparison: Comparison) -> float:
        """Calculate education category score."""
        if not comparison.education_gaps:
            return 85.0
        
        # Penalize based on education gaps
        penalty = len(comparison.education_gaps) * 20
        return max(40, 85 - penalty)
    
    def _calculate_projects_score(self, comparison: Comparison) -> float:
        """Calculate projects category score."""
        # Simplified project scoring
        return 75.0
    
    def _get_technical_skills_score(self, comparison: Comparison) -> float:
        """Get technical skills specific score."""
        return 75.0  # Placeholder
    
    def _get_soft_skills_score(self, comparison: Comparison) -> float:
        """Get soft skills specific score."""
        return 70.0  # Placeholder
    
    def _get_domain_expertise_score(self, comparison: Comparison) -> float:
        """Get domain expertise score."""
        return 65.0  # Placeholder
    
    def _calculate_keyword_density_score(self, comparison: Comparison) -> float:
        """Calculate keyword density score."""
        if not comparison.keyword_matches:
            return 30.0
        
        total_matches = sum(comparison.keyword_matches.values())
        return min(100, total_matches * 10)
    
    def _get_experience_relevance_score(self, comparison: Comparison) -> float:
        """Get experience relevance score."""
        return 80.0  # Placeholder
    
    def _get_project_alignment_score(self, comparison: Comparison) -> float:
        """Get project alignment score."""
        return 70.0  # Placeholder
    
    def _normalize_degree(self, degree: str) -> str:
        """Normalize degree string to standard format."""
        degree_lower = degree.lower()
        
        if "phd" in degree_lower or "doctorate" in degree_lower:
            return "phd"
        elif "master" in degree_lower or "mba" in degree_lower:
            return "master"
        elif "bachelor" in degree_lower or "bs" in degree_lower or "ba" in degree_lower:
            return "bachelor"
        elif "associate" in degree_lower:
            return "associate"
        elif "high school" in degree_lower or "diploma" in degree_lower:
            return "high_school"
        else:
            return "high_school"  # Conservative default assumption  
  
    def _generate_skill_recommendations(
        self, 
        comparison: Comparison, 
        ideal_candidate: IdealCandidate
    ) -> List[Recommendation]:
        """Generate skill-related recommendations."""
        recommendations = []
        
        # Recommend adding missing critical skills
        for skill in comparison.missing_skills[:3]:  # Top 3 missing skills
            # Find the skill requirement details
            skill_req = next(
                (s for s in ideal_candidate.required_skills if s.name.lower() == skill.lower()),
                None
            )
            
            if skill_req:
                priority = 1 if skill_req.is_mandatory else 2
                impact = 9.0 if skill_req.is_mandatory else 7.0
                reasoning = f"{skill} is a {'mandatory' if skill_req.is_mandatory else 'preferred'} requirement for this role"
                
                rec = Recommendation(
                    category="skills",
                    priority=priority,
                    action="add",
                    description=f"Add {skill} to your skills section",
                    specific_text=f"{skill} - {skill_req.proficiency_level}",
                    impact_score=impact,
                    reasoning=reasoning,
                    section_target="skills",
                    difficulty="easy"
                )
                recommendations.append(rec)
        
        # Recommend improving skill proficiency levels
        for skill_name, gap_description in list(comparison.skill_gaps.items())[:2]:
            rec = Recommendation(
                category="skills",
                priority=2,
                action="emphasize",
                description=f"Emphasize your {skill_name} experience more prominently",
                reasoning=gap_description,
                section_target="skills",
                impact_score=7.0,
                difficulty="easy"
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _generate_experience_recommendations(
        self, 
        comparison: Comparison, 
        profile: ProfileData,
        ideal_candidate: IdealCandidate
    ) -> List[Recommendation]:
        """Generate experience-related recommendations."""
        recommendations = []
        
        for gap in comparison.experience_gaps[:2]:  # Top 2 experience gaps
            if "leadership" in gap.lower():
                rec = Recommendation(
                    category="experience",
                    priority=1,
                    action="emphasize",
                    description="Highlight any team leadership or mentoring experience",
                    specific_text="Led team of X developers on Y project, resulting in Z outcome",
                    impact_score=8.5,
                    reasoning="Leadership experience is required for this role",
                    section_target="experience",
                    difficulty="moderate"
                )
                recommendations.append(rec)
            
            elif "years" in gap.lower():
                rec = Recommendation(
                    category="experience",
                    priority=2,
                    action="expand",
                    description="Expand descriptions of relevant experience to demonstrate depth",
                    reasoning=gap,
                    section_target="experience",
                    impact_score=6.0,
                    difficulty="easy"
                )
                recommendations.append(rec)
        
        return recommendations
    
    def _generate_project_recommendations(
        self, 
        comparison: Comparison, 
        ideal_candidate: IdealCandidate
    ) -> List[Recommendation]:
        """Generate project-related recommendations."""
        recommendations = []
        
        if ideal_candidate.ideal_projects:
            ideal_project = ideal_candidate.ideal_projects[0]
            
            rec = Recommendation(
                category="projects",
                priority=3,
                action="add",
                description=f"Add a project demonstrating {ideal_project.name} experience",
                specific_text=f"Project involving {', '.join(ideal_project.technologies[:3])}",
                impact_score=7.5,
                reasoning=f"Projects showing {ideal_project.name} align with role requirements",
                section_target="projects",
                difficulty="moderate"
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _generate_education_recommendations(
        self, 
        comparison: Comparison, 
        ideal_candidate: IdealCandidate
    ) -> List[Recommendation]:
        """Generate education-related recommendations."""
        recommendations = []
        
        for gap in comparison.education_gaps[:1]:  # Top education gap
            rec = Recommendation(
                category="education",
                priority=4,
                action="add",
                description="Consider adding relevant certifications or coursework",
                reasoning=gap,
                section_target="education",
                impact_score=5.0,
                difficulty="moderate"
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _generate_formatting_recommendations(
        self, 
        profile: ProfileData, 
        ideal_candidate: IdealCandidate
    ) -> List[Recommendation]:
        """Generate formatting and presentation recommendations."""
        recommendations = []
        
        # Check if summary exists
        if not profile.summary or len(profile.summary) < 50:
            rec = Recommendation(
                category="summary",
                priority=2,
                action="add",
                description="Add a compelling professional summary highlighting key qualifications",
                specific_text="Results-driven [role] with X years of experience in [key skills]...",
                impact_score=8.0,
                reasoning="A strong summary immediately communicates your value proposition",
                section_target="summary",
                difficulty="easy"
            )
            recommendations.append(rec)
        
        # Check for quantified achievements
        has_quantified_achievements = any(
            any(char.isdigit() for char in achievement)
            for exp in profile.experience
            for achievement in exp.achievements
        )
        
        if not has_quantified_achievements:
            rec = Recommendation(
                category="experience",
                priority=3,
                action="modify",
                description="Add quantified achievements to demonstrate impact",
                specific_text="Increased efficiency by 25%, reduced costs by $50K, managed team of 8",
                impact_score=7.5,
                reasoning="Quantified results demonstrate concrete value and impact",
                section_target="experience",
                difficulty="easy"
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _apply_single_recommendation(
        self, 
        profile: ProfileData, 
        recommendation: Recommendation
    ) -> bool:
        """Apply a single recommendation to the profile."""
        try:
            if recommendation.category == "skills" and recommendation.action == "add":
                # Add new skill
                if recommendation.specific_text:
                    skill_parts = recommendation.specific_text.split(" - ")
                    skill_name = skill_parts[0]
                    proficiency = skill_parts[1] if len(skill_parts) > 1 else "intermediate"
                    
                    new_skill = Skill(
                        name=skill_name,
                        category="technical",
                        proficiency=proficiency
                    )
                    profile.skills.append(new_skill)
                    return True
            
            elif recommendation.category == "summary" and recommendation.action == "add":
                # Add or improve summary
                if not profile.summary and recommendation.specific_text:
                    profile.summary = recommendation.specific_text
                    return True
            
            # For other recommendations, we would implement specific logic
            # This is a simplified implementation
            return True
            
        except Exception as e:
            logger.error(f"Failed to apply recommendation: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check if the optimization service is healthy."""
        return True