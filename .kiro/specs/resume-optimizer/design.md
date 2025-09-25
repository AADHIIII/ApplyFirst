# Design Document

## Overview

The Next-Gen Resume Optimizer is a web-based platform that enables job seekers to rapidly create targeted, professional resumes optimized for specific job descriptions. The system leverages AI-powered analysis through the Gemini API to understand job requirements and provide intelligent optimization suggestions, delivering a complete, shareable resume within 5 minutes.

The platform follows a modular, server-side architecture with session-based storage, ensuring privacy while maintaining speed and reliability. The design prioritizes user experience with real-time feedback, instant formatting, and immediate export capabilities.

## Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[Web Interface]
        Form[Personal Details Form]
        JDInput[Job Description Input]
        Preview[Resume Preview]
        Export[Export & Share]
    end
    
    subgraph "API Layer"
        Router[FastAPI Router]
        Auth[API Key Validation]
        RateLimit[Rate Limiting]
    end
    
    subgraph "Core Services"
        ProfileSvc[Profile Service]
        JDSvc[Job Description Service]
        AnalysisSvc[Analysis Service]
        OptimizationSvc[Optimization Service]
        ExportSvc[Export Service]
    end
    
    subgraph "External Services"
        Gemini[Gemini API]
        WebScraper[Web Scraping]
    end
    
    subgraph "Data Layer"
        SessionStore[Session Storage]
        Templates[Resume Templates]
        Cache[Response Cache]
    end
    
    UI --> Router
    Router --> ProfileSvc
    Router --> JDSvc
    Router --> AnalysisSvc
    Router --> OptimizationSvc
    Router --> ExportSvc
    
    JDSvc --> WebScraper
    AnalysisSvc --> Gemini
    OptimizationSvc --> Gemini
    
    ProfileSvc --> SessionStore
    AnalysisSvc --> Cache
    ExportSvc --> Templates
```

### Technology Stack

- **Backend Framework**: FastAPI for high-performance async API
- **AI Integration**: Google Gemini API (gemini-1.5-pro)
- **Web Scraping**: httpx + BeautifulSoup4 + readability-lxml
- **Data Processing**: Pydantic for validation, rapidfuzz for matching
- **Storage**: Session-based with optional Redis for scaling
- **Export**: ReportLab for PDF generation, Jinja2 for templates
- **Frontend**: Modern JavaScript with real-time updates

## Components and Interfaces

### 1. Profile Service (`services/profile.py`)

**Purpose**: Manages user profile data and resume template generation

**Key Methods**:
```python
class ProfileService:
    async def create_profile(self, profile_data: ProfileData) -> Profile
    async def update_profile(self, session_id: str, updates: dict) -> Profile
    async def get_profile(self, session_id: str) -> Optional[Profile]
    async def generate_base_resume(self, profile: Profile) -> ResumeTemplate
```

**Responsibilities**:
- Validate and store user input data
- Generate professional resume templates
- Manage session-based profile storage
- Handle profile updates and modifications

### 2. Job Description Service (`services/job_description.py`)

**Purpose**: Processes job description input from text or URLs

**Key Methods**:
```python
class JobDescriptionService:
    async def process_text_input(self, text: str) -> JobDescription
    async def process_url_input(self, url: str) -> JobDescription
    async def extract_from_url(self, url: str) -> str
    async def parse_job_description(self, text: str) -> ParsedJobDescription
```

**Responsibilities**:
- Extract job descriptions from URLs using web scraping
- Parse and clean job description text
- Identify key sections (requirements, responsibilities, qualifications)
- Handle extraction failures with fallback options

### 3. Analysis Service (`services/analysis.py`)

**Purpose**: AI-powered job description analysis using Gemini API

**Key Methods**:
```python
class AnalysisService:
    async def analyze_job_description(self, jd: JobDescription) -> IdealCandidate
    async def generate_candidate_profile(self, jd_text: str) -> CandidateProfile
    async def extract_requirements(self, jd_text: str) -> Requirements
    async def identify_keywords(self, jd_text: str) -> List[str]
```

**Responsibilities**:
- Send job descriptions to Gemini API for analysis
- Generate structured "ideal candidate" profiles
- Extract skills, experience, and qualification requirements
- Handle API errors and implement retry logic

### 4. Optimization Service (`services/optimization.py`)

**Purpose**: Compares profiles against ideal candidates and generates recommendations

**Key Methods**:
```python
class OptimizationService:
    async def compare_profile_to_ideal(self, profile: Profile, ideal: IdealCandidate) -> Comparison
    async def calculate_match_score(self, comparison: Comparison) -> MatchScore
    async def generate_recommendations(self, comparison: Comparison) -> List[Recommendation]
    async def apply_optimizations(self, profile: Profile, recommendations: List[Recommendation]) -> OptimizedProfile
```

**Responsibilities**:
- Perform gap analysis between user profile and ideal candidate
- Calculate match scores with category breakdowns
- Generate top 5 most impactful recommendations
- Apply optimizations to create targeted resume

### 5. Export Service (`services/export.py`)

**Purpose**: Generates final resume outputs in multiple formats

**Key Methods**:
```python
class ExportService:
    async def generate_pdf(self, optimized_profile: OptimizedProfile) -> bytes
    async def generate_json(self, optimized_profile: OptimizedProfile) -> dict
    async def create_shareable_link(self, resume_data: dict) -> str
    async def send_email(self, resume_pdf: bytes, recipient: str) -> bool
