"""Export and sharing service for resume generation."""

import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from io import BytesIO
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import black, darkblue, gray
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from jinja2 import Environment, BaseLoader

from ..models.optimization import OptimizedProfile
from ..models.profile import ProfileData
from ..config import get_settings
from .analytics import analytics_service, WorkflowStage


class TemplateLoader(BaseLoader):
    """Custom Jinja2 template loader for resume templates."""
    
    def __init__(self):
        self.templates = {
            'professional': self._get_professional_template(),
            'modern': self._get_modern_template(),
            'minimal': self._get_minimal_template()
        }
    
    def get_source(self, environment, template):
        if template not in self.templates:
            raise FileNotFoundError(f"Template '{template}' not found")
        
        source = self.templates[template]
        return source, None, lambda: True
    
    def _get_professional_template(self) -> str:
        """Professional resume template."""
        return """
        <div class="resume professional">
            <header class="header">
                <h1>{{ profile.name }}</h1>
                <div class="contact-info">
                    <p>{{ profile.email }} | {{ profile.phone }} | {{ profile.location }}</p>
                    {% if profile.linkedin_url %}<p>LinkedIn: {{ profile.linkedin_url }}</p>{% endif %}
                    {% if profile.github_url %}<p>GitHub: {{ profile.github_url }}</p>{% endif %}
                </div>
            </header>
            
            {% if profile.summary %}
            <section class="summary">
                <h2>Professional Summary</h2>
                <p>{{ profile.summary }}</p>
            </section>
            {% endif %}
            
            {% if profile.experience %}
            <section class="experience">
                <h2>Professional Experience</h2>
                {% for exp in profile.experience %}
                <div class="experience-item">
                    <h3>{{ exp.title }} - {{ exp.company }}</h3>
                    <p class="dates">{{ exp.start_date.strftime('%B %Y') }} - 
                        {% if exp.end_date %}{{ exp.end_date.strftime('%B %Y') }}{% else %}Present{% endif %}</p>
                    <p>{{ exp.description }}</p>
                    {% if exp.achievements %}
                    <ul>
                        {% for achievement in exp.achievements %}
                        <li>{{ achievement }}</li>
                        {% endfor %}
                    </ul>
                    {% endif %}
                </div>
                {% endfor %}
            </section>
            {% endif %}
            
            {% if profile.skills %}
            <section class="skills">
                <h2>Skills</h2>
                {% for category in profile.skills | groupby('category') %}
                <div class="skill-category">
                    <h4>{{ category.grouper | title }}</h4>
                    <p>{{ category.list | map(attribute='name') | join(', ') }}</p>
                </div>
                {% endfor %}
            </section>
            {% endif %}
            
            {% if profile.education %}
            <section class="education">
                <h2>Education</h2>
                {% for edu in profile.education %}
                <div class="education-item">
                    <h3>{{ edu.degree }} - {{ edu.institution }}</h3>
                    <p>{{ edu.graduation_year }}</p>
                    {% if edu.gpa %}<p>GPA: {{ edu.gpa }}</p>{% endif %}
                </div>
                {% endfor %}
            </section>
            {% endif %}
            
            {% if profile.projects %}
            <section class="projects">
                <h2>Projects</h2>
                {% for project in profile.projects %}
                <div class="project-item">
                    <h3>{{ project.name }}</h3>
                    <p>{{ project.description }}</p>
                    {% if project.technologies %}
                    <p><strong>Technologies:</strong> {{ project.technologies | join(', ') }}</p>
                    {% endif %}
                </div>
                {% endfor %}
            </section>
            {% endif %}
        </div>
        """
    
    def _get_modern_template(self) -> str:
        """Modern resume template with contemporary styling."""
        return """
        <div class="resume modern">
            <div class="sidebar">
                <div class="profile-section">
                    <h1>{{ profile.name }}</h1>
                    <div class="contact">
                        <p>{{ profile.email }}</p>
                        <p>{{ profile.phone }}</p>
                        <p>{{ profile.location }}</p>
                    </div>
                </div>
                
                {% if profile.skills %}
                <div class="skills-sidebar">
                    <h2>Skills</h2>
                    {% for skill in profile.skills %}
                    <div class="skill-item">
                        <span class="skill-name">{{ skill.name }}</span>
                        <span class="skill-level">{{ skill.proficiency | title }}</span>
                    </div>
                    {% endfor %}
                </div>
                {% endif %}
            </div>
            
            <div class="main-content">
                {% if profile.summary %}
                <section class="summary">
                    <h2>About</h2>
                    <p>{{ profile.summary }}</p>
                </section>
                {% endif %}
                
                {% if profile.experience %}
                <section class="experience">
                    <h2>Experience</h2>
                    {% for exp in profile.experience %}
                    <div class="exp-item">
                        <h3>{{ exp.title }}</h3>
                        <h4>{{ exp.company }}</h4>
                        <span class="duration">{{ exp.start_date.strftime('%Y') }} - 
                            {% if exp.end_date %}{{ exp.end_date.strftime('%Y') }}{% else %}Present{% endif %}</span>
                        <p>{{ exp.description }}</p>
                    </div>
                    {% endfor %}
                </section>
                {% endif %}
                
                {% if profile.projects %}
                <section class="projects">
                    <h2>Projects</h2>
                    {% for project in profile.projects %}
                    <div class="project-item">
                        <h3>{{ project.name }}</h3>
                        <p>{{ project.description }}</p>
                    </div>
                    {% endfor %}
                </section>
                {% endif %}
            </div>
        </div>
        """
    
    def _get_minimal_template(self) -> str:
        """Minimal, clean resume template."""
        return """
        <div class="resume minimal">
            <header>
                <h1>{{ profile.name }}</h1>
                <p>{{ profile.email }} • {{ profile.phone }} • {{ profile.location }}</p>
            </header>
            
            {% if profile.summary %}
            <section>
                <p>{{ profile.summary }}</p>
            </section>
            {% endif %}
            
            {% if profile.experience %}
            <section>
                <h2>Experience</h2>
                {% for exp in profile.experience %}
                <div>
                    <strong>{{ exp.title }}</strong> at {{ exp.company }} 
                    ({{ exp.start_date.strftime('%Y') }}-{% if exp.end_date %}{{ exp.end_date.strftime('%Y') }}{% else %}Present{% endif %})
                    <p>{{ exp.description }}</p>
                </div>
                {% endfor %}
            </section>
            {% endif %}
            
            {% if profile.skills %}
            <section>
                <h2>Skills</h2>
                <p>{{ profile.skills | map(attribute='name') | join(', ') }}</p>
            </section>
            {% endif %}
            
            {% if profile.education %}
            <section>
                <h2>Education</h2>
                {% for edu in profile.education %}
                <p><strong>{{ edu.degree }}</strong>, {{ edu.institution }} ({{ edu.graduation_year }})</p>
                {% endfor %}
            </section>
            {% endif %}
        </div>
        """


