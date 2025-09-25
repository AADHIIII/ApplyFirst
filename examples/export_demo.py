#!/usr/bin/env python3
"""
Demo script for the Export Service functionality.

This script demonstrates:
1. PDF generation from optimized profiles
2. JSON export functionality
3. HTML preview generation
4. Shareable link creation
5. Template validation and selection

Run this script to see the export service in action.
"""

import asyncio
import json
from datetime import date, datetime
from pathlib import Path

# Add the parent directory to the path so we can import our modules
import sys
sys.path.append(str(Path(__file__).parent.parent))

from resume_optimizer.services.export import ExportService
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Project, Skill, Award
from resume_optimizer.models.optimization import OptimizedProfile, MatchScore, Recommendation


def create_sample_profile() -> ProfileData:
    """Create a sample profile for demonstration."""
    return ProfileData(
        name="Alice Johnson",
        email="alice.johnson@example.com",
        phone="555-987-6543",
        location="Seattle, WA",
        summary="Experienced full-stack developer with expertise in Python, React, and cloud technologies. Passionate about building scalable applications and leading development teams.",
        linkedin_url="https://linkedin.com/in/alicejohnson",
        github_url="https://github.com/alicejohnson",
        portfolio_url="https://alicejohnson.dev",
        education=[
            Education(
                degree="Master of Science in Computer Science",
                institution="University of Washington",
                graduation_year=2020,
                gpa=3.9,
                relevant_coursework=["Machine Learning", "Distributed Systems", "Software Architecture"]
            ),
            Education(
                degree="Bachelor of Science in Software Engineering",
                institution="Seattle University",
                graduation_year=2018,
                gpa=3.7,
                relevant_coursework=["Data Structures", "Algorithms", "Database Systems"]
            )
        ],
        experience=[
            WorkExperience(
                title="Senior Full-Stack Developer",
                company="TechFlow Inc.",
                start_date=date(2022, 3, 1),
                end_date=None,
                description="Lead development of microservices architecture serving 1M+ users. Architect and implement scalable web applications using React, Node.js, and AWS services.",
                achievements=[
                    "Reduced application load time by 60% through optimization",
                    "Led team of 8 developers across 3 product lines",
                    "Implemented CI/CD pipeline reducing deployment time by 80%",
                    "Mentored 5 junior developers, 3 received promotions"
                ],
                technologies=["React", "Node.js", "TypeScript", "AWS", "Docker", "Kubernetes"]
            ),
            WorkExperience(
                title="Full-Stack Developer",
                company="StartupXYZ",
                start_date=date(2020, 6, 1),
                end_date=date(2022, 2, 28),
                description="Developed and maintained web applications for e-commerce platform. Collaborated with product team to implement new features and improve user experience.",
                achievements=[
                    "Built real-time inventory management system",
                    "Increased conversion rate by 25% through UX improvements",
                    "Implemented automated testing reducing bugs by 40%"
                ],
                technologies=["Python", "Django", "React", "PostgreSQL", "Redis"]
            ),
            WorkExperience(
                title="Software Engineering Intern",
                company="Microsoft",
                start_date=date(2019, 6, 1),
                end_date=date(2019, 8, 31),
                description="Worked on Azure DevOps team developing CI/CD pipeline features. Contributed to open-source projects and internal tooling.",
                achievements=[
                    "Implemented feature used by 10,000+ developers",
                    "Contributed to 3 open-source repositories"
                ],
                technologies=["C#", ".NET Core", "Azure", "Git"]
            )
        ],
        projects=[
            Project(
                name="EcoTracker - Sustainability App",
                description="Full-stack mobile and web application helping users track their carbon footprint and discover eco-friendly alternatives. Features real-time data visualization and social sharing.",
                technologies=["React Native", "Node.js", "MongoDB", "Chart.js", "AWS Lambda"],
                url="https://github.com/alicejohnson/ecotracker",
                start_date=date(2021, 1, 1),
                end_date=date(2021, 8, 1),
                achievements=[
                    "5,000+ active users within first 6 months",
                    "Featured in 'Top 10 Sustainability Apps' by EcoMagazine",
                    "Reduced average user carbon footprint by 15%"
                ]
            ),
            Project(
                name="DevTools Dashboard",
                description="Open-source developer productivity dashboard integrating GitHub, Jira, and Slack APIs. Provides real-time insights into development metrics and team performance.",
                technologies=["Vue.js", "Python", "FastAPI", "PostgreSQL", "Docker"],
                url="https://github.com/alicejohnson/devtools-dashboard",
                start_date=date(2020, 9, 1),
                end_date=date(2021, 3, 1),
                achievements=[
                    "500+ GitHub stars and 50+ contributors",
                    "Adopted by 20+ development teams",
                    "Improved team productivity metrics by 30%"
                ]
            ),
            Project(
                name="AI-Powered Code Review Assistant",
                description="Machine learning tool that analyzes code quality and suggests improvements. Uses natural language processing to provide contextual feedback on pull requests.",
                technologies=["Python", "TensorFlow", "NLP", "GitHub API", "Flask"],
                url="https://github.com/alicejohnson/ai-code-reviewer",
                start_date=date(2022, 1, 1),
                end_date=date(2022, 6, 1),
                achievements=[
                    "Reduced code review time by 40%",
                    "Detected 95% of common code issues automatically",
                    "Integrated with 15+ repositories"
                ]
            )
        ],
        skills=[
            # Technical Skills
            Skill(name="Python", category="technical", proficiency="expert", years_experience=6),
            Skill(name="JavaScript", category="technical", proficiency="expert", years_experience=5),
            Skill(name="TypeScript", category="technical", proficiency="advanced", years_experience=4),
            Skill(name="React", category="technical", proficiency="expert", years_experience=4),
            Skill(name="Node.js", category="technical", proficiency="advanced", years_experience=4),
            Skill(name="AWS", category="technical", proficiency="advanced", years_experience=3),
            Skill(name="Docker", category="technical", proficiency="advanced", years_experience=3),
            Skill(name="Kubernetes", category="technical", proficiency="intermediate", years_experience=2),
            Skill(name="PostgreSQL", category="technical", proficiency="advanced", years_experience=4),
            Skill(name="MongoDB", category="technical", proficiency="intermediate", years_experience=3),
            Skill(name="Machine Learning", category="technical", proficiency="intermediate", years_experience=2),
            Skill(name="TensorFlow", category="technical", proficiency="intermediate", years_experience=2),
            
            # Soft Skills
            Skill(name="Leadership", category="soft", proficiency="advanced", years_experience=3),
            Skill(name="Team Management", category="soft", proficiency="advanced", years_experience=3),
            Skill(name="Mentoring", category="soft", proficiency="advanced", years_experience=4),
            Skill(name="Public Speaking", category="soft", proficiency="intermediate", years_experience=2),
            Skill(name="Project Management", category="soft", proficiency="advanced", years_experience=4),
            
            # Languages
            Skill(name="English", category="language", proficiency="expert"),
            Skill(name="Spanish", category="language", proficiency="intermediate"),
            Skill(name="French", category="language", proficiency="beginner")
        ],
        awards=[
            Award(
                name="Employee of the Year",
                issuer="TechFlow Inc.",
                date_received=date(2023, 12, 1),
                description="Recognized for exceptional leadership and technical contributions leading to 40% improvement in team productivity"
            ),
            Award(
                name="Best Innovation Award",
                issuer="Seattle Tech Conference",
                date_received=date(2022, 10, 15),
                description="Awarded for AI-Powered Code Review Assistant project"
            ),
            Award(
                name="Open Source Contributor Award",
                issuer="GitHub",
                date_received=date(2021, 6, 1),
                description="Recognized for significant contributions to open-source community"
            )
        ],
        hobbies=[
            "Rock Climbing", "Photography", "Sustainable Living", "Tech Blogging", 
            "Volunteer Coding Instructor", "Board Games", "Hiking"
        ]
    )