```

**Responsibilities**:
- Generate professional PDF resumes using templates
- Create JSON exports for data portability
- Generate shareable links for quick distribution
- Handle direct email sending to recruiters

## Data Models

### Core Models

```python
class ProfileData(BaseModel):
    name: str
    email: str
    phone: str
    location: str
    education: List[Education]
    experience: List[WorkExperience]
    projects: List[Project]
    skills: List[Skill]
    hobbies: List[str]
    awards: List[Award]

class JobDescription(BaseModel):
    title: str
    company: str
    raw_text: str
    extracted_text: str
    source_url: Optional[str]
    parsed_sections: ParsedSections

class IdealCandidate(BaseModel):
    required_skills: List[SkillRequirement]
    preferred_education: List[EducationRequirement]
    experience_requirements: ExperienceRequirement
    ideal_projects: List[ProjectType]
    personality_traits: List[str]
    cultural_fit_indicators: List[str]
    quantified_outcomes: List[str]

class MatchScore(BaseModel):
    overall_score: float
    skills_score: float
    education_score: float
    experience_score: float
    projects_score: float
    breakdown: Dict[str, float]

class Recommendation(BaseModel):
    category: str  # skills, experience, projects, summary
    priority: int  # 1-5, with 1 being highest
    action: str    # add, modify, remove, emphasize
    description: str
    specific_text: Optional[str]
    impact_score: float
```

### Supporting Models

```python
class Education(BaseModel):
    degree: str
    institution: str
    graduation_year: int
    gpa: Optional[float]
    relevant_coursework: List[str]

class WorkExperience(BaseModel):
    title: str
    company: str
    start_date: date
    end_date: Optional[date]
    description: str
    achievements: List[str]
    technologies: List[str]

class Skill(BaseModel):
    name: str
    category: str  # technical, soft, language
    proficiency: str  # beginner, intermediate, advanced, expert
    years_experience: Optional[int]
```

## Error Handling

### API Error Management

```python
class GeminiAPIHandler:
    async def handle_api_call(self, prompt: str) -> dict:
        try:
            response = await self.client.generate_content(prompt)
            return response
        except RateLimitError:
            await self.implement_backoff()
            return await self.retry_with_delay()
        except AuthenticationError:
            raise ConfigurationError("Invalid Gemini API key")
        except QuotaExceededError:
            return await self.fallback_to_template_analysis()
```

### Web Scraping Error Handling

```python
class URLExtractionHandler:
    async def extract_with_fallback(self, url: str) -> str:
        try:
            return await self.primary_extraction(url)
        except HTTPError:
            return await self.fallback_extraction(url)
        except TimeoutError:
            raise ExtractionError("URL extraction timed out")
        except Exception:
            raise ExtractionError("Manual text input required")
```

### User Experience Error Handling

- **Graceful Degradation**: If AI analysis fails, provide template-based recommendations
- **Clear Error Messages**: User-friendly error descriptions with actionable next steps
- **Retry Mechanisms**: Automatic retries for transient failures
- **Fallback Options**: Manual text input when URL extraction fails

## Testing Strategy

### Unit Testing

```python
# Test AI analysis with mock responses
async def test_job_description_analysis():
    mock_gemini_response = {...}
    analysis_service = AnalysisService(mock_client)
    result = await analysis_service.analyze_job_description(sample_jd)
    assert result.required_skills is not None

# Test optimization recommendations
async def test_optimization_recommendations():
    profile = create_sample_profile()
    ideal = create_sample_ideal_candidate()
    recommendations = await optimization_service.generate_recommendations(profile, ideal)
    assert len(recommendations) <= 5
    assert all(r.priority >= 1 for r in recommendations)
```

### Integration Testing

```python
# Test complete workflow
async def test_end_to_end_optimization():
    # Create profile
    profile = await profile_service.create_profile(sample_data)
    
    # Process job description
    jd = await jd_service.process_text_input(sample_jd_text)
    
    # Analyze and optimize
    ideal = await analysis_service.analyze_job_description(jd)
    optimized = await optimization_service.optimize_profile(profile, ideal)
    
    # Export
    pdf = await export_service.generate_pdf(optimized)
    assert len(pdf) > 0
```

### Performance Testing

- **Speed Requirements**: Complete workflow under 5 minutes
- **API Response Times**: Gemini API calls under 30 seconds
- **Concurrent Users**: Support for multiple simultaneous sessions
- **Memory Usage**: Efficient session storage management

### API Testing

```python
# Test Gemini API integration
async def test_gemini_api_integration():
    client = GeminiClient(api_key=test_key)
    response = await client.analyze_job_description(sample_jd)
    assert response.status_code == 200
    assert "required_skills" in response.json()

# Test rate limiting handling
async def test_rate_limit_handling():
    # Simulate rate limit scenario
    with mock_rate_limit():
        result = await analysis_service.analyze_job_description(jd)
        assert result is not None  # Should handle gracefully
```

## Performance Considerations

### Response Time Optimization

- **Async Processing**: All I/O operations use async/await patterns
- **Parallel Processing**: Simultaneous API calls where possible
- **Caching Strategy**: Cache Gemini API responses for similar job descriptions
- **Connection Pooling**: Reuse HTTP connections for web scraping

### Scalability Design

- **Session Management**: Efficient session storage with TTL
- **Resource Limits**: Configure max concurrent requests and timeouts
- **Memory Management**: Clean up session data after export
- **API Quota Management**: Monitor and manage Gemini API usage

### User Experience Optimization

- **Real-time Updates**: WebSocket connections for live progress updates
- **Progressive Loading**: Show results as they become available
- **Optimistic UI**: Update interface before server confirmation
- **Error Recovery**: Seamless retry mechanisms for failed operations