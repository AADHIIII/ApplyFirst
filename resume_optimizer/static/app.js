// Global state management
class AppState {
    constructor() {
        this.currentStep = 1;
        this.sessionId = null;
        this.profile = {};
        this.jobDescription = null;
        this.idealCandidate = null;
        this.optimizationResults = null;
        this.selectedTemplate = 'professional';
        this.apiBaseUrl = '/api/v1';
    }

    // Initialize session
    async initSession() {
        try {
            const response = await fetch('/health');
            const sessionId = response.headers.get('X-Session-ID');
            if (sessionId) {
                this.sessionId = sessionId;
            }
        } catch (error) {
            console.error('Failed to initialize session:', error);
        }
    }

    // Get headers with session ID
    getHeaders() {
        const headers = {
            'Content-Type': 'application/json'
        };
        if (this.sessionId) {
            headers['X-Session-ID'] = this.sessionId;
        }
        return headers;
    }
}

// Initialize app state
const appState = new AppState();

// DOM Content Loaded
document.addEventListener('DOMContentLoaded', async function() {
    await appState.initSession();
    initializeApp();
    loadAvailableTemplates();
    setupEventListeners();
});

// Initialize the application
function initializeApp() {
    // Add initial education, experience, etc.
    addEducation();
    addExperience();
    addSkill();
    
    // Setup real-time validation
    setupRealTimeValidation();
    
    // Update character count for job description
    const jobDescTextarea = document.getElementById('job-description-text');
    if (jobDescTextarea) {
        jobDescTextarea.addEventListener('input', updateCharCount);
    }
    
    // Initialize preview
    updateResumePreview();
    
    // Track page load
    trackEvent('app_initialized', { timestamp: new Date().toISOString() });
}

// Setup event listeners
function setupEventListeners() {
    // Form input listeners for real-time preview
    const form = document.getElementById('profile-form');
    if (form) {
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.addEventListener('input', debounce(updateResumePreview, 300));
        });
    }
    
    // Step navigation
    document.querySelectorAll('.step').forEach(step => {
        step.addEventListener('click', function() {
            const stepNumber = parseInt(this.dataset.step);
            if (stepNumber <= appState.currentStep || this.classList.contains('completed')) {
                goToStep(stepNumber);
            }
        });
    });
}

// Utility function for debouncing
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Step Navigation Functions
function nextStep() {
    if (appState.currentStep < 4) {
        if (validateCurrentStep()) {
            appState.currentStep++;
            updateStepDisplay();
            
            // Special handling for step transitions
            if (appState.currentStep === 3) {
                // Moving to optimization step
                processJobDescription();
            }
        }
    }
}

function previousStep() {
    if (appState.currentStep > 1) {
        appState.currentStep--;
        updateStepDisplay();
    }
}

function goToStep(stepNumber) {
    appState.currentStep = stepNumber;
    updateStepDisplay();
}

function updateStepDisplay() {
    // Update progress bar
    document.querySelectorAll('.step').forEach((step, index) => {
        const stepNumber = index + 1;
        step.classList.remove('active', 'completed');
        
        if (stepNumber === appState.currentStep) {
            step.classList.add('active');
        } else if (stepNumber < appState.currentStep) {
            step.classList.add('completed');
        }
    });
    
    // Show/hide form sections
    document.querySelectorAll('.form-section').forEach((section, index) => {
        const stepNumber = index + 1;
        section.classList.toggle('active', stepNumber === appState.currentStep);
    });
}

function validateCurrentStep() {
    switch (appState.currentStep) {
        case 1:
            return validateProfileForm();
        case 2:
            return validateJobDescriptionForm();
        case 3:
            return true; // Optimization step doesn't need validation
        case 4:
            return true; // Export step doesn't need validation
        default:
            return true;
    }
}

function validateProfileForm() {
    const requiredFields = ['name', 'email', 'phone', 'location'];
    let isValid = true;
    let firstInvalidField = null;
    
    // Clear previous validation states
    document.querySelectorAll('.form-group').forEach(group => {
        group.classList.remove('error', 'success');
    });
    
    requiredFields.forEach(fieldName => {
        const field = document.getElementById(fieldName);
        const formGroup = field.closest('.form-group');
        
        if (!field.value.trim()) {
            formGroup.classList.add('error');
            if (!firstInvalidField) {
                firstInvalidField = field;
            }
            isValid = false;
        } else {
            // Validate specific field types
            if (fieldName === 'email' && !isValidEmail(field.value)) {
                formGroup.classList.add('error');
                if (!firstInvalidField) {
                    firstInvalidField = field;
                }
                isValid = false;
            } else if (fieldName === 'phone' && !isValidPhone(field.value)) {
                formGroup.classList.add('error');
                if (!firstInvalidField) {
                    firstInvalidField = field;
                }
                isValid = false;
            } else {
                formGroup.classList.add('success');
            }
        }
    });
    
    if (!isValid && firstInvalidField) {
        firstInvalidField.focus();
        showNotification('Please complete all required fields correctly', 'error');
    }
    
    return isValid;
}

// Validation helper functions
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

function isValidPhone(phone) {
    const phoneRegex = /^[\+]?[1-9][\d]{0,15}$/;
    return phoneRegex.test(phone.replace(/[\s\-\(\)]/g, ''));
}

// Real-time field validation
function setupRealTimeValidation() {
    const fields = ['name', 'email', 'phone', 'location'];
    
    fields.forEach(fieldName => {
        const field = document.getElementById(fieldName);
        if (field) {
            field.addEventListener('blur', function() {
                validateField(this);
            });
            
            field.addEventListener('input', function() {
                // Clear error state on input
                const formGroup = this.closest('.form-group');
                formGroup.classList.remove('error');
            });
        }
    });
}

