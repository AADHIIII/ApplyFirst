"""Demo script showing how to use the resume optimizer data models."""

from datetime import date
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill, Project
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
from resume_optimizer.models.optimization import MatchScore, Recommendation


def create_sample_profile() -> ProfileData:
    """Create a sample user profile."""
    education = Education(
        degree="Bachelor of Science in Computer Science",
        institution="Stanford University",
        graduation_year=2020,
        gpa=3.8,
        relevant_coursework=["Data Structures", "Algorithms", "Machine Learning"]
    )
    
    experience = WorkExperience(
        title="Software Engineer",
        company="Google",
        start_date=date(2020, 6, 1),
        end_date=date(2023, 5, 31),
        description="Developed scalable web applications using Python and JavaScript",
        achievements=[
            "Improved application performance by 40%",
            "Led a team of 3 junior developers",
            "Implemented CI/CD pipeline reducing deployment time by 60%"
        ],
        technologies=["Python", "JavaScript", "React", "Docker", "Kubernetes"]
    )
    
    project = Project(
        name="E-commerce Platform",
        description="Built a full-stack e-commerce platform with microservices architecture",
        technologies=["Python", "FastAPI", "React", "PostgreSQL", "Redis"],
        start_date=date(2022, 1, 1),
        end_date=date(2022, 6, 30),
        achievements=[
            "Handled 10,000+ concurrent users",
            "Achieved 99.9% uptime",
            "Processed $1M+ in transactions"
        ]
    )
    
    skills = [
        Skill(name="Python", category="technical", proficiency="expert", years_experience=5),
        Skill(name="JavaScript", category="technical", proficiency="advanced", years_experience=4),
        Skill(name="Leadership", category="soft", proficiency="intermediate", years_experience=2),
        Skill(name="Spanish", category="language", proficiency="intermediate")
    ]
    
    profile = ProfileData(
        name="John Doe",
        email="john.doe@email.com",
        phone="(555) 123-4567",
        location="San Francisco, CA",
        education=[education],
        experience=[experience],
        projects=[project],
        skills=skills,
        hobbies=["Rock climbing", "Photography", "Open source contributing"],
        summary="Experienced software engineer with expertise in full-stack development"
    )
    
    return profile


def create_sample_job_description() -> JobDescription:
    """Create a sample job description."""
    raw_text = """
    Senior Software Engineer - Backend
    
    We are looking for a Senior Software Engineer to join our backend team. 
    
    Requirements:
    - 5+ years of experience in software development
    - Strong proficiency in Python and Go
    - Experience with microservices architecture
    - Knowledge of Docker and Kubernetes
    - Experience with cloud platforms (AWS, GCP)
    - Strong problem-solving skills
    - Excellent communication skills
    
    Responsibilities:
    - Design and implement scalable backend services
    - Collaborate with cross-functional teams
    - Mentor junior developers
    - Participate in code reviews
    
    Nice to have:
    - Experience with machine learning
    - Knowledge of DevOps practices
    - Open source contributions
    """
    
    parsed_sections = ParsedSections(
        title="Senior Software Engineer - Backend",
        company="Tech Company Inc",
        requirements=[
            "5+ years of experience in software development",
            "Strong proficiency in Python and Go",
            "Experience with microservices architecture",
            "Knowledge of Docker and Kubernetes"
        ],
        responsibilities=[
            "Design and implement scalable backend services",
            "Collaborate with cross-functional teams",
            "Mentor junior developers"
        ],
        preferred_qualifications=[
            "Experience with machine learning",
            "Knowledge of DevOps practices",
            "Open source contributions"
        ]
    )
    
    job_description = JobDescription(
        title="Senior Software Engineer - Backend",
        company="Tech Company Inc",
        raw_text=raw_text,
        extracted_text=raw_text.strip(),
        parsed_sections=parsed_sections,
        extraction_method="manual"
    )
    
    return job_description