def create_sample_optimized_profile(profile: ProfileData) -> OptimizedProfile:
    """Create a sample optimized profile for demonstration."""
    
    # Create match scores
    before_score = MatchScore(
        overall_score=78.0,
        skills_score=85.0,
        education_score=90.0,
        experience_score=75.0,
        projects_score=70.0,
        points_earned=78.0,
        breakdown={
            "technical_skills": 85.0,
            "soft_skills": 70.0,
            "experience_match": 75.0,
            "education_match": 90.0,
            "project_relevance": 70.0
        }
    )
    
    after_score = MatchScore(
        overall_score=92.0,
        skills_score=95.0,
        education_score=90.0,
        experience_score=90.0,
        projects_score=88.0,
        points_earned=92.0,
        breakdown={
            "technical_skills": 95.0,
            "soft_skills": 85.0,
            "experience_match": 90.0,
            "education_match": 90.0,
            "project_relevance": 88.0
        }
    )
    
    # Create recommendations
    recommendations = [
        Recommendation(
            category="summary",
            priority=1,
            action="modify",
            description="Emphasize cloud architecture and microservices expertise in summary",
            specific_text="Add 'cloud architecture' and 'microservices' keywords",
            impact_score=9.0,
            reasoning="Job description heavily emphasizes cloud and microservices experience",
            section_target="summary",
            difficulty="easy",
            examples=["Experienced in designing cloud-native microservices architectures"]
        ),
        Recommendation(
            category="skills",
            priority=1,
            action="add",
            description="Add Terraform and Infrastructure as Code skills",
            specific_text="Terraform, Infrastructure as Code (IaC), CloudFormation",
            impact_score=8.5,
            reasoning="Job requires DevOps and infrastructure automation skills",
            section_target="skills",
            difficulty="easy",
            examples=["Terraform", "Infrastructure as Code", "CloudFormation"]
        ),
        Recommendation(
            category="experience",
            priority=2,
            action="emphasize",
            description="Highlight scalability achievements and metrics",
            specific_text="Emphasize the 1M+ users and 60% performance improvement",
            impact_score=8.0,
            reasoning="Job values scalability and performance optimization experience",
            section_target="experience",
            difficulty="easy",
            examples=["Serving 1M+ concurrent users", "60% performance improvement"]
        ),
        Recommendation(
            category="projects",
            priority=2,
            action="emphasize",
            description="Highlight AI/ML project more prominently",
            specific_text="Move AI-Powered Code Review Assistant to top of projects list",
            impact_score=7.5,
            reasoning="Job shows interest in AI/ML applications",
            section_target="projects",
            difficulty="easy",
            examples=["AI-powered automation", "Machine learning integration"]
        ),
        Recommendation(
            category="skills",
            priority=3,
            action="add",
            description="Add GraphQL and API design skills",
            specific_text="GraphQL, RESTful API Design, API Gateway",
            impact_score=7.0,
            reasoning="Job mentions API development and integration work",
            section_target="skills",
            difficulty="moderate",
            examples=["GraphQL", "API Gateway", "RESTful Services"]
        )
    ]
    
    # Create optimized profile with enhanced summary
    optimized_profile = profile.model_copy()
    optimized_profile.summary = "Experienced full-stack developer and cloud architect with expertise in Python, React, and microservices. Proven track record building scalable cloud-native applications serving 1M+ users. Passionate about AI/ML integration, infrastructure automation, and leading high-performance development teams."
    
    return OptimizedProfile(
        original_profile=profile,
        optimized_profile=optimized_profile,
        applied_recommendations=recommendations,
        match_score_before=before_score,
        match_score_after=after_score,
        improvement_summary={
            "overall": 14.0,
            "skills": 10.0,
            "experience": 15.0,
            "projects": 18.0,
            "summary": 20.0
        },
        optimization_timestamp=datetime.now().isoformat(),
        optimization_notes=[
            "Enhanced cloud architecture emphasis",
            "Added DevOps and IaC skills",
            "Highlighted scalability achievements",
            "Promoted AI/ML project visibility",
            "Improved technical keyword density"
        ]
    )