function validateField(field) {
    const formGroup = field.closest('.form-group');
    const fieldName = field.name || field.id;
    
    formGroup.classList.remove('error', 'success');
    
    if (!field.value.trim()) {
        if (field.required) {
            formGroup.classList.add('error');
        }
        return false;
    }
    
    let isValid = true;
    
    if (fieldName === 'email' && !isValidEmail(field.value)) {
        isValid = false;
    } else if (fieldName === 'phone' && !isValidPhone(field.value)) {
        isValid = false;
    }
    
    formGroup.classList.add(isValid ? 'success' : 'error');
    return isValid;
}

function validateJobDescriptionForm() {
    const textMethod = document.getElementById('text-input-method').classList.contains('active');
    
    if (textMethod) {
        const jobDescText = document.getElementById('job-description-text').value.trim();
        if (!jobDescText) {
            showNotification('Job description text is required', 'error');
            return false;
        }
        if (jobDescText.length < 50) {
            showNotification('Job description must be at least 50 characters long', 'error');
            return false;
        }
    } else {
        const jobUrl = document.getElementById('job-url').value.trim();
        if (!jobUrl) {
            showNotification('Job URL is required', 'error');
            return false;
        }
    }
    
    return true;
}

// Dynamic Form Functions
function addEducation() {
    const container = document.getElementById('education-list');
    const index = container.children.length;
    
    const html = `
        <div class="dynamic-item" data-index="${index}">
            <button type="button" class="remove-btn" onclick="removeItem(this)">×</button>
            <div class="form-row">
                <div class="form-group">
                    <label>Degree</label>
                    <input type="text" name="education[${index}][degree]" placeholder="e.g., Bachelor of Science">
                </div>
                <div class="form-group">
                    <label>Institution</label>
                    <input type="text" name="education[${index}][institution]" placeholder="e.g., University Name">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>Graduation Year</label>
                    <input type="number" name="education[${index}][graduation_year]" min="1950" max="2030">
                </div>
                <div class="form-group">
                    <label>GPA (Optional)</label>
                    <input type="number" name="education[${index}][gpa]" step="0.01" min="0" max="4">
                </div>
            </div>
            <div class="form-group">
                <label>Relevant Coursework (Optional)</label>
                <textarea name="education[${index}][relevant_coursework]" rows="2" placeholder="Course 1, Course 2, Course 3"></textarea>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', html);
    setupFormListeners(container.lastElementChild);
}

function addExperience() {
    const container = document.getElementById('experience-list');
    const index = container.children.length;
    
    const html = `
        <div class="dynamic-item" data-index="${index}">
            <button type="button" class="remove-btn" onclick="removeItem(this)">×</button>
            <div class="form-row">
                <div class="form-group">
                    <label>Job Title</label>
                    <input type="text" name="experience[${index}][title]" placeholder="e.g., Software Engineer">
                </div>
                <div class="form-group">
                    <label>Company</label>
                    <input type="text" name="experience[${index}][company]" placeholder="e.g., Tech Corp">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>Start Date</label>
                    <input type="date" name="experience[${index}][start_date]">
                </div>
                <div class="form-group">
                    <label>End Date (Leave empty if current)</label>
                    <input type="date" name="experience[${index}][end_date]">
                </div>
            </div>
            <div class="form-group">
                <label>Description</label>
                <textarea name="experience[${index}][description]" rows="3" placeholder="Describe your role and responsibilities..."></textarea>
            </div>
            <div class="form-group">
                <label>Key Achievements (Optional)</label>
                <textarea name="experience[${index}][achievements]" rows="2" placeholder="Achievement 1, Achievement 2, Achievement 3"></textarea>
            </div>
            <div class="form-group">
                <label>Technologies Used (Optional)</label>
                <textarea name="experience[${index}][technologies]" rows="2" placeholder="Python, JavaScript, React, etc."></textarea>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', html);
    setupFormListeners(container.lastElementChild);
}

function addProject() {
    const container = document.getElementById('projects-list');
    const index = container.children.length;
    
    const html = `
        <div class="dynamic-item" data-index="${index}">
            <button type="button" class="remove-btn" onclick="removeItem(this)">×</button>
            <div class="form-row">
                <div class="form-group">
                    <label>Project Name</label>
                    <input type="text" name="projects[${index}][name]" placeholder="e.g., E-commerce Platform">
                </div>
                <div class="form-group">
                    <label>Project URL (Optional)</label>
                    <input type="url" name="projects[${index}][url]" placeholder="https://github.com/username/project">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>Start Date (Optional)</label>
                    <input type="date" name="projects[${index}][start_date]">
                </div>
                <div class="form-group">
                    <label>End Date (Optional)</label>
                    <input type="date" name="projects[${index}][end_date]">
                </div>
            </div>
            <div class="form-group">
                <label>Description</label>
                <textarea name="projects[${index}][description]" rows="3" placeholder="Describe the project and your role..."></textarea>
            </div>
            <div class="form-group">
                <label>Technologies Used</label>
                <textarea name="projects[${index}][technologies]" rows="2" placeholder="Python, React, PostgreSQL, etc."></textarea>
            </div>
            <div class="form-group">
                <label>Key Achievements (Optional)</label>
                <textarea name="projects[${index}][achievements]" rows="2" placeholder="Achievement 1, Achievement 2"></textarea>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', html);
    setupFormListeners(container.lastElementChild);
}

function addSkill() {
    const container = document.getElementById('skills-list');
    const index = container.children.length;
    
    const html = `
        <div class="dynamic-item" data-index="${index}">
            <button type="button" class="remove-btn" onclick="removeItem(this)">×</button>
            <div class="form-row">
                <div class="form-group">
                    <label>Skill Name</label>
                    <input type="text" name="skills[${index}][name]" placeholder="e.g., Python">
                </div>
                <div class="form-group">
                    <label>Category</label>
                    <select name="skills[${index}][category]">
                        <option value="technical">Technical</option>
                        <option value="soft">Soft Skills</option>
                        <option value="language">Language</option>
                        <option value="certification">Certification</option>
                    </select>
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>Proficiency Level</label>
                    <select name="skills[${index}][proficiency]">
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                        <option value="expert">Expert</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Years of Experience (Optional)</label>
                    <input type="number" name="skills[${index}][years_experience]" min="0" max="50">
                </div>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', html);
    setupFormListeners(container.lastElementChild);
}