def create_sample_ideal_candidate() -> IdealCandidate:
    """Create a sample ideal candidate profile."""
    required_skills = [
        SkillRequirement(
            name="Python",
            category="technical",
            proficiency_level="expert",
            years_required=5,
            is_mandatory=True
        ),
        SkillRequirement(
            name="Go",
            category="technical", 
            proficiency_level="advanced",
            years_required=3,
            is_mandatory=True
        ),
        SkillRequirement(
            name="Docker",
            category="technical",
            proficiency_level="intermediate",
            years_required=2,
            is_mandatory=True
        )
    ]
    
    experience_req = ExperienceRequirement(
        min_years_total=5,
        min_years_relevant=5,
        industry_experience=["Technology", "Software"],
        role_types=["Backend Engineer", "Software Engineer"],
        leadership_required=True
    )
    
    ideal_candidate = IdealCandidate(
        required_skills=required_skills,
        experience_requirements=experience_req,
        personality_traits=["Problem solver", "Team player", "Self-motivated"],
        cultural_fit_indicators=["Open source contributor", "Continuous learner"],
        quantified_outcomes=[
            "Improve system performance by 30%+",
            "Reduce deployment time significantly",
            "Mentor 2+ junior developers"
        ],
        confidence_score=0.85
    )
    
    return ideal_candidate


def create_sample_match_score() -> MatchScore:
    """Create a sample match score."""
    match_score = MatchScore(
        overall_score=82.5,
        skills_score=85.0,
        education_score=90.0,
        experience_score=80.0,
        projects_score=75.0,
        points_earned=82.5,
        breakdown={
            "python_proficiency": 95.0,
            "leadership_experience": 70.0,
            "microservices_knowledge": 80.0,
            "cloud_experience": 60.0
        }
    )
    
    return match_score


def create_sample_recommendations() -> list[Recommendation]:
    """Create sample optimization recommendations."""
    recommendations = [
        Recommendation(
            category="skills",
            priority=1,
            action="add",
            description="Add Go programming language to your skills section",
            specific_text="Go (Golang) - Intermediate level, 2 years experience",
            impact_score=9.0,
            reasoning="Go is explicitly mentioned as a required skill in the job description",
            section_target="skills",
            difficulty="easy"
        ),
        Recommendation(
            category="experience",
            priority=2,
            action="emphasize",
            description="Highlight your microservices architecture experience more prominently",
            impact_score=8.5,
            reasoning="Microservices experience is a key requirement and you have relevant project experience",
            section_target="experience",
            difficulty="easy"
        ),
        Recommendation(
            category="projects",
            priority=3,
            action="modify",
            description="Add more details about cloud platform usage in your e-commerce project",
            specific_text="Deployed on AWS using ECS and RDS, implemented auto-scaling",
            impact_score=7.5,
            reasoning="Cloud platform experience is mentioned in requirements",
            section_target="projects",
            difficulty="moderate"
        )
    ]
    
    return recommendations


def main():
    """Run the demo."""
    print("=== Resume Optimizer Data Models Demo ===\n")
    
    # Create sample data
    print("1. Creating sample profile...")
    profile = create_sample_profile()
    print(f"   Profile created for: {profile.name}")
    print(f"   Skills: {len(profile.skills)} skills")
    print(f"   Experience: {len(profile.experience)} positions")
    print(f"   Projects: {len(profile.projects)} projects\n")
    
    print("2. Creating sample job description...")
    job_desc = create_sample_job_description()
    print(f"   Job: {job_desc.title}")
    print(f"   Company: {job_desc.company}")
    print(f"   Requirements: {len(job_desc.parsed_sections.requirements)} items")
    print(f"   Responsibilities: {len(job_desc.parsed_sections.responsibilities)} items\n")
    
    print("3. Creating ideal candidate profile...")
    ideal_candidate = create_sample_ideal_candidate()
    print(f"   Required skills: {ideal_candidate.total_required_skills}")
    print(f"   Min years experience: {ideal_candidate.experience_requirements.min_years_total}")
    print(f"   Confidence score: {ideal_candidate.confidence_score}\n")
    
    print("4. Creating match score...")
    match_score = create_sample_match_score()
    print(f"   Overall score: {match_score.overall_score}%")
    print(f"   Grade: {match_score.grade_letter}")
    print(f"   Match quality: {match_score.match_quality}\n")
    
    print("5. Creating optimization recommendations...")
    recommendations = create_sample_recommendations()
    print(f"   Total recommendations: {len(recommendations)}")
    for i, rec in enumerate(recommendations, 1):
        print(f"   {i}. {rec.category.title()}: {rec.description[:50]}...")
        print(f"      Priority: {rec.priority}, Impact: {rec.impact_score}/10\n")
    
    print("6. Testing JSON serialization...")
    profile_json = profile.model_dump()
    print(f"   Profile serialized to JSON ({len(str(profile_json))} characters)")
    
    # Test deserialization
    restored_profile = ProfileData(**profile_json)
    print(f"   Profile restored from JSON: {restored_profile.name}")
    
    print("\n=== Demo completed successfully! ===")


if __name__ == "__main__":
    main()