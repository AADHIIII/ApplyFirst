"""Analysis service for job description analysis and ideal candidate generation using Gemini API."""

import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..models.analysis import (
    IdealCandidate, SkillRequirement, EducationRequirement, 
    ExperienceRequirement, ProjectType
)
from ..models.job_description import JobDescription
from .gemini_client import GeminiClient, GeminiAPIError, QuotaExceededError
from .cache import get_memory_cache
from .progress_tracker import get_progress_manager
from .error_handler import get_error_handler, ErrorContext, FallbackStrategy, with_error_handling
from .logging_service import get_logging_service


logger = logging.getLogger(__name__)


class AnalysisError(Exception):
    """Base exception for analysis errors."""
    pass


class AnalysisService:
    """
    Service for analyzing job descriptions and generating ideal candidate profiles using Gemini AI.
    
    Provides structured prompt engineering for consistent AI responses and handles
    fallback scenarios when AI analysis fails.
    """
    
    def __init__(self, gemini_client: Optional[GeminiClient] = None):
        """Initialize the analysis service."""
        self.client = gemini_client or GeminiClient()
        self._cache = get_memory_cache()
        self.progress_manager = get_progress_manager()
    
    def _get_cache_key(self, text: str) -> str:
        """Generate a cache key for job description text."""
        import hashlib
        return f"analysis:{hashlib.md5(text.encode()).hexdigest()[:16]}"
    
    @with_error_handling(
        operation="job_analysis",
        fallback_strategy=FallbackStrategy.TEMPLATE_ANALYSIS,
        max_retries=2
    )
    async def analyze_job_description(
        self, 
        job_description: JobDescription, 
        progress_tracker_id: Optional[str] = None,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> IdealCandidate:
        """
        Analyze a job description and generate an ideal candidate profile.
        
        Args:
            job_description: The job description to analyze
            progress_tracker_id: Optional progress tracker ID for real-time updates
            session_id: Optional session ID for error tracking
            request_id: Optional request ID for error tracking
            
        Returns:
            IdealCandidate profile with structured requirements
            
        Raises:
            AnalysisError: If analysis fails
        """
        logging_service = get_logging_service()
        start_time = datetime.now()
        
        try:
            # Update progress if tracker provided
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 0, 0.1, {"status": "Starting analysis"}
                )
            
            # Log user action
            if session_id:
                logging_service.log_user_action(
                    "job_description_analysis_started",
                    session_id,
                    {"job_title": job_description.title, "company": job_description.company}
                )
            
            # Check cache first
            cache_key = self._get_cache_key(job_description.extracted_text)
            cached_result = await self._cache.get(cache_key)
            if cached_result:
                logger.info("Returning cached analysis result")
                if progress_tracker_id:
                    await self.progress_manager.update_step_progress(
                        progress_tracker_id, 0, 1.0, {"status": "Retrieved from cache"}
                    )
                
                # Log cache hit
                duration = (datetime.now() - start_time).total_seconds()
                logging_service.log_service_operation(
                    "analysis", "job_description_analysis", duration, True,
                    {"cache_hit": True, "job_title": job_description.title},
                    session_id
                )
                
                return cached_result
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 0, 0.3, {"status": "Generating AI analysis"}
                )
            
            # Generate ideal candidate profile
            ideal_candidate = await self._generate_ideal_candidate(job_description)
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 0, 0.8, {"status": "Caching results"}
                )
            
            # Cache the result for 2 hours
            await self._cache.set(cache_key, ideal_candidate, ttl_minutes=120)
            
            if progress_tracker_id:
                await self.progress_manager.update_step_progress(
                    progress_tracker_id, 0, 1.0, {"status": "Analysis complete"}
                )
            
            # Log successful completion
            duration = (datetime.now() - start_time).total_seconds()
            logging_service.log_service_operation(
                "analysis", "job_description_analysis", duration, True,
                {
                    "cache_hit": False,
                    "job_title": job_description.title,
                    "skills_found": len(ideal_candidate.required_skills),
                    "confidence_score": ideal_candidate.confidence_score
                },
                session_id
            )
            
            if session_id:
                logging_service.log_user_action(
                    "job_description_analysis_completed",
                    session_id,
                    {
                        "job_title": job_description.title,
                        "skills_count": len(ideal_candidate.required_skills),
                        "confidence_score": ideal_candidate.confidence_score
                    }
                )
            
            logger.info(f"Successfully analyzed job description for {job_description.title}")
            return ideal_candidate
            
        except Exception as e:
            # Log the error with context
            duration = (datetime.now() - start_time).total_seconds()
            error_context = {
                "operation": "job_description_analysis",
                "job_title": job_description.title,
                "company": job_description.company,
                "text_length": len(job_description.extracted_text),
                "duration": duration
            }
            
            logging_service.log_error(e, error_context, user_session=session_id, request_id=request_id)
            
            if progress_tracker_id:
                await self.progress_manager.fail_step(
                    progress_tracker_id, 0, f"Analysis failed: {str(e)}"
                )
            
            # Re-raise to let the error handler decorator handle it
            raise
    
    async def _generate_ideal_candidate(self, job_description: JobDescription) -> IdealCandidate:
        """Generate ideal candidate profile using Gemini AI."""
        prompt = self._build_analysis_prompt(job_description)
        
        try:
            response = await self.client.generate_structured_content(
                prompt=prompt,
                expected_format="json",
                temperature=0.1,
                max_tokens=4000
            )
            
            # Parse the structured response
            parsed_data = response['parsed_data']
            return self._parse_ideal_candidate_response(parsed_data)
            
        except Exception as e:
            logger.error(f"Failed to generate ideal candidate: {e}")
            raise
    
    def _build_analysis_prompt(self, job_description: JobDescription) -> str:
        """Build a structured prompt for job description analysis."""
        return f"""
Analyze the following job description and create a comprehensive ideal candidate profile. 
Extract all requirements, preferences, and expectations to create a detailed profile.

Job Title: {job_description.title}
Company: {job_description.company}

Job Description:
{job_description.extracted_text}

Please analyze this job description and provide a structured JSON response with the following format:

{{
    "required_skills": [
        {{
            "name": "skill name",
            "category": "technical|soft|language|certification|domain",
            "proficiency_level": "beginner|intermediate|advanced|expert",
            "years_required": number or null,
            "is_mandatory": boolean,
            "alternatives": ["alternative skill names"]
        }}
    ],
    "preferred_education": [
        {{
            "degree_level": "high_school|associate|bachelor|master|phd|certification",
            "field_of_study": ["relevant fields"],
            "is_mandatory": boolean,
            "alternatives": ["alternative qualifications"],
            "preferred_institutions": ["institution names if mentioned"]
        }}
    ],
    "experience_requirements": {{
        "min_years_total": number,
        "min_years_relevant": number,
        "industry_experience": ["relevant industries"],
        "role_types": ["relevant role types"],
        "company_sizes": ["startup|small|medium|large|enterprise"],
        "leadership_required": boolean
    }},
    "ideal_projects": [
        {{
            "name": "project type name",
            "description": "detailed description",
            "technologies": ["relevant technologies"],
            "complexity_level": "simple|moderate|complex|enterprise",
            "team_size": "team size description",
            "duration": "typical duration",
            "outcomes": ["expected outcomes"]
        }}
    ],
    "work_environment": ["remote|hybrid|onsite|flexible", "other environment preferences"],
    "personality_traits": ["trait1", "trait2"],
    "cultural_fit_indicators": ["indicator1", "indicator2"],
    "communication_style": ["style preferences"],
    "quantified_outcomes": ["specific measurable outcomes expected"],
    "success_metrics": ["how success will be measured"],
    "industry_context": "industry-specific context",
    "role_progression": ["expected career progression paths"],
    "confidence_score": 0.0-1.0,
    "analysis_notes": ["any assumptions or notes about the analysis"]
}}

Guidelines for analysis:
1. Extract both explicit and implicit requirements
2. Infer skill proficiency levels from context (junior/senior roles, years of experience)
3. Identify must-have vs nice-to-have skills
4. Consider industry standards and common practices
5. Look for cultural and personality indicators in the job description
6. Extract quantified expectations (performance metrics, team sizes, project scales)
7. Identify career progression opportunities mentioned
8. Note any ambiguities or assumptions in analysis_notes
9. Assign confidence score based on clarity and completeness of job description

Focus on creating a comprehensive profile that captures both technical requirements and soft skills/cultural fit aspects.
"""
    
    def _parse_ideal_candidate_response(self, data: Dict[str, Any]) -> IdealCandidate:
        """Parse the Gemini API response into an IdealCandidate model."""
        try:
            # Parse required skills
            required_skills = []
            for skill_data in data.get('required_skills', []):
                skill = SkillRequirement(**skill_data)
                required_skills.append(skill)
            
            # Parse education requirements
            preferred_education = []
            for edu_data in data.get('preferred_education', []):
                education = EducationRequirement(**edu_data)
                preferred_education.append(education)
            
            # Parse experience requirements
            exp_data = data.get('experience_requirements', {})
            experience_requirements = ExperienceRequirement(**exp_data)
            
            # Parse ideal projects
            ideal_projects = []
            for project_data in data.get('ideal_projects', []):
                project = ProjectType(**project_data)
                ideal_projects.append(project)
            
            # Create the ideal candidate
            ideal_candidate = IdealCandidate(
                required_skills=required_skills,
                preferred_education=preferred_education,
                experience_requirements=experience_requirements,
                ideal_projects=ideal_projects,
                work_environment=data.get('work_environment', []),
                personality_traits=data.get('personality_traits', []),
                cultural_fit_indicators=data.get('cultural_fit_indicators', []),
                communication_style=data.get('communication_style', []),
                quantified_outcomes=data.get('quantified_outcomes', []),
                success_metrics=data.get('success_metrics', []),
                industry_context=data.get('industry_context'),
                role_progression=data.get('role_progression', []),
                confidence_score=data.get('confidence_score', 0.8),
                analysis_notes=data.get('analysis_notes', [])
            )
            
            return ideal_candidate
            
        except Exception as e:
            logger.error(f"Failed to parse ideal candidate response: {e}")
            logger.error(f"Raw data: {data}")
            raise AnalysisError(f"Failed to parse AI response: {e}")
    
    async def _fallback_analysis(self, job_description: JobDescription) -> IdealCandidate:
        """
        Provide fallback analysis when AI is unavailable.
        
        Creates a basic ideal candidate profile using template-based analysis.
        """
        logger.info("Using fallback template-based analysis")
        
        # Basic keyword extraction for skills
        text_lower = job_description.extracted_text.lower()
        
        # Common technical skills to look for
        tech_skills = [
            "python", "javascript", "java", "react", "node.js", "sql", "aws", "docker",
            "kubernetes", "git", "api", "rest", "graphql", "mongodb", "postgresql",
            "machine learning", "data science", "artificial intelligence", "devops"
        ]
        
        # Extract skills found in job description
        found_skills = []
        for skill in tech_skills:
            if skill in text_lower:
                found_skills.append(SkillRequirement(
                    name=skill.title(),
                    category="technical",
                    proficiency_level="intermediate",
                    is_mandatory=True
                ))
        
        # Basic experience requirements
        years_required = 0
        if "senior" in text_lower or "lead" in text_lower:
            years_required = 5
        elif "junior" in text_lower or "entry" in text_lower:
            years_required = 1
        else:
            years_required = 3
        
        experience_req = ExperienceRequirement(
            min_years_total=years_required,
            min_years_relevant=max(1, years_required - 2),
            leadership_required="lead" in text_lower or "manager" in text_lower
        )
        
        # Basic education requirement
        education_req = EducationRequirement(
            degree_level="bachelor",
            field_of_study=["Computer Science", "Engineering", "Related Field"],
            is_mandatory=False
        )
        
        # Create fallback ideal candidate
        ideal_candidate = IdealCandidate(
            required_skills=found_skills,
            preferred_education=[education_req],
            experience_requirements=experience_req,
            personality_traits=["problem-solving", "team collaboration", "communication"],
            cultural_fit_indicators=["adaptability", "continuous learning"],
            quantified_outcomes=["deliver projects on time", "maintain code quality"],
            confidence_score=0.3,  # Low confidence for fallback
            analysis_notes=["Generated using fallback template-based analysis due to AI unavailability"]
        )
        
        ideal_candidate.add_analysis_note("This analysis was generated using a fallback method")
        
        return ideal_candidate
    
    async def extract_keywords(self, job_description: JobDescription) -> List[str]:
        """
        Extract key terms and phrases from job description.
        
        Args:
            job_description: The job description to analyze
            
        Returns:
            List of important keywords and phrases
        """
        prompt = f"""
Extract the most important keywords and key phrases from this job description.
Focus on skills, technologies, qualifications, and role-specific terms.

Job Description:
{job_description.extracted_text}

Return a JSON array of strings containing the most relevant keywords:
["keyword1", "keyword2", "phrase with multiple words", ...]

Include:
- Technical skills and technologies
- Soft skills and competencies  
- Industry-specific terms
- Role responsibilities
- Qualification requirements
- Company culture keywords

Limit to the 20 most important terms.
"""
        
        try:
            response = await self.client.generate_structured_content(
                prompt=prompt,
                expected_format="json",
                temperature=0.1
            )
            
            keywords = response['parsed_data']
            if isinstance(keywords, list):
                return keywords
            else:
                logger.warning("Unexpected keyword extraction response format")
                return []
                
        except Exception as e:
            logger.error(f"Failed to extract keywords: {e}")
            # Fallback to basic keyword extraction
            return self._extract_keywords_fallback(job_description.extracted_text)
    
    def _extract_keywords_fallback(self, text: str) -> List[str]:
        """Fallback keyword extraction using simple text processing."""
        import re
        
        # Common technical and professional keywords
        common_keywords = [
            "python", "javascript", "java", "react", "angular", "vue", "node.js",
            "django", "flask", "fastapi", "express", "spring",
            "sql", "nosql", "mongodb", "postgresql", "mysql", "redis",
            "aws", "azure", "gcp", "docker", "kubernetes", "jenkins",
            "git", "github", "gitlab", "ci/cd", "devops", "agile", "scrum",
            "api", "rest", "graphql", "microservices", "cloud",
            "machine learning", "ai", "data science", "analytics",
            "leadership", "communication", "problem solving", "teamwork"
        ]
        
        text_lower = text.lower()
        found_keywords = []
        
        for keyword in common_keywords:
            if keyword in text_lower:
                found_keywords.append(keyword.title())
        
        return found_keywords[:20]
    
    async def health_check(self) -> bool:
        """Check if the analysis service is healthy."""
        return await self.client.health_check()
    
    async def clear_cache(self):
        """Clear the analysis cache."""
        await self._cache.clear()
        logger.info("Analysis cache cleared")