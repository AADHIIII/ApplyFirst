"""Profile service for managing user profiles with session-based storage."""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from resume_optimizer.models.profile import Profile, ProfileData
from resume_optimizer.config import get_settings
from resume_optimizer.services.analytics import analytics_service, WorkflowStage


class SessionStore:
    """In-memory session store with TTL support."""
    
    def __init__(self, ttl_minutes: int = 60):
        self._store: Dict[str, Dict[str, Any]] = {}
        self._ttl_minutes = ttl_minutes
        self._cleanup_task: Optional[asyncio.Task] = None
        # Only start cleanup task if we're in an async context
        try:
            asyncio.get_running_loop()
            self._start_cleanup_task()
        except RuntimeError:
            # No event loop running, cleanup task will be started later if needed
            pass
    
    def _start_cleanup_task(self):
        """Start the background cleanup task."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_sessions())
    
    async def _cleanup_expired_sessions(self):
        """Background task to clean up expired sessions."""
        while True:
            try:
                current_time = datetime.now()
                expired_sessions = []
                
                for session_id, session_data in self._store.items():
                    if current_time > session_data["expires_at"]:
                        expired_sessions.append(session_id)
                
                for session_id in expired_sessions:
                    del self._store[session_id]
                
                # Run cleanup every 5 minutes
                await asyncio.sleep(300)
            except asyncio.CancelledError:
                break
            except Exception:
                # Continue cleanup even if there's an error
                await asyncio.sleep(300)
    
    def set(self, session_id: str, data: Any) -> None:
        """Store data with TTL."""
        expires_at = datetime.now() + timedelta(minutes=self._ttl_minutes)
        self._store[session_id] = {
            "data": data,
            "expires_at": expires_at,
            "created_at": datetime.now()
        }
    
    def get(self, session_id: str) -> Optional[Any]:
        """Retrieve data if not expired."""
        if session_id not in self._store:
            return None
        
        session_data = self._store[session_id]
        if datetime.now() > session_data["expires_at"]:
            del self._store[session_id]
            return None
        
        return session_data["data"]
    
    def delete(self, session_id: str) -> bool:
        """Delete session data."""
        if session_id in self._store:
            del self._store[session_id]
            return True
        return False
    
    def extend_ttl(self, session_id: str) -> bool:
        """Extend the TTL for a session."""
        if session_id in self._store:
            self._store[session_id]["expires_at"] = datetime.now() + timedelta(minutes=self._ttl_minutes)
            return True
        return False
    
    def cleanup(self):
        """Manual cleanup and stop background task."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
        self._store.clear()


class ResumeTemplate:
    """Resume template generator."""
    
    @staticmethod
    def generate_base_template(profile_data: ProfileData) -> Dict[str, Any]:
        """Generate a base resume template from profile data."""
        return {
            "personal_info": {
                "name": profile_data.name,
                "email": profile_data.email,
                "phone": profile_data.phone,
                "location": profile_data.location,
                "linkedin_url": profile_data.linkedin_url,
                "github_url": profile_data.github_url,
                "portfolio_url": profile_data.portfolio_url
            },
            "summary": profile_data.summary or ResumeTemplate._generate_default_summary(profile_data),
            "education": [
                {
                    "degree": edu.degree,
                    "institution": edu.institution,
                    "graduation_year": edu.graduation_year,
                    "gpa": edu.gpa,
                    "relevant_coursework": edu.relevant_coursework
                }
                for edu in profile_data.education
            ],
            "experience": [
                {
                    "title": exp.title,
                    "company": exp.company,
                    "start_date": exp.start_date.isoformat(),
                    "end_date": exp.end_date.isoformat() if exp.end_date else "Present",
                    "description": exp.description,
                    "achievements": exp.achievements,
                    "technologies": exp.technologies
                }
                for exp in profile_data.experience
            ],
            "projects": [
                {
                    "name": proj.name,
                    "description": proj.description,
                    "technologies": proj.technologies,
                    "url": proj.url,
                    "start_date": proj.start_date.isoformat() if proj.start_date else None,
                    "end_date": proj.end_date.isoformat() if proj.end_date else None,
                    "achievements": proj.achievements
                }
                for proj in profile_data.projects
            ],
            "skills": {
                "technical": [skill.name for skill in profile_data.skills if skill.category == "technical"],
                "soft": [skill.name for skill in profile_data.skills if skill.category == "soft"],
                "languages": [skill.name for skill in profile_data.skills if skill.category == "language"],
                "certifications": [skill.name for skill in profile_data.skills if skill.category == "certification"]
            },
            "hobbies": profile_data.hobbies,
            "awards": [
                {
                    "name": award.name,
                    "issuer": award.issuer,
                    "date_received": award.date_received.isoformat(),
                    "description": award.description
                }
                for award in profile_data.awards
            ]
        }
    
    @staticmethod
    def _generate_default_summary(profile_data: ProfileData) -> str:
        """Generate a default professional summary."""
        # Extract key information
        years_exp = len(profile_data.experience)
        top_skills = [skill.name for skill in profile_data.skills[:3] if skill.category == "technical"]
        
        if years_exp > 0:
            latest_role = profile_data.experience[0].title
            exp_text = f"{years_exp}+ years" if years_exp > 1 else "1 year"
            skills_text = f" with expertise in {', '.join(top_skills)}" if top_skills else ""
            return f"Experienced {latest_role} with {exp_text} of professional experience{skills_text}. Proven track record of delivering high-quality results and contributing to team success."
        elif profile_data.education or top_skills:
            skills_text = f" with skills in {', '.join(top_skills)}" if top_skills else ""
            return f"Recent graduate{skills_text} seeking to apply knowledge and enthusiasm in a professional environment."
        else:
            return "Motivated professional seeking new opportunities to contribute and grow."