class ShareableLink:
    """Manages shareable resume links."""
    
    def __init__(self):
        self._links: Dict[str, Dict] = {}
    
    def create_link(self, resume_data: Dict, expiry_hours: int = 24) -> str:
        """Create a shareable link for resume data."""
        link_id = str(uuid.uuid4())
        expiry_time = datetime.now() + timedelta(hours=expiry_hours)
        
        self._links[link_id] = {
            'data': resume_data,
            'created_at': datetime.now(),
            'expires_at': expiry_time,
            'access_count': 0
        }
        
        return link_id
    
    def get_resume_data(self, link_id: str) -> Optional[Dict]:
        """Retrieve resume data from shareable link."""
        if link_id not in self._links:
            return None
        
        link_data = self._links[link_id]
        
        # Check if link has expired
        if datetime.now() > link_data['expires_at']:
            del self._links[link_id]
            return None
        
        # Increment access count
        link_data['access_count'] += 1
        
        return link_data['data']
    
    def cleanup_expired_links(self):
        """Remove expired links from storage."""
        current_time = datetime.now()
        expired_links = [
            link_id for link_id, data in self._links.items()
            if current_time > data['expires_at']
        ]
        
        for link_id in expired_links:
            del self._links[link_id]


class ExportService:
    """Service for exporting and sharing resumes."""
    
    def __init__(self):
        self.settings = get_settings()
        self.jinja_env = Environment(loader=TemplateLoader())
        self.shareable_links = ShareableLink()
        
        # PDF styles
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Set up custom PDF styles."""
        # Header style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=12,
            textColor=darkblue,
            alignment=TA_CENTER
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceBefore=12,
            spaceAfter=6,
            textColor=darkblue,
            borderWidth=1,
            borderColor=gray,
            borderPadding=3
        ))
        
        # Contact info style
        self.styles.add(ParagraphStyle(
            name='ContactInfo',
            parent=self.styles['Normal'],
            fontSize=10,
            alignment=TA_CENTER,
            spaceAfter=12
        ))
        
        # Experience item style
        self.styles.add(ParagraphStyle(
            name='ExperienceTitle',
            parent=self.styles['Normal'],
            fontSize=12,
            spaceBefore=6,
            spaceAfter=3,
            textColor=black,
            fontName='Helvetica-Bold'
        ))
    
    async def generate_pdf(self, optimized_profile: OptimizedProfile, template_name: str = 'professional', session_id: Optional[str] = None) -> bytes:
        """Generate PDF resume from optimized profile."""
        try:
            # Start export stage tracking
            if session_id:
                await analytics_service.start_stage(session_id, WorkflowStage.EXPORT)
            buffer = BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Build PDF content
            story = []
            profile = optimized_profile.optimized_profile
            
            # Header
            story.append(Paragraph(profile.name, self.styles['CustomTitle']))
            
            # Contact information
            contact_info = f"{profile.email} | {profile.phone} | {profile.location}"
            if profile.linkedin_url:
                contact_info += f" | LinkedIn: {profile.linkedin_url}"
            story.append(Paragraph(contact_info, self.styles['ContactInfo']))
            
            story.append(Spacer(1, 12))
            
            # Professional Summary
            if profile.summary:
                story.append(Paragraph("Professional Summary", self.styles['SectionHeader']))
                story.append(Paragraph(profile.summary, self.styles['Normal']))
                story.append(Spacer(1, 12))
            
            # Experience
            if profile.experience:
                story.append(Paragraph("Professional Experience", self.styles['SectionHeader']))
                for exp in profile.experience:
                    # Job title and company
                    title_text = f"<b>{exp.title}</b> - {exp.company}"
                    story.append(Paragraph(title_text, self.styles['ExperienceTitle']))
                    
                    # Dates
                    end_date = exp.end_date.strftime('%B %Y') if exp.end_date else 'Present'
                    date_text = f"{exp.start_date.strftime('%B %Y')} - {end_date}"
                    story.append(Paragraph(date_text, self.styles['Normal']))
                    
                    # Description
                    story.append(Paragraph(exp.description, self.styles['Normal']))
                    
                    # Achievements
                    if exp.achievements:
                        for achievement in exp.achievements:
                            story.append(Paragraph(f"• {achievement}", self.styles['Normal']))
                    
                    story.append(Spacer(1, 8))
            
            # Skills
            if profile.skills:
                story.append(Paragraph("Skills", self.styles['SectionHeader']))
                
                # Group skills by category
                skills_by_category = {}
                for skill in profile.skills:
                    category = skill.category.title()
                    if category not in skills_by_category:
                        skills_by_category[category] = []
                    skills_by_category[category].append(skill.name)
                
                for category, skills in skills_by_category.items():
                    skills_text = f"<b>{category}:</b> {', '.join(skills)}"
                    story.append(Paragraph(skills_text, self.styles['Normal']))
                
                story.append(Spacer(1, 12))
            
            # Education
            if profile.education:
                story.append(Paragraph("Education", self.styles['SectionHeader']))
                for edu in profile.education:
                    edu_text = f"<b>{edu.degree}</b> - {edu.institution} ({edu.graduation_year})"
                    if edu.gpa:
                        edu_text += f" | GPA: {edu.gpa}"
                    story.append(Paragraph(edu_text, self.styles['Normal']))
                story.append(Spacer(1, 12))
            
            # Projects
            if profile.projects:
                story.append(Paragraph("Projects", self.styles['SectionHeader']))
                for project in profile.projects:
                    project_title = f"<b>{project.name}</b>"
                    if project.url:
                        project_title += f" | {project.url}"
                    story.append(Paragraph(project_title, self.styles['ExperienceTitle']))
                    story.append(Paragraph(project.description, self.styles['Normal']))
                    
                    if project.technologies:
                        tech_text = f"<b>Technologies:</b> {', '.join(project.technologies)}"
                        story.append(Paragraph(tech_text, self.styles['Normal']))
                    
                    story.append(Spacer(1, 8))
            
            # Awards
            if profile.awards:
                story.append(Paragraph("Awards & Recognition", self.styles['SectionHeader']))
                for award in profile.awards:
                    award_text = f"<b>{award.name}</b> - {award.issuer} ({award.date_received.year})"
                    story.append(Paragraph(award_text, self.styles['Normal']))
                    if award.description:
                        story.append(Paragraph(award.description, self.styles['Normal']))
            
            # Build PDF
            doc.build(story)
            
            # Get PDF bytes
            pdf_bytes = buffer.getvalue()
            buffer.close()
            
            # Record download and complete export stage
            if session_id:
                await analytics_service.record_download(session_id, "pdf")
                await analytics_service.complete_stage(session_id, WorkflowStage.EXPORT, success=True)
            
            return pdf_bytes
            
        except Exception as e:
            # Record error in analytics
            if session_id:
                await analytics_service.record_error(
                    session_id, 
                    "export_error", 
                    str(e), 
                    WorkflowStage.EXPORT
                )
                await analytics_service.complete_stage(session_id, WorkflowStage.EXPORT, success=False, error_details=str(e))
            
            raise Exception(f"Failed to generate PDF: {str(e)}")
    
    async def generate_json(self, optimized_profile: OptimizedProfile) -> Dict:
        """Generate JSON export of optimized profile."""
        try:
            export_data = {
                'profile': optimized_profile.optimized_profile.model_dump(),
                'optimization_results': {
                    'match_score_before': optimized_profile.match_score_before.model_dump(),
                    'match_score_after': optimized_profile.match_score_after.model_dump(),
                    'improvement_summary': optimized_profile.improvement_summary,
                    'applied_recommendations': [rec.model_dump() for rec in optimized_profile.applied_recommendations]
                },
                'metadata': {
                    'optimization_timestamp': optimized_profile.optimization_timestamp,
                    'export_timestamp': datetime.now().isoformat(),
                    'overall_improvement': optimized_profile.overall_improvement,
                    'recommendations_applied': optimized_profile.recommendations_applied_count
                }
            }
            
            return export_data
            
        except Exception as e:
            raise Exception(f"Failed to generate JSON export: {str(e)}")
    
    async def generate_html_preview(self, profile: ProfileData, template_name: str = 'professional') -> str:
        """Generate HTML preview of resume."""
        try:
            template = self.jinja_env.get_template(template_name)
            html_content = template.render(profile=profile)
            
            # Add CSS styling
            css_styles = self._get_css_styles(template_name)
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Resume Preview - {profile.name}</title>
                <style>{css_styles}</style>
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """
            
            return full_html
            
        except Exception as e:
            raise Exception(f"Failed to generate HTML preview: {str(e)}")
    
    def _get_css_styles(self, template_name: str) -> str:
        """Get CSS styles for HTML templates."""
        base_styles = """
        body { font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }
        h1 { color: #2c3e50; margin-bottom: 10px; }
        h2 { color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 5px; }
        h3 { color: #2c3e50; margin-bottom: 5px; }
        .contact-info { text-align: center; margin-bottom: 20px; color: #7f8c8d; }
        .experience-item, .project-item, .education-item { margin-bottom: 15px; }
        .dates { color: #7f8c8d; font-style: italic; }
        ul { margin: 10px 0; padding-left: 20px; }
        """
        
        if template_name == 'modern':
            return base_styles + """
            .resume.modern { display: flex; }
            .sidebar { width: 30%; background: #f8f9fa; padding: 20px; margin-right: 20px; }
            .main-content { width: 70%; }
            .skill-item { display: flex; justify-content: space-between; margin-bottom: 5px; }
            .skill-level { font-size: 0.9em; color: #6c757d; }
            """
        elif template_name == 'minimal':
            return base_styles + """
            .resume.minimal { max-width: 800px; margin: 0 auto; }
            h1 { font-size: 2em; margin-bottom: 5px; }
            h2 { font-size: 1.2em; margin-top: 20px; }
            section { margin-bottom: 20px; }
            """
        else:  # professional
            return base_styles + """
            .resume.professional { max-width: 900px; margin: 0 auto; }
            .header { text-align: center; margin-bottom: 30px; }
            .skill-category { margin-bottom: 10px; }
            .skill-category h4 { margin-bottom: 5px; color: #2980b9; }
            """
    
    async def create_shareable_link(self, resume_data: Dict, expiry_hours: int = 24) -> str:
        """Create a shareable link for resume data."""
        try:
            link_id = self.shareable_links.create_link(resume_data, expiry_hours)
            
            # In a real application, this would be a full URL
            # For now, return the link ID that can be used to construct the URL
            base_url = getattr(self.settings, 'base_url', 'http://localhost:8000')
            shareable_url = f"{base_url}/shared/{link_id}"
            
            return shareable_url
            
        except Exception as e:
            raise Exception(f"Failed to create shareable link: {str(e)}")
    
    async def get_shared_resume(self, link_id: str) -> Optional[Dict]:
        """Retrieve resume data from shareable link."""
        try:
            return self.shareable_links.get_resume_data(link_id)
        except Exception as e:
            raise Exception(f"Failed to retrieve shared resume: {str(e)}")
    
    async def send_email(self, resume_pdf: bytes, recipient_email: str, 
                        sender_name: str, subject: str = None) -> bool:
        """Send resume via email."""
        try:
            # This is a basic implementation - in production, you'd want to use
            # a proper email service like SendGrid, AWS SES, etc.
            
            if not hasattr(self.settings, 'smtp_server') or not self.settings.smtp_server:
                raise Exception("Email configuration not found")
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.settings.smtp_username
            msg['To'] = recipient_email
            msg['Subject'] = subject or f"Resume - {sender_name}"
            
            # Email body
            body = f"""Hello,

Please find attached the resume for {sender_name}.

This resume was generated using the Next-Gen Resume Optimizer.

Best regards,
Resume Optimizer Team"""
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach PDF
            pdf_attachment = MIMEApplication(resume_pdf, _subtype='pdf')
            pdf_attachment.add_header('Content-Disposition', 'attachment', 
                                    filename=f'{sender_name.replace(" ", "_")}_Resume.pdf')
            msg.attach(pdf_attachment)
            
            # Send email
            server = smtplib.SMTP(self.settings.smtp_server, self.settings.smtp_port)
            if self.settings.smtp_use_tls:
                server.starttls()
            server.login(self.settings.smtp_username, self.settings.smtp_password)
            
            text = msg.as_string()
            server.sendmail(self.settings.smtp_username, recipient_email, text)
            server.quit()
            
            return True
            
        except Exception as e:
            # Log the error in production
            print(f"Failed to send email: {str(e)}")
            return False
    
    def cleanup_expired_links(self):
        """Clean up expired shareable links."""
        self.shareable_links.cleanup_expired_links()
    
    async def get_available_templates(self) -> List[str]:
        """Get list of available resume templates."""
        return ['professional', 'modern', 'minimal']
    
    async def validate_template(self, template_name: str) -> bool:
        """Validate if template exists."""
        available_templates = await self.get_available_templates()
        return template_name in available_templates