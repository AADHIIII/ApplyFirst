#!/usr/bin/env python3
"""
Demo script showing ProfileService functionality.

This script demonstrates the complete workflow of the ProfileService:
1. Creating a profile with session management
2. Updating profile information
3. Generating a professional resume template
4. Session management and cleanup

Run with: python examples/profile_service_demo.py
"""

import asyncio
import json
import os
from datetime import date

# Set up environment for demo
os.environ['GEMINI_API_KEY'] = 'demo-api-key-for-testing'

from resume_optimizer.services.profile import ProfileService
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill, Award


async def main():
    """Demonstrate ProfileService functionality."""
    print("🚀 Resume Optimizer - ProfileService Demo")
    print("=" * 50)
    
    # Initialize the service
    service = ProfileService()
    print("✅ ProfileService initialized")
    
    # Create sample profile data
    print("\n📝 Creating sample profile...")
    profile_data = ProfileData(
        name="Alice Johnson",
        email="alice.johnson@example.com",
        phone="555-123-4567",
        location="Seattle, WA",
        summary="Passionate software engineer with 3+ years of experience in full-stack development",
        linkedin_url="https://linkedin.com/in/alicejohnson",
        github_url="https://github.com/alicejohnson",
        education=[
            Education(
                degree="Bachelor of Science in Computer Science",
                institution="University of Washington",
                graduation_year=2021,
                gpa=3.7,
                relevant_coursework=["Data Structures", "Web Development", "Database Systems"]
            )
        ],
        experience=[
            WorkExperience(
                title="Full Stack Developer",
                company="TechStart Inc",
                start_date=date(2021, 7, 1),
                end_date=date(2024, 1, 15),
                description="Developed and maintained web applications using modern technologies",
                achievements=[
                    "Built responsive web applications serving 10,000+ users",
                    "Reduced page load times by 35% through optimization",
                    "Mentored 2 junior developers"
                ],
                technologies=["React", "Node.js", "PostgreSQL", "AWS"]
            ),
            WorkExperience(
                title="Software Engineering Intern",
                company="BigTech Corp",
                start_date=date(2020, 6, 1),
                end_date=date(2020, 8, 31),
                description="Contributed to internal tools and automation systems",
                achievements=["Automated testing processes, reducing manual work by 50%"],
                technologies=["Python", "Docker", "Jenkins"]
            )
        ],
        skills=[
            Skill(name="JavaScript", category="technical", proficiency="expert", years_experience=4),
            Skill(name="React", category="technical", proficiency="advanced", years_experience=3),
            Skill(name="Python", category="technical", proficiency="advanced", years_experience=3),
            Skill(name="Node.js", category="technical", proficiency="intermediate", years_experience=2),
            Skill(name="Team Leadership", category="soft", proficiency="intermediate"),
            Skill(name="Problem Solving", category="soft", proficiency="advanced"),
            Skill(name="French", category="language", proficiency="intermediate"),
            Skill(name="AWS Certified Developer", category="certification", proficiency="advanced")
        ],
        hobbies=["Rock climbing", "Photography", "Contributing to open source"],
        awards=[
            Award(
                name="Outstanding Performance Award",
                issuer="TechStart Inc",
                date_received=date(2023, 12, 1),
                description="Recognized for exceptional contribution to product development"
            )
        ]
    )
    
    # Step 1: Create profile
    print("📋 Creating profile with session management...")
    profile = await service.create_profile(profile_data)
    session_id = profile.session_id
    print(f"✅ Profile created with session ID: {session_id[:8]}...")
    print(f"   Name: {profile.profile_data.name}")
    print(f"   Email: {profile.profile_data.email}")
    print(f"   Created: {profile.created_at}")
    
    # Step 2: Retrieve profile
    print("\n🔍 Retrieving profile from session...")
    retrieved_profile = await service.get_profile(session_id)
    if retrieved_profile:
        print("✅ Profile retrieved successfully")
        print(f"   Skills count: {len(retrieved_profile.profile_data.skills)}")
        print(f"   Experience count: {len(retrieved_profile.profile_data.experience)}")
    
    # Step 3: Update profile
    print("\n✏️  Updating profile information...")
    updates = {
        "location": "San Francisco, CA",
        "summary": "Passionate software engineer with 3+ years of experience, now based in San Francisco"
    }
    updated_profile = await service.update_profile(session_id, updates)
    if updated_profile:
        print("✅ Profile updated successfully")
        print(f"   New location: {updated_profile.profile_data.location}")
        print(f"   Updated: {updated_profile.updated_at}")
    
    # Step 4: Generate resume template
    print("\n📄 Generating professional resume template...")
    resume = await service.generate_base_resume(session_id)
    if resume:
        print("✅ Resume template generated successfully")
        print("\n📋 Resume Structure:")
        print(f"   Personal Info: ✓")
        print(f"   Summary: {len(resume['summary'])} characters")
        print(f"   Education: {len(resume['education'])} entries")
        print(f"   Experience: {len(resume['experience'])} entries")
        print(f"   Skills: {len(resume['skills']['technical'])} technical, {len(resume['skills']['soft'])} soft")
        print(f"   Projects: {len(resume['projects'])} entries")
        print(f"   Hobbies: {len(resume['hobbies'])} entries")
        print(f"   Awards: {len(resume['awards'])} entries")
        
        # Show sample content
        print("\n📝 Sample Resume Content:")
        print(f"   Name: {resume['personal_info']['name']}")
        print(f"   Location: {resume['personal_info']['location']}")
        print(f"   Summary: {resume['summary'][:100]}...")
        
        if resume['experience']:
            latest_job = resume['experience'][0]
            print(f"   Latest Role: {latest_job['title']} at {latest_job['company']}")
            print(f"   Key Achievement: {latest_job['achievements'][0]}")
        
        print(f"   Top Skills: {', '.join(resume['skills']['technical'][:3])}")
    
    # Step 5: Demonstrate session extension
    print("\n⏰ Extending session TTL...")
    extended = await service.extend_session(session_id)
    if extended:
        print("✅ Session extended successfully")
    
    # Step 6: Validate new profile data
    print("\n🔍 Demonstrating profile validation...")
    new_profile_data = {
        "name": "Bob Smith",
        "email": "bob.smith@example.com",
        "phone": "555-987-6543",
        "location": "Portland, OR"
    }
    
    try:
        validated = await service.validate_profile_data(new_profile_data)
        print("✅ Profile data validation successful")
        print(f"   Validated name: {validated.name}")
    except Exception as e:
        print(f"❌ Validation failed: {e}")
    
    # Step 7: Export resume as JSON for demonstration
    print("\n💾 Exporting resume data...")
    if resume:
        # Save to file for demonstration
        with open('sample_resume.json', 'w') as f:
            json.dump(resume, f, indent=2, default=str)
        print("✅ Resume exported to 'sample_resume.json'")
    
    # Step 8: Cleanup
    print("\n🧹 Cleaning up...")
    deleted = await service.delete_profile(session_id)
    if deleted:
        print("✅ Profile deleted from session")
    
    # Verify cleanup
    final_check = await service.get_profile(session_id)
    if final_check is None:
        print("✅ Session cleanup verified")
    
    service.cleanup()
    print("✅ Service cleanup completed")
    
    print("\n🎉 Demo completed successfully!")
    print("\nKey Features Demonstrated:")
    print("  ✓ Profile creation with validation")
    print("  ✓ Session-based storage with TTL")
    print("  ✓ Profile updates and retrieval")
    print("  ✓ Professional resume template generation")
    print("  ✓ Automatic summary generation")
    print("  ✓ Skills categorization")
    print("  ✓ Session management and cleanup")
    
    if os.path.exists('sample_resume.json'):
        print(f"\n📄 Check 'sample_resume.json' to see the generated resume structure!")


if __name__ == "__main__":
    asyncio.run(main())