class ProfileService:
    """Service for managing user profiles with session-based storage."""
    
    def __init__(self, session_store: Optional[SessionStore] = None):
        """Initialize the profile service."""
        if session_store is None:
            try:
                settings = get_settings()
                ttl_minutes = settings.session_ttl_minutes
            except Exception:
                # Fallback for testing when settings can't be loaded
                ttl_minutes = 60
            session_store = SessionStore(ttl_minutes=ttl_minutes)
        self._session_store = session_store
    
    async def create_profile(self, profile_data: ProfileData, session_id: Optional[str] = None) -> Profile:
        """Create a new profile with session management."""
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        # Start workflow tracking
        await analytics_service.start_workflow(session_id)
        await analytics_service.start_stage(session_id, WorkflowStage.PROFILE_INPUT)
        
        try:
            # Validate profile data
            validated_data = ProfileData.model_validate(profile_data.model_dump())
            
            # Create profile with metadata
            profile = Profile(
                session_id=session_id,
                profile_data=validated_data
            )
            
            # Store in session
            self._session_store.set(session_id, profile.model_dump())
            
            # Complete profile input stage
            await analytics_service.complete_stage(session_id, WorkflowStage.PROFILE_INPUT, success=True)
            
            return profile
            
        except Exception as e:
            # Record error and complete stage with failure
            await analytics_service.record_error(
                session_id, 
                "profile_creation_error", 
                str(e), 
                WorkflowStage.PROFILE_INPUT
            )
            await analytics_service.complete_stage(session_id, WorkflowStage.PROFILE_INPUT, success=False, error_details=str(e))
            raise
    
    async def get_profile(self, session_id: str) -> Optional[Profile]:
        """Retrieve a profile by session ID."""
        profile_data = self._session_store.get(session_id)
        if profile_data is None:
            return None
        
        return Profile.model_validate(profile_data)
    
    async def update_profile(self, session_id: str, updates: Dict[str, Any]) -> Optional[Profile]:
        """Update an existing profile."""
        profile = await self.get_profile(session_id)
        if profile is None:
            return None
        
        # Update profile data
        profile_dict = profile.profile_data.model_dump()
        profile_dict.update(updates)
        
        # Validate updated data
        updated_profile_data = ProfileData.model_validate(profile_dict)
        
        # Update profile
        profile.profile_data = updated_profile_data
        profile.update_timestamp()
        
        # Store updated profile
        self._session_store.set(session_id, profile.model_dump())
        
        return profile
    
    async def delete_profile(self, session_id: str) -> bool:
        """Delete a profile."""
        return self._session_store.delete(session_id)
    
    async def extend_session(self, session_id: str) -> bool:
        """Extend the session TTL."""
        return self._session_store.extend_ttl(session_id)
    
    async def generate_base_resume(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Generate a base resume template from profile data."""
        profile = await self.get_profile(session_id)
        if profile is None:
            return None
        
        return ResumeTemplate.generate_base_template(profile.profile_data)
    
    async def validate_profile_data(self, profile_data: Dict[str, Any]) -> ProfileData:
        """Validate profile data and return validated ProfileData instance."""
        return ProfileData.model_validate(profile_data)
    
    def cleanup(self):
        """Cleanup resources."""
        self._session_store.cleanup()