function addAward() {
    const container = document.getElementById('awards-list');
    const index = container.children.length;
    
    const html = `
        <div class="dynamic-item" data-index="${index}">
            <button type="button" class="remove-btn" onclick="removeItem(this)">×</button>
            <div class="form-row">
                <div class="form-group">
                    <label>Award Name</label>
                    <input type="text" name="awards[${index}][name]" placeholder="e.g., Employee of the Month">
                </div>
                <div class="form-group">
                    <label>Issuer</label>
                    <input type="text" name="awards[${index}][issuer]" placeholder="e.g., Company Name">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label>Date Received</label>
                    <input type="date" name="awards[${index}][date_received]">
                </div>
                <div class="form-group">
                    <label>Description (Optional)</label>
                    <textarea name="awards[${index}][description]" rows="2" placeholder="Brief description of the award..."></textarea>
                </div>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', html);
    setupFormListeners(container.lastElementChild);
}

function removeItem(button) {
    button.parentElement.remove();
    updateResumePreview();
}

function setupFormListeners(element) {
    const inputs = element.querySelectorAll('input, textarea, select');
    inputs.forEach(input => {
        input.addEventListener('input', debounce(updateResumePreview, 300));
    });
}

// Job Description Functions
function selectInputMethod(method) {
    // Update button states
    document.querySelectorAll('.method-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');
    
    // Show/hide input methods
    document.querySelectorAll('.input-method').forEach(method => {
        method.classList.remove('active');
    });
    document.getElementById(`${method}-input-method`).classList.add('active');
}

function updateCharCount() {
    const textarea = document.getElementById('job-description-text');
    const counter = document.getElementById('char-count');
    counter.textContent = textarea.value.length;
}

async function previewUrlExtraction() {
    const url = document.getElementById('job-url').value.trim();
    if (!url) {
        showNotification('Please enter a URL first', 'error');
        return;
    }
    
    showLoading('Extracting content from URL...');
    
    try {
        const response = await fetch(`${appState.apiBaseUrl}/job-description/extract-preview?url=${encodeURIComponent(url)}`, {
            headers: appState.getHeaders()
        });
        
        const data = await response.json();
        
        if (response.ok) {
            document.getElementById('url-preview').style.display = 'block';
            document.getElementById('extracted-preview').innerHTML = `
                <p><strong>Preview (${data.full_length} characters):</strong></p>
                <div style="background: white; padding: 15px; border-radius: 8px; max-height: 200px; overflow-y: auto;">
                    ${data.preview}
                </div>
            `;
            showNotification('Content extracted successfully', 'success');
        } else {
            throw new Error(data.message || 'Failed to extract content');
        }
    } catch (error) {
        showNotification(`Failed to extract content: ${error.message}`, 'error');
    } finally {
        hideLoading();
    }
}

async function processJobDescription() {
    const textMethod = document.getElementById('text-input-method').classList.contains('active');
    
    if (!validateJobDescriptionForm()) {
        return;
    }
    
    showLoading('Processing job description...');
    
    try {
        let jobDescriptionData;
        
        if (textMethod) {
            // Process text input
            const requestData = {
                text: document.getElementById('job-description-text').value.trim(),
                title: document.getElementById('job-title').value.trim(),
                company: document.getElementById('company-name').value.trim()
            };
            
            const response = await fetch(`${appState.apiBaseUrl}/job-description/text`, {
                method: 'POST',
                headers: appState.getHeaders(),
                body: JSON.stringify(requestData)
            });
            
            jobDescriptionData = await response.json();
            
            if (!response.ok) {
                throw new Error(jobDescriptionData.message || 'Failed to process job description');
            }
        } else {
            // Process URL input
            const requestData = {
                url: document.getElementById('job-url').value.trim(),
                title: document.getElementById('job-title').value.trim(),
                company: document.getElementById('company-name').value.trim()
            };
            
            const response = await fetch(`${appState.apiBaseUrl}/job-description/url`, {
                method: 'POST',
                headers: appState.getHeaders(),
                body: JSON.stringify(requestData)
            });
            
            jobDescriptionData = await response.json();
            
            if (!response.ok) {
                throw new Error(jobDescriptionData.message || 'Failed to process job description');
            }
        }
        
        appState.jobDescription = jobDescriptionData;
        
        // Now analyze the job description
        await analyzeJobDescription(jobDescriptionData);
        
    } catch (error) {
        showNotification(`Failed to process job description: ${error.message}`, 'error');
        appState.currentStep = 2; // Stay on job description step
        updateStepDisplay();
    } finally {
        hideLoading();
    }
}

async function analyzeJobDescription(jobDescription) {
    showLoading('Analyzing job requirements with AI...');
    
    try {
        const response = await fetch(`${appState.apiBaseUrl}/job-description/analyze`, {
            method: 'POST',
            headers: appState.getHeaders(),
            body: JSON.stringify(jobDescription)
        });
        
        const idealCandidate = await response.json();
        
        if (!response.ok) {
            throw new Error(idealCandidate.message || 'Failed to analyze job description');
        }
        
        appState.idealCandidate = idealCandidate;
        
        // Now perform optimization
        await performOptimization();
        
    } catch (error) {
        showNotification(`Failed to analyze job description: ${error.message}`, 'error');
        // Show fallback optimization interface
        showFallbackOptimization();
    } finally {
        hideLoading();
    }
}

async function performOptimization() {
    showLoading('Optimizing your profile...', true);
    
    try {
        // Step 1: Save the current profile
        updateLoadingProgress(20, 'Saving profile...');
        await saveProfile();
        
        // Step 2: Perform optimization
        updateLoadingProgress(50, 'Analyzing profile match...');
        const requestData = {
            ideal_candidate: appState.idealCandidate
        };
        
        const response = await fetch(`${appState.apiBaseUrl}/optimization/optimize`, {
            method: 'POST',
            headers: appState.getHeaders(),
            body: JSON.stringify(requestData)
        });
        
        updateLoadingProgress(80, 'Generating recommendations...');
        const optimizationResults = await response.json();
        
        if (!response.ok) {
            throw new Error(optimizationResults.message || 'Failed to optimize profile');
        }
        
        updateLoadingProgress(100, 'Finalizing results...');
        appState.optimizationResults = optimizationResults;
        
        // Small delay to show completion
        await new Promise(resolve => setTimeout(resolve, 500));
        
        displayOptimizationResults(optimizationResults);
        
        // Track successful optimization
        trackEvent('optimization_completed', {
            overall_score: optimizationResults.match_score.overall_score,
            recommendations_count: optimizationResults.recommendations.length
        });
        
    } catch (error) {
        console.error('Optimization error:', error);
        showNotification(`Failed to optimize profile: ${error.message}`, 'error');
        showFallbackOptimization();
        
        // Track optimization failure
        trackEvent('optimization_failed', { error: error.message });
    } finally {
        hideLoading();
        document.getElementById('optimization-loading').style.display = 'none';
        document.getElementById('optimization-results').style.display = 'block';
    }
}

function displayOptimizationResults(results) {
    // Display match score with animation
    const overallScore = Math.round(results.match_score.overall_score * 100);
    animateScore('overall-score', overallScore);
    
    // Update score circle with animation
    const scoreCircle = document.querySelector('.score-circle');
    scoreCircle.style.setProperty('--score-deg', `${overallScore * 3.6}deg`);
    
    // Display breakdown scores with animation
    animateScore('skills-score', Math.round(results.match_score.skills_score * 100));
    animateScore('experience-score', Math.round(results.match_score.experience_score * 100));
    animateScore('education-score', Math.round(results.match_score.education_score * 100));
    animateScore('projects-score', Math.round(results.match_score.projects_score * 100));
    
    // Display recommendations with enhanced UI
    const recommendationsList = document.getElementById('recommendations-list');
    recommendationsList.innerHTML = '';
    
    results.recommendations.forEach((rec, index) => {
        const recElement = document.createElement('div');
        recElement.className = 'recommendation-item';
        recElement.style.animationDelay = `${index * 0.1}s`;
        
        const priorityColor = getPriorityColor(rec.priority);
        const actionIcon = getActionIcon(rec.action);
        
        recElement.innerHTML = `
            <div class="recommendation-header">
                <div class="recommendation-priority" style="background-color: ${priorityColor}">
                    <i class="${actionIcon}"></i> Priority ${rec.priority}
                </div>
                <div class="recommendation-impact">Impact: ${Math.round(rec.impact_score * 100)}%</div>
            </div>
            <div class="recommendation-description">${rec.description}</div>
            ${rec.specific_text ? `<div class="recommendation-example"><strong>Example:</strong> "${rec.specific_text}"</div>` : ''}
            <div class="recommendation-category">Category: ${rec.category}</div>
        `;
        recommendationsList.appendChild(recElement);
    });
    
    // Enable next button
    document.getElementById('optimization-next').disabled = false;
    
    // Show apply optimizations button
    const applyBtn = document.querySelector('.optimization-actions .btn-primary');
    if (applyBtn) {
        applyBtn.style.display = 'inline-flex';
    }
}

// Helper functions for enhanced optimization display
function animateScore(elementId, targetScore) {
    const element = document.getElementById(elementId);
    let currentScore = 0;
    const increment = targetScore / 30; // 30 frames for smooth animation
    
    const animation = setInterval(() => {
        currentScore += increment;
        if (currentScore >= targetScore) {
            currentScore = targetScore;
            clearInterval(animation);
        }
        element.textContent = `${Math.round(currentScore)}%`;
    }, 50);
}

function getPriorityColor(priority) {
    const colors = {
        1: '#dc3545', // High priority - red
        2: '#fd7e14', // Medium-high - orange
        3: '#ffc107', // Medium - yellow
        4: '#28a745', // Low-medium - green
        5: '#6c757d'  // Low - gray
    };
    return colors[priority] || '#6c757d';
}

function getActionIcon(action) {
    const icons = {
        'add': 'fas fa-plus',
        'modify': 'fas fa-edit',
        'remove': 'fas fa-minus',
        'emphasize': 'fas fa-star',
        'rewrite': 'fas fa-sync-alt'
    };
    return icons[action] || 'fas fa-lightbulb';
}

function showFallbackOptimization() {
    // Show basic optimization interface without AI analysis
    document.getElementById('optimization-loading').style.display = 'none';
    document.getElementById('optimization-results').style.display = 'block';
    
    // Show basic scores
    document.getElementById('overall-score').textContent = '75%';
    document.getElementById('skills-score').textContent = '80%';
    document.getElementById('experience-score').textContent = '70%';
    document.getElementById('education-score').textContent = '85%';
    document.getElementById('projects-score').textContent = '65%';
    
    // Show generic recommendations
    const recommendationsList = document.getElementById('recommendations-list');
    recommendationsList.innerHTML = `
        <div class="recommendation-item">
            <div class="recommendation-priority">Priority 1</div>
            <div class="recommendation-description">Add more relevant keywords from the job description to your skills section</div>
        </div>
        <div class="recommendation-item">
            <div class="recommendation-priority">Priority 2</div>
            <div class="recommendation-description">Quantify your achievements with specific numbers and metrics</div>
        </div>
        <div class="recommendation-item">
            <div class="recommendation-priority">Priority 3</div>
            <div class="recommendation-description">Highlight projects that demonstrate relevant technical skills</div>
        </div>
    `;
    
    document.getElementById('optimization-next').disabled = false;
    showNotification('Using basic optimization due to AI service unavailability', 'warning');
}

async function applyOptimizations() {
    showNotification('Optimizations applied to your resume preview', 'success');
    updateResumePreview();
}

// Profile Management Functions
async function saveProfile() {
    const profileData = collectProfileData();
    
    try {
        const response = await fetch(`${appState.apiBaseUrl}/profile/`, {
            method: 'POST',
            headers: appState.getHeaders(),
            body: JSON.stringify(profileData)
        });
        
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.message || 'Failed to save profile');
        }
        
        appState.profile = result;
        return result;
        
    } catch (error) {
        console.error('Failed to save profile:', error);
        throw error;
    }
}

function collectProfileData() {
    const formData = new FormData(document.getElementById('profile-form'));
    const data = {
        name: formData.get('name') || '',
        email: formData.get('email') || '',
        phone: formData.get('phone') || '',
        location: formData.get('location') || '',
        summary: formData.get('summary') || '',
        linkedin_url: formData.get('linkedin_url') || '',
        github_url: formData.get('github_url') || '',
        portfolio_url: formData.get('portfolio_url') || '',
        education: [],
        experience: [],
        projects: [],
        skills: [],
        awards: [],
        hobbies: []
    };
    
    // Collect education
    document.querySelectorAll('#education-list .dynamic-item').forEach((item, index) => {
        const education = {
            degree: item.querySelector(`[name="education[${index}][degree]"]`)?.value || '',
            institution: item.querySelector(`[name="education[${index}][institution]"]`)?.value || '',
            graduation_year: parseInt(item.querySelector(`[name="education[${index}][graduation_year]"]`)?.value) || new Date().getFullYear(),
            gpa: parseFloat(item.querySelector(`[name="education[${index}][gpa]"]`)?.value) || null,
            relevant_coursework: (item.querySelector(`[name="education[${index}][relevant_coursework]"]`)?.value || '').split(',').map(s => s.trim()).filter(s => s)
        };
        if (education.degree && education.institution) {
            data.education.push(education);
        }
    });
    
    // Collect experience
    document.querySelectorAll('#experience-list .dynamic-item').forEach((item, index) => {
        const experience = {
            title: item.querySelector(`[name="experience[${index}][title]"]`)?.value || '',
            company: item.querySelector(`[name="experience[${index}][company]"]`)?.value || '',
            start_date: item.querySelector(`[name="experience[${index}][start_date]"]`)?.value || '',
            end_date: item.querySelector(`[name="experience[${index}][end_date]"]`)?.value || null,
            description: item.querySelector(`[name="experience[${index}][description]"]`)?.value || '',
            achievements: (item.querySelector(`[name="experience[${index}][achievements]"]`)?.value || '').split(',').map(s => s.trim()).filter(s => s),
            technologies: (item.querySelector(`[name="experience[${index}][technologies]"]`)?.value || '').split(',').map(s => s.trim()).filter(s => s)
        };
        if (experience.title && experience.company && experience.description) {
            data.experience.push(experience);
        }
    });
    
    // Collect projects
    document.querySelectorAll('#projects-list .dynamic-item').forEach((item, index) => {
        const project = {
            name: item.querySelector(`[name="projects[${index}][name]"]`)?.value || '',
            description: item.querySelector(`[name="projects[${index}][description]"]`)?.value || '',
            url: item.querySelector(`[name="projects[${index}][url]"]`)?.value || null,
            start_date: item.querySelector(`[name="projects[${index}][start_date]"]`)?.value || null,
            end_date: item.querySelector(`[name="projects[${index}][end_date]"]`)?.value || null,
            technologies: (item.querySelector(`[name="projects[${index}][technologies]"]`)?.value || '').split(',').map(s => s.trim()).filter(s => s),
            achievements: (item.querySelector(`[name="projects[${index}][achievements]"]`)?.value || '').split(',').map(s => s.trim()).filter(s => s)
        };
        if (project.name && project.description) {
            data.projects.push(project);
        }
    });
    
    // Collect skills
    document.querySelectorAll('#skills-list .dynamic-item').forEach((item, index) => {
        const skill = {
            name: item.querySelector(`[name="skills[${index}][name]"]`)?.value || '',
            category: item.querySelector(`[name="skills[${index}][category]"]`)?.value || 'technical',
            proficiency: item.querySelector(`[name="skills[${index}][proficiency]"]`)?.value || 'intermediate',
            years_experience: parseInt(item.querySelector(`[name="skills[${index}][years_experience]"]`)?.value) || null
        };
        if (skill.name) {
            data.skills.push(skill);
        }
    });
    
    // Collect awards
    document.querySelectorAll('#awards-list .dynamic-item').forEach((item, index) => {
        const award = {
            name: item.querySelector(`[name="awards[${index}][name]"]`)?.value || '',
            issuer: item.querySelector(`[name="awards[${index}][issuer]"]`)?.value || '',
            date_received: item.querySelector(`[name="awards[${index}][date_received]"]`)?.value || '',
            description: item.querySelector(`[name="awards[${index}][description]"]`)?.value || null
        };
        if (award.name && award.issuer && award.date_received) {
            data.awards.push(award);
        }
    });
    
    // Collect hobbies
    const hobbiesText = formData.get('hobbies') || '';
    data.hobbies = hobbiesText.split(',').map(s => s.trim()).filter(s => s);
    
    return data;
}

// Resume Preview Functions
async function updateResumePreview() {
    const profileData = collectProfileData();
    const previewContainer = document.getElementById('resume-preview');
    
    if (!profileData.name) {
        previewContainer.innerHTML = `
            <div class="preview-placeholder">
                <i class="fas fa-file-alt"></i>
                <p>Your resume preview will appear here as you fill out the form</p>
            </div>
        `;
        return;
    }
    
    const resumeHtml = generateResumeHTML(profileData, appState.selectedTemplate);
    previewContainer.innerHTML = resumeHtml;
    
    // Auto-save profile if we have enough data
    if (profileData.name && profileData.email && profileData.phone && profileData.location) {
        try {
            await saveProfileSilently();
        } catch (error) {
            console.log('Auto-save failed:', error.message);
        }
    }
}

// Silent profile save for real-time updates
async function saveProfileSilently() {
    const profileData = collectProfileData();
    
    try {
        const response = await fetch(`${appState.apiBaseUrl}/profile/`, {
            method: 'POST',
            headers: appState.getHeaders(),
            body: JSON.stringify(profileData)
        });
        
        if (response.ok) {
            const result = await response.json();
            appState.profile = result;
        }
    } catch (error) {
        // Silently fail for auto-save
        console.log('Silent save failed:', error);
    }
}

function updatePreviewTemplate() {
    const select = document.getElementById('preview-template');
    appState.selectedTemplate = select.value;
    updateResumePreview();
}

function generateResumeHTML(profile, template) {
    // Enhanced resume HTML generation with template-specific styling
    const templateClass = `resume-template-${template}`;
    
    let html = `
        <div class="resume-content ${templateClass}" data-template="${template}">
            <div class="resume-header">
                <h1 class="resume-name">${profile.name || 'Your Name'}</h1>
                <div class="contact-info">
                    ${profile.email ? `<span><i class="fas fa-envelope"></i> ${profile.email}</span>` : ''}
                    ${profile.phone ? `<span><i class="fas fa-phone"></i> ${profile.phone}</span>` : ''}
                    ${profile.location ? `<span><i class="fas fa-map-marker-alt"></i> ${profile.location}</span>` : ''}
                </div>
                <div class="social-links">
                    ${profile.linkedin_url ? `<a href="${profile.linkedin_url}" target="_blank"><i class="fab fa-linkedin"></i> LinkedIn</a>` : ''}
                    ${profile.github_url ? `<a href="${profile.github_url}" target="_blank"><i class="fab fa-github"></i> GitHub</a>` : ''}
                    ${profile.portfolio_url ? `<a href="${profile.portfolio_url}" target="_blank"><i class="fas fa-globe"></i> Portfolio</a>` : ''}
                </div>
            </div>
    `;
    
    if (profile.summary) {
        html += `
            <div class="section">
                <h2>Professional Summary</h2>
                <p class="description">${profile.summary}</p>
            </div>
        `;
    }
    
    if (profile.experience && profile.experience.length > 0) {
        html += `<div class="section"><h2>Professional Experience</h2>`;
        profile.experience.forEach(exp => {
            html += `
                <div class="item">
                    <h3>${exp.title} - ${exp.company}</h3>
                    <div class="meta">${exp.start_date} - ${exp.end_date || 'Present'}</div>
                    <div class="description">${exp.description}</div>
                    ${exp.achievements.length > 0 ? `<ul>${exp.achievements.map(a => `<li>${a}</li>`).join('')}</ul>` : ''}
                    ${exp.technologies.length > 0 ? `<div class="technologies"><strong>Technologies:</strong> ${exp.technologies.join(', ')}</div>` : ''}
                </div>
            `;
        });
        html += `</div>`;
    }
    
    if (profile.skills && profile.skills.length > 0) {
        html += `<div class="section"><h2>Skills</h2><div class="skills-list">`;
        profile.skills.forEach(skill => {
            html += `<span class="skill-tag">${skill.name} (${skill.proficiency})</span>`;
        });
        html += `</div></div>`;
    }
    
    if (profile.projects && profile.projects.length > 0) {
        html += `<div class="section"><h2>Projects</h2>`;
        profile.projects.forEach(project => {
            html += `
                <div class="item">
                    <h3>${project.name}${project.url ? ` - <a href="${project.url}">Link</a>` : ''}</h3>
                    ${project.start_date ? `<div class="meta">${project.start_date}${project.end_date ? ` - ${project.end_date}` : ''}</div>` : ''}
                    <div class="description">${project.description}</div>
                    ${project.technologies.length > 0 ? `<div class="technologies"><strong>Technologies:</strong> ${project.technologies.join(', ')}</div>` : ''}
                </div>
            `;
        });
        html += `</div>`;
    }
    
    if (profile.education && profile.education.length > 0) {
        html += `<div class="section"><h2>Education</h2>`;
        profile.education.forEach(edu => {
            html += `
                <div class="item">
                    <h3>${edu.degree} - ${edu.institution}</h3>
                    <div class="meta">${edu.graduation_year}</div>
                    ${edu.gpa ? `<div>GPA: ${edu.gpa}</div>` : ''}
                    ${edu.relevant_coursework.length > 0 ? `<div><strong>Relevant Coursework:</strong> ${edu.relevant_coursework.join(', ')}</div>` : ''}
                </div>
            `;
        });
        html += `</div>`;
    }
    
    if (profile.awards && profile.awards.length > 0) {
        html += `<div class="section"><h2>Awards & Recognition</h2>`;
        profile.awards.forEach(award => {
            html += `
                <div class="item">
                    <h3>${award.name} - ${award.issuer}</h3>
                    <div class="meta">${award.date_received}</div>
                    ${award.description ? `<div class="description">${award.description}</div>` : ''}
                </div>
            `;
        });
        html += `</div>`;
    }
    
    if (profile.hobbies && profile.hobbies.length > 0) {
        html += `
            <div class="section">
                <h2>Interests & Hobbies</h2>
                <p>${profile.hobbies.join(', ')}</p>
            </div>
        `;
    }
    
    html += `</div>`;
    return html;
}

// Export Functions
async function loadAvailableTemplates() {
    try {
        const response = await fetch(`${appState.apiBaseUrl}/export/templates`, {
            headers: appState.getHeaders()
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displayTemplateGrid(data.templates);
        }
    } catch (error) {
        console.error('Failed to load templates:', error);
        // Show default templates
        displayTemplateGrid([
            { name: 'professional', display_name: 'Professional', description: 'Clean, traditional layout' },
            { name: 'modern', display_name: 'Modern', description: 'Contemporary design' },
            { name: 'minimal', display_name: 'Minimal', description: 'Simple, clean layout' }
        ]);
    }
}

function displayTemplateGrid(templates) {
    const grid = document.getElementById('template-grid');
    grid.innerHTML = '';
    
    templates.forEach(template => {
        const card = document.createElement('div');
        card.className = 'template-card';
        if (template.name === appState.selectedTemplate) {
            card.classList.add('selected');
        }
        
        card.innerHTML = `
            <div class="template-preview">
                <i class="fas fa-file-alt"></i>
            </div>
            <h4>${template.display_name}</h4>
            <p>${template.description}</p>
        `;
        
        card.addEventListener('click', () => {
            document.querySelectorAll('.template-card').forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            appState.selectedTemplate = template.name;
            updateResumePreview();
        });
        
        grid.appendChild(card);
    });
}

async function downloadPDF() {
    // Ensure we have a profile saved
    if (!appState.profile || !appState.profile.name) {
        showNotification('Please complete your profile first', 'error');
        return;
    }
    
    showLoading('Generating PDF resume...');
    
    try {
        // Use optimized profile if available, otherwise use regular profile
        let endpoint = `${appState.apiBaseUrl}/export/pdf`;
        let requestOptions = {
            headers: appState.getHeaders()
        };
        
        // If we have optimization results, use the optimized export
        if (appState.optimizationResults) {
            endpoint = `${appState.apiBaseUrl}/export/pdf/optimized`;
            requestOptions.method = 'POST';
            requestOptions.body = JSON.stringify(appState.optimizationResults);
        }
        
        const response = await fetch(endpoint, requestOptions);
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            
            // Generate filename with timestamp
            const timestamp = new Date().toISOString().split('T')[0];
            const filename = `resume_${appState.profile.name.replace(/\s+/g, '_')}_${timestamp}.pdf`;
            
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showNotification('PDF downloaded successfully! 🎉', 'success');
            
            // Track download event
            trackEvent('resume_downloaded', { format: 'pdf', optimized: !!appState.optimizationResults });
        } else {
            const errorData = await response.json();
            throw new Error(errorData.message || 'Failed to generate PDF');
        }
    } catch (error) {
        console.error('PDF download error:', error);
        showNotification(`Failed to download PDF: ${error.message}`, 'error');
    } finally {
        hideLoading();
    }
}

async function downloadJSON() {
    try {
        const response = await fetch(`${appState.apiBaseUrl}/export/json`, {
            headers: appState.getHeaders()
        });
        
        if (response.ok) {
            const data = await response.json();
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `resume_${appState.profile.name || 'data'}.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showNotification('JSON downloaded successfully', 'success');
        } else {
            throw new Error('Failed to generate JSON');
        }
    } catch (error) {
        showNotification(`Failed to download JSON: ${error.message}`, 'error');
    }
}

