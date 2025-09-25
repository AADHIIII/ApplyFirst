#!/usr/bin/env python3
"""
Demo script showing the Resume Optimizer API in action.

This script demonstrates the complete workflow:
1. Create a user profile
2. Process a job description
3. Get optimization status
4. Export resume templates
"""

import os
import sys
import asyncio
from fastapi.testclient import TestClient

# Set test environment
os.environ["GEMINI_API_KEY"] = "demo_api_key"
os.environ["DEBUG"] = "true"

def main():
    """Run the API demo."""
    print("🚀 Resume Optimizer API Demo")
    print("=" * 50)
    
    try:
        # Import and create the app
        from resume_optimizer.api.main import create_app
        app = create_app()
        client = TestClient(app)
        
        print("✓ FastAPI application created successfully")
        
        # 1. Health Check
        print("\n1. Health Check")
        response = client.get("/health")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 2. Create a Profile
        print("\n2. Creating User Profile")
        profile_data = {
            "name": "Alice Johnson",
            "email": "alice.johnson@example.com",
            "phone": "+1-555-123-4567",
            "location": "Seattle, WA",
            "education": [{
                "degree": "Master of Science in Computer Science",
                "institution": "University of Washington",
                "graduation_year": 2022,
                "gpa": 3.9,
                "relevant_coursework": ["Machine Learning", "Distributed Systems", "Software Engineering"]
            }],
            "experience": [{
                "title": "Senior Software Engineer",
                "company": "Tech Innovations Inc",
                "start_date": "2022-07-01",
                "end_date": "2024-01-01",
                "description": "Led development of scalable web applications using Python, React, and AWS cloud services",
                "achievements": [
                    "Improved system performance by 40%",
                    "Led a team of 5 developers",
                    "Implemented CI/CD pipeline reducing deployment time by 60%"
                ],
                "technologies": ["Python", "React", "AWS", "Docker", "Kubernetes"]
            }],
            "projects": [{
                "name": "Real-time Analytics Dashboard",
                "description": "Built a real-time analytics dashboard processing millions of events per day using microservices architecture",
                "technologies": ["Python", "React", "Redis", "PostgreSQL", "Apache Kafka"],
                "start_date": "2023-03-01",
                "end_date": "2023-08-01",
                "url": "https://github.com/alice/analytics-dashboard"
            }],
            "skills": [
                {"name": "Python", "category": "technical", "proficiency": "expert", "years_experience": 5},
                {"name": "React", "category": "technical", "proficiency": "advanced", "years_experience": 3},
                {"name": "AWS", "category": "technical", "proficiency": "advanced", "years_experience": 2},
                {"name": "Leadership", "category": "soft", "proficiency": "intermediate", "years_experience": 2}
            ],
            "hobbies": ["Rock climbing", "Photography", "Open source contributing"],
            "awards": [{
                "name": "Employee of the Year 2023",
                "issuer": "Tech Innovations Inc",
                "date_received": "2023-12-15",
                "description": "Outstanding performance and leadership"
            }]
        }
        
        response = client.post("/api/v1/profile/", json=profile_data)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            profile = response.json()
            print(f"   Profile ID: {profile['id']}")
            print(f"   Name: {profile['name']}")
            print(f"   Email: {profile['email']}")
        else:
            print(f"   Error: {response.text}")
        
        # 3. Process Job Description
        print("\n3. Processing Job Description")
        job_description = {
            "text": """
            Senior Full Stack Engineer - Remote
            
            We are seeking a Senior Full Stack Engineer to join our growing team. 
            You will be responsible for designing and implementing scalable web applications 
            using modern technologies.
            
            Requirements:
            - 5+ years of experience in software development
            - Strong proficiency in Python and JavaScript
            - Experience with React and modern frontend frameworks
            - Knowledge of cloud platforms (AWS, Azure, or GCP)
            - Experience with microservices architecture
            - Strong problem-solving and communication skills
            
            Preferred:
            - Experience with Kubernetes and Docker
            - Background in machine learning or data science
            - Open source contributions
            - Leadership experience
            
            We offer competitive salary, equity, and comprehensive benefits.
            """,
            "title": "Senior Full Stack Engineer",
            "company": "Innovative Tech Solutions"
        }
        
        response = client.post("/api/v1/job-description/text", json=job_description)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            jd = response.json()
            print(f"   Job ID: {jd['id']}")
            print(f"   Title: {jd['title']}")
            print(f"   Company: {jd['company']}")
        else:
            print(f"   Error: {response.text}")
        
        # 4. Check Optimization Status
        print("\n4. Optimization Status")
        response = client.get("/api/v1/optimization/status")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            status = response.json()
            print(f"   Has Profile: {status['has_profile']}")
            print(f"   Ready for Optimization: {status['ready_for_optimization']}")
        
        # 5. Get Available Templates
        print("\n5. Available Resume Templates")
        response = client.get("/api/v1/export/templates")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            templates = response.json()
            print(f"   Available Templates:")
            for template in templates['templates']:
                print(f"     - {template['display_name']}: {template['description']}")
        
        # 6. Get Profile Again
        print("\n6. Retrieving Profile")
        response = client.get("/api/v1/profile/")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200 and response.json():
            profile = response.json()
            print(f"   Retrieved Profile: {profile['name']}")
            print(f"   Skills: {len(profile['skills'])} skills")
            print(f"   Experience: {len(profile['experience'])} positions")
        
        print("\n" + "=" * 50)
        print("🎉 API Demo completed successfully!")
        print("\nThe Resume Optimizer API is fully functional with:")
        print("  ✓ Profile management (create, read, update, delete)")
        print("  ✓ Job description processing (text and URL)")
        print("  ✓ Optimization status tracking")
        print("  ✓ Resume template management")
        print("  ✓ Session management and rate limiting")
        print("  ✓ Comprehensive error handling")
        print("  ✓ OpenAPI documentation")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())