async def demonstrate_export_functionality():
    """Demonstrate all export service functionality."""
    print("🚀 Resume Optimizer Export Service Demo")
    print("=" * 50)
    
    # Create sample data
    print("\n📝 Creating sample profile and optimization data...")
    profile = create_sample_profile()
    optimized_profile = create_sample_optimized_profile(profile)
    
    # Initialize export service with mock settings
    print("🔧 Initializing Export Service...")
    
    # Mock the settings for demo purposes
    from unittest.mock import Mock, patch
    with patch('resume_optimizer.services.export.get_settings') as mock_settings:
        settings_mock = Mock()
        settings_mock.base_url = "http://localhost:8000"
        settings_mock.smtp_server = None  # No email config for demo
        mock_settings.return_value = settings_mock
        
        export_service = ExportService()
        
        # Demonstrate template validation
        print("\n🎨 Available Resume Templates:")
        templates = await export_service.get_available_templates()
        for i, template in enumerate(templates, 1):
            is_valid = await export_service.validate_template(template)
            print(f"  {i}. {template.title()} ({'✅ Valid' if is_valid else '❌ Invalid'})")
        
        # Generate HTML previews for all templates
        print("\n🌐 Generating HTML previews for all templates...")
        output_dir = Path("demo_output")
        output_dir.mkdir(exist_ok=True)
        
        for template in templates:
            print(f"  📄 Generating {template} template...")
            html_content = await export_service.generate_html_preview(
                optimized_profile.optimized_profile, 
                template
            )
            
            # Save HTML file
            html_file = output_dir / f"resume_{template}.html"
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            print(f"     💾 Saved: {html_file}")
        
        # Generate PDF
        print("\n📄 Generating PDF resume...")
        pdf_bytes = await export_service.generate_pdf(optimized_profile, 'professional')
        pdf_file = output_dir / "resume_professional.pdf"
        with open(pdf_file, 'wb') as f:
            f.write(pdf_bytes)
        print(f"  💾 PDF saved: {pdf_file} ({len(pdf_bytes):,} bytes)")
        
        # Generate JSON export
        print("\n📊 Generating JSON export...")
        json_data = await export_service.generate_json(optimized_profile)
        json_file = output_dir / "resume_export.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, default=str)
        print(f"  💾 JSON saved: {json_file}")
        
        # Display JSON structure
        print("\n📋 JSON Export Structure:")
        print(f"  📁 Profile data: {len(json_data['profile'])} fields")
        print(f"  📈 Optimization results: {len(json_data['optimization_results'])} sections")
        print(f"  📊 Match score improvement: {json_data['metadata']['overall_improvement']:.1f} points")
        print(f"  🎯 Recommendations applied: {json_data['metadata']['recommendations_applied']}")
        
        # Create shareable link
        print("\n🔗 Creating shareable link...")
        shareable_url = await export_service.create_shareable_link(json_data, expiry_hours=24)
        print(f"  🌐 Shareable URL: {shareable_url}")
        print(f"  ⏰ Expires in: 24 hours")
        
        # Test retrieving shared data
        link_id = shareable_url.split('/')[-1]
        retrieved_data = await export_service.get_shared_resume(link_id)
        if retrieved_data:
            print(f"  ✅ Link validation: Successfully retrieved shared data")
        else:
            print(f"  ❌ Link validation: Failed to retrieve shared data")
        
        # Display optimization summary
        print("\n📈 Optimization Summary:")
        print(f"  📊 Overall Score: {optimized_profile.match_score_before.overall_score:.1f}% → {optimized_profile.match_score_after.overall_score:.1f}%")
        print(f"  🎯 Improvement: +{optimized_profile.overall_improvement:.1f} points")
        print(f"  🔧 Recommendations Applied: {len(optimized_profile.applied_recommendations)}")
        
        print("\n🏆 Top Applied Recommendations:")
        for i, rec in enumerate(optimized_profile.applied_recommendations[:3], 1):
            print(f"  {i}. {rec.description}")
            print(f"     💪 Impact: {rec.impact_score:.1f}/10 | Priority: {rec.priority}")
        
        # Cleanup demo
        print(f"\n🧹 Cleanup: Removing expired links...")
        export_service.cleanup_expired_links()
        
        print("\n✅ Export Service Demo Complete!")
        print(f"📁 Output files saved to: {output_dir.absolute()}")
        print("\n💡 Next Steps:")
        print("  1. Open the HTML files in your browser to see the resume templates")
        print("  2. Check the PDF file for print-ready resume")
        print("  3. Review the JSON export for data integration")
        print("  4. Use the shareable link for quick resume sharing")


if __name__ == "__main__":
    # Run the demo
    asyncio.run(demonstrate_export_functionality())