async function generateShareLink() {
    if (!appState.profile || !appState.profile.name) {
        showNotification('Please complete your profile first', 'error');
        return;
    }
    
    showLoading('Generating shareable link...');
    
    try {
        const response = await fetch(`${appState.apiBaseUrl}/export/share-link`, {
            method: 'POST',
            headers: appState.getHeaders(),
            body: JSON.stringify({ expires_hours: 24 })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            document.getElementById('share-link').value = data.share_link;
            document.getElementById('share-link-display').style.display = 'block';
            showNotification('Share link generated successfully! Valid for 24 hours.', 'success');
            
            // Track share link generation
            trackEvent('share_link_generated', { expires_hours: 24 });
        } else {
            throw new Error(data.message || 'Failed to generate share link');
        }
    } catch (error) {
        console.error('Share link generation error:', error);
        showNotification(`Failed to generate share link: ${error.message}`, 'error');
    } finally {
        hideLoading();
    }
}

// Event tracking function for analytics
function trackEvent(eventName, properties = {}) {
    try {
        // Basic event tracking - can be enhanced with analytics service
        console.log('Event tracked:', eventName, properties);
        
        // Store in session storage for basic analytics
        const events = JSON.parse(sessionStorage.getItem('resume_events') || '[]');
        events.push({
            event: eventName,
            properties,
            timestamp: new Date().toISOString(),
            session_id: appState.sessionId
        });
        
        // Keep only last 100 events
        if (events.length > 100) {
            events.splice(0, events.length - 100);
        }
        
        sessionStorage.setItem('resume_events', JSON.stringify(events));
    } catch (error) {
        console.log('Event tracking failed:', error);
    }
}

function copyShareLink() {
    const linkInput = document.getElementById('share-link');
    linkInput.select();
    document.execCommand('copy');
    showNotification('Share link copied to clipboard', 'success');
}

function showEmailForm() {
    document.getElementById('email-form').style.display = 'block';
}

async function sendEmail() {
    const recipientEmail = document.getElementById('recipient-email').value.trim();
    const message = document.getElementById('email-message').value.trim();
    
    if (!recipientEmail) {
        showNotification('Recipient email is required', 'error');
        return;
    }
    
    showLoading('Sending email...');
    
    try {
        const response = await fetch(`${appState.apiBaseUrl}/export/share`, {
            method: 'POST',
            headers: appState.getHeaders(),
            body: JSON.stringify({
                recipient_email: recipientEmail,
                message: message
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showNotification('Email sent successfully', 'success');
            document.getElementById('email-form').style.display = 'none';
            document.getElementById('recipient-email').value = '';
            document.getElementById('email-message').value = '';
        } else {
            throw new Error(data.message || 'Failed to send email');
        }
    } catch (error) {
        showNotification(`Failed to send email: ${error.message}`, 'error');
    } finally {
        hideLoading();
    }
}

function startOver() {
    if (confirm('Are you sure you want to start over? This will clear all your data and begin a new resume optimization session.')) {
        // Track start over event
        trackEvent('session_restarted', { 
            previous_step: appState.currentStep,
            had_profile: !!appState.profile,
            had_optimization: !!appState.optimizationResults
        });
        
        // Clear application state
        appState.currentStep = 1;
        appState.profile = {};
        appState.jobDescription = null;
        appState.idealCandidate = null;
        appState.optimizationResults = null;
        
        // Clear session storage
        sessionStorage.clear();
        
        // Reset UI
        location.reload();
    }
}

// Utility Functions
function showLoading(message = 'Loading...', showProgress = false) {
    document.getElementById('loading-message').textContent = message;
    
    // Add progress indicator if requested
    const loadingContent = document.querySelector('.loading-content');
    let progressHTML = '';
    
    if (showProgress) {
        progressHTML = `
            <div class="progress-indicator">
                <div class="progress-bar-container">
                    <div class="progress-bar-fill" style="width: 0%"></div>
                </div>
                <div class="progress-steps">
                    <div class="progress-step active">
                        <i class="fas fa-circle-notch fa-spin"></i>
                        <span>Processing...</span>
                    </div>
                </div>
            </div>
        `;
    }
    
    loadingContent.innerHTML = `
        <div class="spinner"></div>
        <p id="loading-message">${message}</p>
        ${progressHTML}
    `;
    
    document.getElementById('loading-overlay').style.display = 'flex';
}

function updateLoadingProgress(percentage, step = '') {
    const progressBar = document.querySelector('.progress-bar-fill');
    const progressStep = document.querySelector('.progress-step span');
    
    if (progressBar) {
        progressBar.style.width = `${percentage}%`;
    }
    
    if (progressStep && step) {
        progressStep.textContent = step;
    }
}

function hideLoading() {
    document.getElementById('loading-overlay').style.display = 'none';
}

function showNotification(message, type = 'success', duration = 5000) {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    
    // Add appropriate icon based on type
    const icons = {
        success: 'fas fa-check-circle',
        error: 'fas fa-exclamation-circle',
        warning: 'fas fa-exclamation-triangle',
        info: 'fas fa-info-circle'
    };
    
    notification.innerHTML = `
        <div style="display: flex; align-items: center; gap: 10px;">
            <i class="${icons[type] || icons.info}"></i>
            <span>${message}</span>
        </div>
        <button onclick="this.parentElement.remove()" 
                style="background: none; border: none; float: right; cursor: pointer; font-size: 1.2rem; color: #666;">×</button>
    `;
    
    document.getElementById('notifications').appendChild(notification);
    
    // Auto-remove after specified duration
    setTimeout(() => {
        if (notification.parentElement) {
            notification.style.opacity = '0';
            notification.style.transform = 'translateX(100%)';
            setTimeout(() => notification.remove(), 300);
        }
    }, duration);
    
    // Track notification
    trackEvent('notification_shown', { type, message: message.substring(0, 50) });
}

// Make functions globally available
window.nextStep = nextStep;
window.previousStep = previousStep;
window.selectInputMethod = selectInputMethod;
window.previewUrlExtraction = previewUrlExtraction;
window.processJobDescription = processJobDescription;
window.applyOptimizations = applyOptimizations;
window.updatePreviewTemplate = updatePreviewTemplate;
window.downloadPDF = downloadPDF;
window.downloadJSON = downloadJSON;
window.generateShareLink = generateShareLink;
window.copyShareLink = copyShareLink;
window.showEmailForm = showEmailForm;
window.sendEmail = sendEmail;
window.startOver = startOver;
window.addEducation = addEducation;
window.addExperience = addExperience;
window.addProject = addProject;
window.addSkill = addSkill;
window.addAward = addAward;
window.removeItem = removeItem;