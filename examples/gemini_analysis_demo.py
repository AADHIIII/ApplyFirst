#!/usr/bin/env python3
"""
Demo script for Gemini API integration and analysis service.

This script demonstrates how to use the GeminiClient and AnalysisService
to analyze job descriptions and generate ideal candidate profiles.

Usage:
    python examples/gemini_analysis_demo.py

Requirements:
    - Set GEMINI_API_KEY environment variable
    - Install required dependencies: pip install -r requirements.txt
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from resume_optimizer.services.gemini_client import GeminiClient, GeminiAPIError
from resume_optimizer.services.analysis import AnalysisService
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.config import get_gemini_config


async def demo_gemini_client():
    """Demonstrate basic Gemini client functionality."""
    print("=== Gemini Client Demo ===")
    
    try:
        # Initialize client
        client = GeminiClient()
        
        # Check if properly configured
        if not client.is_configured:
            print("❌ Gemini client not properly configured. Please set GEMINI_API_KEY environment variable.")
            return False
        
        print("✅ Gemini client initialized successfully")
        
        # Health check
        print("🔍 Performing health check...")
        is_healthy = await client.health_check()
        
        if is_healthy:
            print("✅ Health check passed")
        else:
            print("❌ Health check failed")
            return False
        
        # Test basic content generation
        print("🤖 Testing basic content generation...")
        response = await client.generate_content("Say 'Hello from Gemini!' in a friendly way.")
        print(f"📝 Response: {response['text'][:100]}...")
        
        # Test structured JSON generation
        print("🔧 Testing structured JSON generation...")
        json_prompt = """
        Create a JSON object representing a simple user profile with the following structure:
        {
            "name": "John Doe",
            "age": 30,
            "skills": ["Python", "JavaScript"],
            "experience_years": 5
        }
        """
        
        json_response = await client.generate_structured_content(json_prompt, "json")
        print(f"📊 JSON Response: {json_response['parsed_data']}")
        
        print(f"📈 Total requests made: {client.request_count}")
        return True
        
    except GeminiAPIError as e:
        print(f"❌ Gemini API Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


async def demo_analysis_service():
    """Demonstrate job description analysis functionality."""
    print("\n=== Analysis Service Demo ===")
    
    try:
        # Initialize analysis service
        analysis_service = AnalysisService()
        
        # Health check
        print("🔍 Performing analysis service health check...")
        is_healthy = await analysis_service.health_check()
        
        if not is_healthy:
            print("❌ Analysis service health check failed")
            return False
        
        print("✅ Analysis service is healthy")
        
        # Create a sample job description
        print("📋 Creating sample job description...")
        
        raw_text = """
        Senior Software Engineer - Python/Django
        
        We are seeking a highly skilled Senior Software Engineer with expertise in Python and Django 
        to join our dynamic development team. The ideal candidate will have 5+ years of experience 
        building scalable web applications and a passion for clean, maintainable code.
        
        Requirements:
        - Bachelor's degree in Computer Science or equivalent experience
        - 5+ years of professional Python development experience
        - Strong experience with Django framework and REST APIs
        - Proficiency with PostgreSQL and database optimization
        - Experience with AWS services (EC2, S3, RDS)
        - Knowledge of Docker and containerization
        - Familiarity with Git version control and CI/CD pipelines
        - Strong problem-solving and debugging skills
        - Excellent communication and teamwork abilities
        
        Responsibilities:
        - Design and develop scalable web applications using Python/Django
        - Build and maintain RESTful APIs for mobile and web clients
        - Optimize database queries and improve application performance
        - Collaborate with cross-functional teams on feature development
        - Mentor junior developers and conduct code reviews
        - Participate in architectural decisions and technical planning
        - Write comprehensive unit and integration tests
        
        Preferred Qualifications:
        - Experience with React or Vue.js for full-stack development
        - Knowledge of microservices architecture
        - Experience with Redis caching and message queues
        - Familiarity with monitoring tools like New Relic or DataDog
        - Previous experience in a leadership or mentoring role
        
        We offer competitive salary, comprehensive health benefits, flexible work arrangements, 
        and opportunities for professional growth in a collaborative environment.
        """
        
        extracted_text = """
        Senior Software Engineer - Python/Django
        
        Requirements:
        - Bachelor's degree in Computer Science or equivalent experience
        - 5+ years of professional Python development experience
        - Strong experience with Django framework and REST APIs
        - Proficiency with PostgreSQL and database optimization
        - Experience with AWS services (EC2, S3, RDS)
        - Knowledge of Docker and containerization
        - Familiarity with Git version control and CI/CD pipelines
        - Strong problem-solving and debugging skills
        - Excellent communication and teamwork abilities
        
        Responsibilities:
        - Design and develop scalable web applications using Python/Django
        - Build and maintain RESTful APIs for mobile and web clients
        - Optimize database queries and improve application performance
        - Collaborate with cross-functional teams on feature development
        - Mentor junior developers and conduct code reviews
        - Participate in architectural decisions and technical planning
        - Write comprehensive unit and integration tests
        """
        
        parsed_sections = ParsedSections(
            title="Senior Software Engineer",
            company="Tech Company",
            requirements=[
                "5+ years of professional Python development experience",
                "Strong experience with Django framework and REST APIs",
                "Proficiency with PostgreSQL and database optimization"
            ],
            responsibilities=[
                "Design and develop scalable web applications using Python/Django",
                "Build and maintain RESTful APIs for mobile and web clients",
                "Mentor junior developers and conduct code reviews"
            ],
            qualifications=["Bachelor's degree in Computer Science", "5+ years Python experience"],
            employment_type="full-time",
            experience_level="senior"
        )
        
        job_description = JobDescription(
            title="Senior Software Engineer - Python/Django",
            company="Tech Company",
            raw_text=raw_text,
            extracted_text=extracted_text,
            parsed_sections=parsed_sections
        )
        
        print("✅ Sample job description created")
        
        # Analyze the job description
        print("🤖 Analyzing job description with Gemini AI...")
        ideal_candidate = await analysis_service.analyze_job_description(job_description)
        
        print("✅ Analysis completed successfully!")
        
        # Display results
        print(f"\n📊 Analysis Results:")
        print(f"   Confidence Score: {ideal_candidate.confidence_score:.2f}")
        print(f"   Required Skills: {len(ideal_candidate.required_skills)}")
        print(f"   Education Requirements: {len(ideal_candidate.preferred_education)}")
        print(f"   Ideal Projects: {len(ideal_candidate.ideal_projects)}")
        
        print(f"\n🎯 Top Required Skills:")
        for i, skill in enumerate(ideal_candidate.required_skills[:5], 1):
            mandatory = "✓" if skill.is_mandatory else "○"
            print(f"   {i}. {mandatory} {skill.name} ({skill.category}, {skill.proficiency_level})")
        
        print(f"\n💼 Experience Requirements:")
        exp_req = ideal_candidate.experience_requirements
        print(f"   Min Total Years: {exp_req.min_years_total}")
        print(f"   Min Relevant Years: {exp_req.min_years_relevant}")
        print(f"   Leadership Required: {'Yes' if exp_req.leadership_required else 'No'}")
        
        print(f"\n🏗️ Ideal Projects:")
        for i, project in enumerate(ideal_candidate.ideal_projects[:3], 1):
            print(f"   {i}. {project.name} ({project.complexity_level})")
            print(f"      Technologies: {', '.join(project.technologies[:5])}")
        
        print(f"\n🧠 Personality Traits:")
        for trait in ideal_candidate.personality_traits[:5]:
            print(f"   • {trait}")
        
        if ideal_candidate.analysis_notes:
            print(f"\n📝 Analysis Notes:")
            for note in ideal_candidate.analysis_notes:
                print(f"   • {note}")
        
        # Test keyword extraction
        print(f"\n🔍 Extracting keywords...")
        keywords = await analysis_service.extract_keywords(job_description)
        print(f"   Keywords: {', '.join(keywords[:10])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Analysis error: {e}")
        return False


async def main():
    """Main demo function."""
    print("🚀 Gemini API Integration Demo")
    print("=" * 50)
    
    # Check for API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY environment variable not set!")
        print("   Please set your Gemini API key:")
        print("   export GEMINI_API_KEY='your-api-key-here'")
        return
    
    print(f"✅ API key found (length: {len(api_key)})")
    
    # Run demos
    client_success = await demo_gemini_client()
    
    if client_success:
        analysis_success = await demo_analysis_service()
        
        if analysis_success:
            print("\n🎉 All demos completed successfully!")
        else:
            print("\n❌ Analysis demo failed")
    else:
        print("\n❌ Gemini client demo failed")


if __name__ == "__main__":
    asyncio.run(main())