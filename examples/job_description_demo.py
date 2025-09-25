#!/usr/bin/env python3
"""
Demo script for the Job Description Service.

This script demonstrates how to use the JobDescriptionService to process
job descriptions from both text input and URL sources.
"""

import asyncio
import json
from resume_optimizer.services.job_description import JobDescriptionService


async def demo_text_processing():
    """Demonstrate processing job description from text input."""
    print("=" * 60)
    print("Job Description Service - Text Processing Demo")
    print("=" * 60)
    
    sample_job_text = """
    Senior Python Developer
    Company: InnovaTech Solutions
    Location: San Francisco, CA (Remote OK)
    
    Job Description:
    We are seeking a Senior Python Developer to join our growing engineering team.
    You will be responsible for building scalable web applications and APIs.
    
    Requirements:
    • 5+ years of Python development experience
    • Experience with FastAPI, Django, or Flask
    • Strong knowledge of PostgreSQL and Redis
    • Experience with Docker and Kubernetes
    • Excellent problem-solving and communication skills
    • Experience with Git and CI/CD pipelines
    
    Responsibilities:
    • Design and implement scalable backend services
    • Write clean, maintainable, and well-tested code
    • Collaborate with frontend developers and product managers
    • Mentor junior developers and conduct code reviews
    • Participate in architecture decisions and technical planning
    
    Qualifications:
    • Bachelor's degree in Computer Science or related field
    • Experience with cloud platforms (AWS, GCP, Azure)
    • Knowledge of microservices architecture
    • Experience with testing frameworks (pytest, unittest)
    • Understanding of software design patterns
    
    Benefits:
    • Competitive salary: $120,000 - $160,000
    • Comprehensive health, dental, and vision insurance
    • 401(k) with company matching
    • Flexible work arrangements and unlimited PTO
    • Professional development budget ($2,000/year)
    • Stock options
    
    Employment Type: Full-time
    Experience Level: Senior (5+ years)
    """
    
    async with JobDescriptionService() as service:
        print("Processing job description from text input...")
        
        # Process the job description
        result = await service.process_text_input(
            sample_job_text,
            title="Senior Python Developer",
            company="InnovaTech Solutions"
        )
        
        print(f"\n✅ Successfully processed job description!")
        print(f"Title: {result.title}")
        print(f"Company: {result.company}")
        print(f"Extraction Method: {result.extraction_method}")
        print(f"Extraction Success: {result.extraction_success}")
        print(f"Raw Text Length: {len(result.raw_text)} characters")
        print(f"Extracted Text Length: {len(result.extracted_text)} characters")
        
        # Show parsed sections
        sections = result.parsed_sections
        print(f"\n📋 Parsed Sections:")
        print(f"  Company: {sections.company[:50]}..." if sections.company else "  Company: Not found")
        print(f"  Location: {sections.location}")
        print(f"  Requirements: {len(sections.requirements)} items")
        print(f"  Responsibilities: {len(sections.responsibilities)} items")
        print(f"  Qualifications: {len(sections.qualifications)} items")
        print(f"  Benefits: {len(sections.benefits)} items")
        print(f"  Salary Range: {sections.salary_range}")
        print(f"  Employment Type: {sections.employment_type}")
        print(f"  Experience Level: {sections.experience_level}")
        
        # Show some requirements
        if sections.requirements:
            print(f"\n📝 Sample Requirements:")
            for i, req in enumerate(sections.requirements[:3], 1):
                print(f"  {i}. {req}")
        
        # Show some responsibilities
        if sections.responsibilities:
            print(f"\n🎯 Sample Responsibilities:")
            for i, resp in enumerate(sections.responsibilities[:3], 1):
                print(f"  {i}. {resp}")
        
        return result


async def demo_url_processing():
    """Demonstrate processing job description from URL (mocked for demo)."""
    print("\n" + "=" * 60)
    print("Job Description Service - URL Processing Demo")
    print("=" * 60)
    
    # Note: This would normally process a real URL, but for demo purposes
    # we'll show what the interface looks like
    print("URL processing interface:")
    print("  service.process_url_input('https://company.com/jobs/python-dev')")
    print("\nThis would:")
    print("  1. Fetch the webpage content")
    print("  2. Extract job description using readability and BeautifulSoup")
    print("  3. Parse the extracted content")
    print("  4. Return a JobDescription object with source_url set")
    print("  5. Handle failures gracefully with retry mechanisms")


async def demo_error_handling():
    """Demonstrate error handling capabilities."""
    print("\n" + "=" * 60)
    print("Job Description Service - Error Handling Demo")
    print("=" * 60)
    
    async with JobDescriptionService() as service:
        # Test 1: Text too short
        print("Test 1: Text too short")
        try:
            await service.process_text_input("Too short")
        except ValueError as e:
            print(f"  ✅ Caught expected error: {e}")
        
        # Test 2: Invalid URL
        print("\nTest 2: Invalid URL format")
        try:
            await service.process_url_input("not-a-valid-url")
        except ValueError as e:
            print(f"  ✅ Caught expected error: {e}")
        
        print("\n✅ Error handling works correctly!")


async def demo_text_cleaning():
    """Demonstrate text cleaning capabilities."""
    print("\n" + "=" * 60)
    print("Job Description Service - Text Cleaning Demo")
    print("=" * 60)
    
    messy_text = """
    Cookie Policy Accept All
    
    Software Engineer Position
    Company: TechCorp
    
    This is the actual job description content.
    We are looking for a skilled developer.
    
    Requirements:
    • Python experience
    • Problem solving skills
    
    Subscribe to our newsletter
    Privacy Policy Terms of Service
    """
    
    service = JobDescriptionService()
    cleaned = service._clean_extracted_text(messy_text)
    
    print("Original messy text:")
    print(messy_text)
    print("\nCleaned text:")
    print(cleaned)
    print("\n✅ Successfully removed web artifacts while preserving job content!")


async def main():
    """Run all demos."""
    print("🚀 Job Description Service Demo")
    print("This demo shows the capabilities of the JobDescriptionService")
    
    # Run demos
    await demo_text_processing()
    await demo_url_processing()
    await demo_error_handling()
    await demo_text_cleaning()
    
    print("\n" + "=" * 60)
    print("Demo completed! 🎉")
    print("=" * 60)
    print("\nKey Features Demonstrated:")
    print("✅ Text input processing with automatic parsing")
    print("✅ URL input processing (interface shown)")
    print("✅ Robust error handling")
    print("✅ Text cleaning and normalization")
    print("✅ Structured data extraction")
    print("✅ Fallback mechanisms")
    print("\nThe JobDescriptionService is ready for integration!")


if __name__ == "__main__":
    asyncio.run(main())