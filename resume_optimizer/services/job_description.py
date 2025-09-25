"""Job Description Service for processing text and URL inputs."""

import re
import logging
from typing import Optional, Dict, List, Tuple
from urllib.parse import urlparse, urljoin
import asyncio
from datetime import datetime

import httpx
from bs4 import BeautifulSoup, Comment
from readability import Document

from ..models.job_description import JobDescription, ParsedSections, ParsedJobDescription
from .connection_pool import get_connection_pool_manager
from .error_handler import get_error_handler, ErrorContext, FallbackStrategy, with_error_handling
from .logging_service import get_logging_service


logger = logging.getLogger(__name__)


class JobDescriptionService:
    """Service for processing job descriptions from text or URL inputs."""
    
    def __init__(self, timeout: int = 30, max_retries: int = 3):
        """Initialize the service with configuration.
        
        Args:
            timeout: HTTP request timeout in seconds
            max_retries: Maximum number of retry attempts for failed requests
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.pool_manager = get_connection_pool_manager()
        
        # Legacy client for backward compatibility
        self.client = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.client:
            await self.client.aclose()
    
    async def process_text_input(self, text: str, title: str = "", company: str = "") -> JobDescription:
        """Process job description from raw text input.
        
        Args:
            text: Raw job description text
            title: Optional job title
            company: Optional company name
            
        Returns:
            JobDescription object with parsed content
            
        Raises:
            ValueError: If text is too short or invalid
        """
        if not text or len(text.strip()) < 50:
            raise ValueError("Job description text must be at least 50 characters long")
        
        # Clean and normalize the text
        cleaned_text = self._normalize_text(text)
        
        # Parse the job description
        parsed = await self._parse_job_description(cleaned_text)
        
        # Extract title and company if not provided
        if not title and parsed.sections.title:
            title = parsed.sections.title
        if not company and parsed.sections.company:
            company = parsed.sections.company
        
        # Use fallback values if still empty
        title = title or "Job Position"
        company = company or "Company"
        
        return JobDescription(
            title=title,
            company=company,
            raw_text=text,
            extracted_text=cleaned_text,
            source_url=None,
            parsed_sections=parsed.sections,
            extraction_method="manual",
            extraction_success=True,
            processing_notes=[]
        )
    
    @with_error_handling(
        operation="url_extraction",
        fallback_strategy=FallbackStrategy.USER_GUIDANCE,
        max_retries=2
    )
    async def process_url_input(
        self, 
        url: str,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> JobDescription:
        """Process job description from URL input.
        
        Args:
            url: URL to extract job description from
            session_id: Optional session ID for error tracking
            request_id: Optional request ID for error tracking
            
        Returns:
            JobDescription object with extracted and parsed content
            
        Raises:
            ValueError: If URL is invalid
            httpx.HTTPError: If URL extraction fails
        """
        logging_service = get_logging_service()
        start_time = datetime.now()
        
        if not self._is_valid_url(url):
            error_msg = f"Invalid URL format: {url}"
            logging_service.log_error(
                ValueError(error_msg),
                {"operation": "url_validation", "url": url},
                user_session=session_id,
                request_id=request_id
            )
            raise ValueError(error_msg)
        
        # Log user action
        if session_id:
            logging_service.log_user_action(
                "job_description_url_processing_started",
                session_id,
                {"url": url}
            )
        
        processing_notes = []
        
        try:
            # Extract content from URL
            raw_html, extracted_text = await self._extract_from_url(url)
            
            if not extracted_text or len(extracted_text.strip()) < 50:
                raise ValueError("Extracted content is too short or empty")
            
            # Clean and normalize the extracted text
            cleaned_text = self._normalize_text(extracted_text)
            
            # Parse the job description
            parsed = await self._parse_job_description(cleaned_text)
            
            # Extract metadata from HTML if available
            title, company = self._extract_metadata_from_html(raw_html)
            
            # Use parsed data as fallback
            if not title and parsed.sections.title:
                title = parsed.sections.title
            if not company and parsed.sections.company:
                company = parsed.sections.company
            
            # Use URL-based fallbacks
            if not title:
                title = self._extract_title_from_url(url)
            if not company:
                company = self._extract_company_from_url(url)
            
            job_description = JobDescription(
                title=title or "Job Position",
                company=company or "Company",
                raw_text=extracted_text,
                extracted_text=cleaned_text,
                source_url=url,
                parsed_sections=parsed.sections,
                extraction_method="url_scraping",
                extraction_success=True,
                processing_notes=processing_notes
            )
            
            # Log successful completion
            duration = (datetime.now() - start_time).total_seconds()
            logging_service.log_service_operation(
                "job_description", "url_extraction", duration, True,
                {
                    "url": url,
                    "title": job_description.title,
                    "company": job_description.company,
                    "text_length": len(cleaned_text)
                },
                session_id
            )
            
            if session_id:
                logging_service.log_user_action(
                    "job_description_url_processing_completed",
                    session_id,
                    {
                        "url": url,
                        "title": job_description.title,
                        "company": job_description.company,
                        "success": True
                    }
                )
            
            return job_description
            
        except Exception as e:
            # Log the error with context
            duration = (datetime.now() - start_time).total_seconds()
            error_context = {
                "operation": "url_extraction",
                "url": url,
                "duration": duration,
                "extraction_method": "url_scraping"
            }
            
            logging_service.log_error(e, error_context, user_session=session_id, request_id=request_id)
            
            if session_id:
                logging_service.log_user_action(
                    "job_description_url_processing_failed",
                    session_id,
                    {"url": url, "error": str(e), "success": False}
                )
            
            logger.error(f"Failed to extract from URL {url}: {str(e)}")
            raise
    
    async def _extract_from_url(self, url: str) -> Tuple[str, str]:
        """Extract content from URL with fallback mechanisms.
        
        Args:
            url: URL to extract from
            
        Returns:
            Tuple of (raw_html, extracted_text)
            
        Raises:
            httpx.HTTPError: If all extraction attempts fail
        """
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                # Use connection pool for better performance
                response = await self.pool_manager.request_with_retry(
                    "GET", 
                    url, 
                    pool_name="job_scraping",
                    max_retries=1,  # Let our outer loop handle retries
                    read_timeout=self.timeout
                )
                
                html_content = response.text
                
                # Try readability extraction first
                try:
                    doc = Document(html_content)
                    extracted_text = self._html_to_text(doc.summary())
                    if len(extracted_text.strip()) >= 50:
                        return html_content, extracted_text
                except Exception as e:
                    logger.warning(f"Readability extraction failed: {e}")
                
                # Fallback to BeautifulSoup extraction
                extracted_text = self._extract_with_beautifulsoup(html_content)
                if len(extracted_text.strip()) >= 50:
                    return html_content, extracted_text
                
                raise ValueError("Extracted content too short")
                
            except httpx.HTTPError as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue
                break
            except Exception as e:
                last_error = e
                break
        
        raise httpx.HTTPError(f"Failed to extract from URL after {self.max_retries} attempts: {last_error}")
    
    def _extract_with_beautifulsoup(self, html_content: str) -> str:
        """Extract text content using BeautifulSoup as fallback.
        
        Args:
            html_content: Raw HTML content
            
        Returns:
            Extracted text content
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            element.decompose()
        
        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()
        
        # Look for job description specific containers
        job_containers = soup.find_all(['div', 'section', 'article'], 
                                     class_=re.compile(r'job|description|posting|content', re.I))
        
        if job_containers:
            # Use the largest container
            largest_container = max(job_containers, key=lambda x: len(x.get_text()))
            text = largest_container.get_text()
        else:
            # Fallback to main content areas
            main_content = soup.find(['main', 'article', 'div'], class_=re.compile(r'main|content|body', re.I))
            if main_content:
                text = main_content.get_text()
            else:
                text = soup.get_text()
        
        return self._clean_extracted_text(text)
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to clean text.
        
        Args:
            html: HTML content
            
        Returns:
            Clean text content
        """
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text()
        return self._clean_extracted_text(text)
    
    def _clean_extracted_text(self, text: str) -> str:
        """Clean extracted text content.
        
        Args:
            text: Raw extracted text
            
        Returns:
            Cleaned text
        """
        # First, split into lines to preserve structure
        original_lines = text.split('\n')
        
        # Remove common web artifacts line by line
        cleaned_lines = []
        for line in original_lines:
            line = line.strip()
            if line:
                # Skip lines that are clearly navigation/ads
                if not any(unwanted in line.lower() for unwanted in ['cookie policy', 'privacy policy', 'subscribe to our newsletter']):
                    cleaned_lines.append(line)
        
        # Join back and normalize whitespace
        text = '\n'.join(cleaned_lines)
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\s*\n\s*', '\n', text)
        
        # Split again for final filtering
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Keep meaningful lines
        meaningful_lines = []
        for line in lines:
            # Keep lines that are reasonably long or contain job-related keywords
            if (len(line) > 5 or 
                any(keyword in line.lower() for keyword in ['job', 'position', 'role', 'responsibilities', 'requirements', 'qualifications', 'title', 'engineer', 'developer', 'description', 'content'])):
                meaningful_lines.append(line)
        
        return '\n'.join(meaningful_lines).strip()
    
    def _normalize_text(self, text: str) -> str:
        """Normalize job description text.
        
        Args:
            text: Raw text to normalize
            
        Returns:
            Normalized text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Normalize bullet points
        text = re.sub(r'[•·▪▫◦‣⁃]', '•', text)
        
        # Normalize dashes
        text = re.sub(r'[–—]', '-', text)
        
        # Clean up common formatting issues
        text = re.sub(r'\s*\n\s*', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    async def _parse_job_description(self, text: str) -> ParsedJobDescription:
        """Parse job description text into structured sections.
        
        Args:
            text: Cleaned job description text
            
        Returns:
            ParsedJobDescription with structured sections
        """
        sections = ParsedSections()
        keywords = []
        required_skills = []
        preferred_skills = []
        
        # Extract title and company from text - try multiple patterns
        title_patterns = [
            r'(?:job title|position|role):\s*(.+?)(?:\n|$)',
            r'^([A-Z][A-Za-z\s\-]+(?:Engineer|Developer|Manager|Analyst|Specialist|Coordinator))',
            r'([A-Z][A-Za-z\s\-]+ - [A-Z][A-Za-z\s]+)',
        ]
        for pattern in title_patterns:
            title_match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if title_match:
                sections.title = title_match.group(1).strip()
                break
        
        company_patterns = [
            r'(?:company|employer|organization):\s*([^\n]+)',
            r'Company:\s*([^\n]+)',
        ]
        for pattern in company_patterns:
            company_match = re.search(pattern, text, re.IGNORECASE)
            if company_match:
                sections.company = company_match.group(1).strip()
                break
        
        # Extract location
        location_patterns = [
            r'(?:location|based in|office in):\s*(.+?)(?:\n|$)',
            r'([A-Z][a-z]+,\s*[A-Z]{2}(?:\s+\d{5})?)',  # City, State format
            r'(Remote|Work from home|WFH)',
        ]
        for pattern in location_patterns:
            location_match = re.search(pattern, text, re.IGNORECASE)
            if location_match:
                sections.location = location_match.group(1).strip()
                break
        
        # Extract sections using common headers
        section_patterns = {
            'requirements': r'(?:requirements?|what we.re looking for|qualifications?):\s*(.*?)(?=\n\n|\n[A-Z]|$)',
            'responsibilities': r'(?:responsibilities?|duties|what you.ll do|role description):\s*(.*?)(?=\n\n|\n[A-Z]|$)',
            'qualifications': r'(?:qualifications?|education|experience required?):\s*(.*?)(?=\n\n|\n[A-Z]|$)',
            'preferred_qualifications': r'(?:preferred|nice to have|bonus|plus):\s*(.*?)(?=\n\n|\n[A-Z]|$)',
            'benefits': r'(?:benefits?|perks|what we offer|compensation):\s*(.*?)(?=\n\n|\n[A-Z]|$)',
        }
        
        for section_name, pattern in section_patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            if matches:
                items = self._extract_list_items(matches[0])
                setattr(sections, section_name, items)
        
        # Extract salary information
        salary_patterns = [
            r'\$[\d,]+(?:\s*-\s*\$[\d,]+)?(?:\s*(?:per year|annually|/year))?',
            r'[\d,]+k?(?:\s*-\s*[\d,]+k?)?\s*(?:per year|annually|/year)',
            r'competitive salary|salary commensurate with experience',
        ]
        for pattern in salary_patterns:
            salary_match = re.search(pattern, text, re.IGNORECASE)
            if salary_match:
                sections.salary_range = salary_match.group(0).strip()
                break
        
        # Extract employment type
        employment_patterns = [
            r'(full-time|part-time|contract|temporary|internship|freelance)',
            r'(permanent|fixed-term|casual)',
        ]
        for pattern in employment_patterns:
            emp_match = re.search(pattern, text, re.IGNORECASE)
            if emp_match:
                sections.employment_type = emp_match.group(1).lower()
                break
        
        # Extract experience level
        exp_patterns = [
            r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
            r'(entry.level|junior|senior|lead|principal|staff)',
            r'(beginner|intermediate|advanced|expert)',
        ]
        for pattern in exp_patterns:
            exp_match = re.search(pattern, text, re.IGNORECASE)
            if exp_match:
                sections.experience_level = exp_match.group(1).strip()
                break
        
        # Extract skills and keywords
        skill_indicators = ['skills', 'technologies', 'tools', 'programming languages', 'frameworks']
        for indicator in skill_indicators:
            skill_pattern = rf'{indicator}:\s*(.*?)(?=\n\n|\n[A-Z]|$)'
            skill_matches = re.findall(skill_pattern, text, re.IGNORECASE | re.DOTALL)
            if skill_matches:
                skills = self._extract_skills_from_text(skill_matches[0])
                required_skills.extend(skills)
        
        # Extract general keywords
        keywords = self._extract_keywords_from_text(text)
        
        return ParsedJobDescription(
            raw_text=text,
            cleaned_text=text,
            sections=sections,
            keywords=keywords,
            required_skills=list(set(required_skills)),
            preferred_skills=list(set(preferred_skills))
        )
    
    def _extract_list_items(self, text: str) -> List[str]:
        """Extract list items from text section.
        
        Args:
            text: Text containing list items
            
        Returns:
            List of extracted items
        """
        # Split by common list indicators
        items = []
        
        # Try bullet points first
        bullet_items = re.split(r'[•·▪▫◦‣⁃-]\s*', text)
        if len(bullet_items) > 1:
            items = [item.strip() for item in bullet_items[1:] if item.strip()]
        else:
            # Try numbered lists
            numbered_items = re.split(r'\d+\.\s*', text)
            if len(numbered_items) > 1:
                items = [item.strip() for item in numbered_items[1:] if item.strip()]
            else:
                # Split by newlines as fallback
                items = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Clean up items
        cleaned_items = []
        for item in items:
            # Remove trailing punctuation and clean up
            item = re.sub(r'[,;.]+$', '', item.strip())
            if len(item) > 5:  # Filter out very short items
                cleaned_items.append(item)
        
        return cleaned_items[:20]  # Limit to reasonable number
    
    def _extract_skills_from_text(self, text: str) -> List[str]:
        """Extract skills from text.
        
        Args:
            text: Text containing skills
            
        Returns:
            List of extracted skills
        """
        # Common skill patterns
        skill_patterns = [
            r'\b[A-Z][a-z]+(?:\.[a-z]+)*\b',  # Technology names like Python, React.js
            r'\b[A-Z]{2,}\b',  # Acronyms like SQL, API, AWS
            r'\b\w+(?:\s+\w+){0,2}\b',  # Multi-word skills
        ]
        
        skills = []
        for pattern in skill_patterns:
            matches = re.findall(pattern, text)
            skills.extend(matches)
        
        # Filter and clean skills
        common_words = {'and', 'or', 'the', 'with', 'for', 'in', 'on', 'at', 'to', 'of', 'a', 'an'}
        filtered_skills = [skill.strip() for skill in skills 
                          if len(skill.strip()) > 2 and skill.lower() not in common_words]
        
        return list(set(filtered_skills))[:50]  # Limit and deduplicate
    
    def _extract_keywords_from_text(self, text: str) -> List[str]:
        """Extract general keywords from job description.
        
        Args:
            text: Job description text
            
        Returns:
            List of keywords
        """
        # Extract important words (nouns, adjectives, technical terms)
        words = re.findall(r'\b[A-Za-z]{3,}\b', text.lower())
        
        # Common stop words to exclude
        stop_words = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'from', 'up', 'about', 'into', 'through', 'during', 'before', 'after', 'above',
            'below', 'between', 'among', 'this', 'that', 'these', 'those', 'will', 'would',
            'could', 'should', 'may', 'might', 'must', 'can', 'have', 'has', 'had', 'been',
            'being', 'are', 'was', 'were', 'you', 'your', 'our', 'their', 'his', 'her'
        }
        
        # Filter words
        keywords = [word for word in words if word not in stop_words and len(word) > 3]
        
        # Count frequency and return most common
        from collections import Counter
        word_counts = Counter(keywords)
        
        return [word for word, count in word_counts.most_common(30)]
    
    def _extract_metadata_from_html(self, html: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract title and company from HTML metadata.
        
        Args:
            html: Raw HTML content
            
        Returns:
            Tuple of (title, company)
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        title = None
        company = None
        
        # Try to extract from meta tags
        title_meta = soup.find('meta', property='og:title') or soup.find('meta', name='title')
        if title_meta:
            title = title_meta.get('content', '').strip()
        
        # Try page title as fallback
        if not title:
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text().strip()
        
        # Try to extract company from various sources
        company_selectors = [
            'meta[property="og:site_name"]',
            'meta[name="author"]',
            '.company-name',
            '.employer',
            '[data-company]'
        ]
        
        for selector in company_selectors:
            element = soup.select_one(selector)
            if element:
                if element.name == 'meta':
                    company = element.get('content', '').strip()
                else:
                    company = element.get_text().strip()
                if company:
                    break
        
        return title, company
    
    def _extract_title_from_url(self, url: str) -> str:
        """Extract potential job title from URL.
        
        Args:
            url: Source URL
            
        Returns:
            Extracted title or default
        """
        parsed = urlparse(url)
        path_parts = [part for part in parsed.path.split('/') if part]
        
        # Look for job-related path segments, prioritize the last meaningful part
        for part in reversed(path_parts):
            if part and part not in ['jobs', 'careers', 'positions']:
                # Check if it looks like a job title (contains job-related terms or is descriptive)
                if (any(keyword in part.lower() for keyword in ['engineer', 'developer', 'manager', 'analyst', 'specialist', 'coordinator']) or
                    len(part.split('-')) > 1):  # Multi-word titles are likely job titles
                    # Clean up the path segment
                    title = part.replace('-', ' ').replace('_', ' ').title()
                    return title
        
        # Fallback: look for any path segment that might be a job title
        for part in reversed(path_parts):
            if part and part not in ['www', 'com', 'jobs', 'careers', 'positions']:
                title = part.replace('-', ' ').replace('_', ' ').title()
                return title
        
        return "Job Position"
    
    def _extract_company_from_url(self, url: str) -> str:
        """Extract company name from URL domain.
        
        Args:
            url: Source URL
            
        Returns:
            Extracted company name or default
        """
        parsed = urlparse(url)
        domain_parts = parsed.netloc.split('.')
        
        # Remove common prefixes and suffixes
        company_part = None
        for part in domain_parts:
            if part not in ['www', 'jobs', 'careers', 'com', 'org', 'net', 'io']:
                company_part = part
                break
        
        if company_part:
            return company_part.title()
        
        return "Company"
    
    def _is_valid_url(self, url: str) -> bool:
        """Validate URL format.
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL is valid
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False