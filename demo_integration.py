#!/usr/bin/env python3
"""
Demo script showing the Resume Optimizer working end-to-end.
This demonstrates the complete user journey from profile creation to resume export.
"""

import os
import asyncio
import json
from datetime import date

# Set test environment
os.environ['GEMINI_API_KEY'] = 'test_api_key_for_demo'
os.environ['TESTING'] = 'true'

async def demo_complete_workflow():
    """Demonstrate the complete Resume Optimizer workflow."""
    
    print("🚀 Resume Optimizer - Complete Workflow Demo")
    print("=" * 60)
    
    # Import services
    from resume_optimizer.services.profile import ProfileService
    from resume_optimizer.services.job_description import JobDescriptionService
    from resume_optimizer.services.optimization import OptimizationService
    from resume_optimizer.services.export import ExportService
    from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill, Project, Award
    from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
    from resume_optimizer.models.optimization import MatchScore
    
    # Initialize services
    profile_service = ProfileService()
    jd_service = JobDescriptionService()
    optimization_service = OptimizationService()
    export_service = ExportService()
    
    try:
        # Step 1: Create a comprehensive user profile
        print("\n📝 Step 1: Creating User Profile")
        print("-" * 40)
        
        profile_data = ProfileData(
            name="Alex Johnson",
            email="alex.johnson@email.com",
            phone="+1-555-123-4567",
            location="San Francisco, CA",
            summary="Passionate software engineer with 3 years of experience in full-stack development",
            linkedin_url="https://linkedin.com/in/alexjohnson",
            github_url="https://github.com/alexjohnson",
            education=[
                Education(
                    degree="Bachelor of Science in Computer Science",
                    institution="University of California, Berkeley",
                    graduation_year=2021,
                    gpa=3.7,
                    relevant_coursework=["Data Structures", "Algorithms", "Web Development", "Database Systems"]
                )
            ],
            experience=[
                WorkExperience(
                    title="Full-Stack Developer",
                    company="TechStart Inc",
                    start_date=date(2021, 6, 1),
                    end_date=date(2024, 1, 1),
                    description="Developed and maintained web applications using modern technologies",
                    achievements=[
                        "Built responsive web applications serving 10,000+ users",
                        "Improved application performance by 35%",
                        "Collaborated with cross-functional teams of 8 members",
                        "Mentored 2 junior developers"
                    ],
                    technologies=["JavaScript", "React", "Node.js", "Python", "PostgreSQL", "AWS"]
                ),
                WorkExperience(
                    title="Software Engineering Intern",
                    company="Innovation Labs",
                    start_date=date(2020, 6, 1),
                    end_date=date(2020, 8, 31),
                    description="Developed features for mobile applications",
                    achievements=[
                        "Implemented user authentication system",
                        "Reduced app crash rate by 20%"
                    ],
                    technologies=["React Native", "Firebase", "JavaScript"]
                )
            ],
            projects=[
                Project(
                    name="Task Management Platform",
                    description="Full-stack web application for team collaboration and task tracking",
                    technologies=["React", "Express.js", "MongoDB", "Socket.io"],
                    start_date=date(2023, 1, 1),
                    end_date=date(2023, 6, 30),
                    url="https://github.com/alexjohnson/task-manager",
                    achievements=["Real-time collaboration features", "Supports 500+ concurrent users", "Mobile responsive design"]
                ),
                Project(
                    name="E-commerce Analytics Dashboard",
                    description="Data visualization dashboard for e-commerce metrics",
                    technologies=["Python", "Django", "D3.js", "PostgreSQL"],
                    start_date=date(2022, 9, 1),
                    end_date=date(2022, 12, 31),
                    url="https://github.com/alexjohnson/ecommerce-dashboard",
                    achievements=["Interactive data visualizations", "Real-time metrics tracking"]
                )
            ],
            skills=[
                Skill(name="JavaScript", category="technical", proficiency="advanced", years_experience=3),
                Skill(name="Python", category="technical", proficiency="intermediate", years_experience=2),
                Skill(name="React", category="technical", proficiency="advanced", years_experience=3),
                Skill(name="Node.js", category="technical", proficiency="intermediate", years_experience=2),
                Skill(name="PostgreSQL", category="technical", proficiency="intermediate", years_experience=2),
                Skill(name="AWS", category="technical", proficiency="beginner", years_experience=1),
                Skill(name="Communication", category="soft", proficiency="advanced"),
                Skill(name="Problem Solving", category="soft", proficiency="expert"),
                Skill(name="Team Collaboration", category="soft", proficiency="advanced"),
                Skill(name="Leadership", category="soft", proficiency="intermediate")
            ],
            hobbies=["Open source contributing", "Rock climbing", "Photography", "Tech meetups"],
            awards=[
                Award(
                    name="Employee of the Quarter Q3 2023",
                    issuer="TechStart Inc",
                    date_received=date(2023, 9, 30),
                    description="Recognition for outstanding performance and innovation"
                ),
                Award(
                    name="Best Capstone Project 2021",
                    issuer="UC Berkeley Computer Science Department",
                    date_received=date(2021, 5, 15),
                    description="Awarded for exceptional senior project in machine learning"
                )
            ]
        )
        
        # Create profile
        profile = await profile_service.create_profile(profile_data)
        print(f"✅ Profile created for {profile.profile_data.name}")
        print(f"   Session ID: {profile.session_id}")
        
        # Step 2: Process a job description
        print("\n💼 Step 2: Processing Job Description")
        print("-" * 40)
        
        job_description_text = """
        Senior Full-Stack Developer - Remote
        
        We are seeking a talented Senior Full-Stack Developer to join our growing engineering team. 
        The ideal candidate will have strong experience in modern web technologies and a passion for 
        building scalable, user-friendly applications.
        
        Key Requirements:
        • 4+ years of experience in full-stack web development
        • Expert knowledge of JavaScript, React, and Node.js
        • Experience with cloud platforms (AWS, Azure, or GCP)
        • Strong understanding of database design and optimization
        • Experience with microservices architecture
        • Excellent problem-solving and communication skills
        • Leadership experience and ability to mentor junior developers
        
        Preferred Qualifications:
        • Experience with TypeScript and modern build tools
        • Knowledge of containerization (Docker, Kubernetes)
        • Experience with CI/CD pipelines
        • Open source contributions
        • Bachelor's degree in Computer Science or related field
        
        What We Offer:
        • Competitive salary and equity package
        • Flexible remote work environment
        • Professional development opportunities
        • Health, dental, and vision insurance
        • Unlimited PTO policy
        """
        
        job_description = await jd_service.process_text_input(
            text=job_description_text,
            title="Senior Full-Stack Developer",
            company="TechCorp Solutions"
        )
        
        print(f"✅ Job description processed: {job_description.title}")
        print(f"   Company: {job_description.company}")
        
        # Step 3: Create ideal candidate profile (simulating AI analysis)
        print("\n🤖 Step 3: Analyzing Job Requirements")
        print("-" * 40)
        
        # Create a realistic ideal candidate based on the job description
        ideal_candidate = IdealCandidate(
            required_skills=[
                SkillRequirement(
                    name="JavaScript",
                    category="technical",
                    proficiency_level="expert",
                    years_required=4,
                    is_mandatory=True
                ),
                SkillRequirement(
                    name="React",
                    category="technical",
                    proficiency_level="expert",
                    years_required=4,
                    is_mandatory=True
                ),
                SkillRequirement(
                    name="Node.js",
                    category="technical",
                    proficiency_level="advanced",
                    years_required=3,
                    is_mandatory=True
                ),
                SkillRequirement(
                    name="AWS",
                    category="technical",
                    proficiency_level="intermediate",
                    years_required=2,
                    is_mandatory=True
                ),
                SkillRequirement(
                    name="TypeScript",
                    category="technical",
                    proficiency_level="intermediate",
                    years_required=2,
                    is_mandatory=False
                ),
                SkillRequirement(
                    name="Docker",
                    category="technical",
                    proficiency_level="intermediate",
                    years_required=1,
                    is_mandatory=False
                ),
                SkillRequirement(
                    name="Leadership",
                    category="soft",
                    proficiency_level="advanced",
                    is_mandatory=True
                ),
                SkillRequirement(
                    name="Communication",
                    category="soft",
                    proficiency_level="advanced",
                    is_mandatory=True
                )
            ],
            preferred_education=[],
            experience_requirements=ExperienceRequirement(
                min_years_total=4,
                min_years_relevant=3,
                leadership_required=True,
                industry_experience=["Technology", "Software Development"],
                role_types=["Full-Stack Developer", "Senior Developer"]
            ),
            personality_traits=["problem-solving", "collaborative", "innovative"],
            cultural_fit_indicators=["remote work experience", "open source contributions", "continuous learning"],
            quantified_outcomes=[
                "improve application performance by 30%",
                "mentor junior developers",
                "build scalable applications serving thousands of users"
            ],
            confidence_score=0.92
        )
        
        print(f"✅ Ideal candidate profile created")
        print(f"   Required skills: {len(ideal_candidate.required_skills)}")
        print(f"   Confidence score: {ideal_candidate.confidence_score:.1%}")
        
        # Step 4: Compare profile to ideal candidate
        print("\n📊 Step 4: Comparing Profile to Job Requirements")
        print("-" * 40)
        
        comparison = await optimization_service.compare_profile_to_ideal(
            profile_data, 
            ideal_candidate
        )
        
        print(f"✅ Profile comparison completed")
        print(f"   Matching skills: {len(comparison.matching_skills)}")
        print(f"   Missing skills: {len(comparison.missing_skills)}")
        print(f"   Total gaps identified: {comparison.total_gaps}")
        print(f"   Total strengths: {comparison.total_strengths}")
        
        if comparison.matching_skills:
            print(f"   Strong matches: {', '.join(comparison.matching_skills[:3])}")
        if comparison.missing_skills:
            print(f"   Areas to improve: {', '.join(comparison.missing_skills[:3])}")
        
        # Step 5: Calculate match score
        print("\n🎯 Step 5: Calculating Match Score")
        print("-" * 40)
        
        match_score = await optimization_service.calculate_match_score(comparison)
        
        print(f"✅ Match score calculated: {match_score.overall_score:.1f}%")
        print(f"   Match quality: {match_score.match_quality}")
        print(f"   Skills score: {match_score.skills_score:.1f}%")
        print(f"   Experience score: {match_score.experience_score:.1f}%")
        print(f"   Education score: {match_score.education_score:.1f}%")
        
        # Step 6: Generate optimization recommendations
        print("\n💡 Step 6: Generating Optimization Recommendations")
        print("-" * 40)
        
        recommendations = await optimization_service.generate_recommendations(
            comparison,
            profile_data,
            ideal_candidate
        )
        
        print(f"✅ Generated {len(recommendations)} recommendations")
        
        for i, rec in enumerate(recommendations[:3], 1):  # Show top 3
            print(f"   {i}. {rec.description}")
            print(f"      Priority: {rec.priority}, Impact: {rec.impact_score:.1f}/10")
        
        # Step 7: Apply optimizations (simulate)
        print("\n⚡ Step 7: Applying Optimizations")
        print("-" * 40)
        
        # For demo, we'll create a mock optimized profile
        optimized_profile_data = profile_data.model_copy()
        
        # Add TypeScript and Docker skills based on recommendations
        optimized_profile_data.skills.extend([
            Skill(name="TypeScript", category="technical", proficiency="intermediate", years_experience=1),
            Skill(name="Docker", category="technical", proficiency="beginner", years_experience=1)
        ])
        
        # Update summary to highlight leadership
        optimized_profile_data.summary = "Passionate software engineer with 3 years of experience in full-stack development and proven leadership in mentoring junior developers"
        
        # Create optimized profile object
        from resume_optimizer.models.optimization import OptimizedProfile
        
        # Calculate improved match score
        improved_comparison = await optimization_service.compare_profile_to_ideal(
            optimized_profile_data, 
            ideal_candidate
        )
        improved_match_score = await optimization_service.calculate_match_score(improved_comparison)
        
        optimized_profile = OptimizedProfile(
            original_profile=profile_data,
            optimized_profile=optimized_profile_data,
            applied_recommendations=recommendations[:2],  # Top 2 applied
            match_score_before=match_score,
            match_score_after=improved_match_score,
            optimization_timestamp="2024-01-15T10:30:00Z"
        )
        
        improvement = optimized_profile.overall_improvement
        print(f"✅ Optimizations applied")
        print(f"   Match score improved by: {improvement:.1f} percentage points")
        print(f"   New overall score: {improved_match_score.overall_score:.1f}%")
        print(f"   Applied {len(optimized_profile.applied_recommendations)} recommendations")
        
        # Step 8: Generate resume exports
        print("\n📄 Step 8: Generating Resume Exports")
        print("-" * 40)
        
        # Generate JSON export
        json_export = await export_service.generate_json(optimized_profile)
        print(f"✅ JSON export generated (contains profile and optimization data)")
        
        # Generate PDF (mock)
        try:
            pdf_content = await export_service.generate_pdf(optimized_profile, template="professional")
            print(f"✅ PDF export generated ({len(pdf_content)} bytes)")
        except Exception as e:
            print(f"⚠️  PDF generation skipped (requires additional dependencies): {str(e)[:50]}...")
        
        # Get available templates
        templates = await export_service.get_available_templates()
        print(f"✅ Available templates: {', '.join(templates)}")
        
        # Step 9: Final summary
        print("\n🎉 Step 9: Workflow Complete!")
        print("-" * 40)
        
        print(f"✅ Profile created and optimized for {profile_data.name}")
        print(f"✅ Job match score: {match_score.overall_score:.1f}% → {improved_match_score.overall_score:.1f}%")
        print(f"✅ Improvement: +{improvement:.1f} percentage points")
        print(f"✅ Resume exported in multiple formats")
        print(f"✅ Ready for job application!")
        
        # Show key metrics
        print(f"\n📈 Key Metrics:")
        print(f"   • Original skills: {len(profile_data.skills)}")
        print(f"   • Optimized skills: {len(optimized_profile_data.skills)}")
        print(f"   • Experience years: {len(profile_data.experience)} positions")
        print(f"   • Projects: {len(profile_data.projects)}")
        print(f"   • Awards: {len(profile_data.awards)}")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        profile_service.cleanup()
        print(f"\n🧹 Cleanup completed")

def main():
    """Run the demo."""
    try:
        asyncio.run(demo_complete_workflow())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")
    except Exception as e:
        print(f"\nDemo failed with error: {e}")

if __name__ == "__main__":
    main()