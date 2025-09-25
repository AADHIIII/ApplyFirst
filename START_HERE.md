# 🚀 Resume Optimizer - Start Here

## Quick Start Guide

### 1. **Setup (One-time)**
```bash
# Run the setup script to check dependencies
python3 setup_local.py
```

### 2. **Start the Server**
```bash
# Start the Resume Optimizer server
python3 run_server.py
```

### 3. **Access the Frontend**
Open your browser and go to:
```
http://localhost:8000
```

## 🌐 **What You'll See**

### **Frontend URL**: `http://localhost:8000/`
- Complete Resume Optimizer web interface
- Step-by-step workflow (Profile → Job Description → Optimization → Export)
- Real-time resume preview
- Professional templates

### **API Documentation**: `http://localhost:8000/docs`
- Interactive API documentation
- Test all endpoints directly
- See request/response examples

### **Health Check**: `http://localhost:8000/health`
- System status and health metrics
- Service availability information

## 📱 **Frontend Features to Test**

### **Step 1: Profile Creation**
- Fill out personal information
- Add education, experience, skills
- See instant resume preview

### **Step 2: Job Description**
- Paste job description text
- Or enter job URL (if available)
- System analyzes requirements

### **Step 3: Optimization**
- View match score and analysis
- See optimization recommendations
- Apply suggested improvements

### **Step 4: Export**
- Download PDF resume
- Get shareable link
- Export JSON data

## 🔧 **Troubleshooting**

### **Port Already in Use**
If port 8000 is busy, the server will show an error. Try:
```bash
# Kill any process using port 8000
lsof -ti:8000 | xargs kill -9

# Or use a different port
uvicorn resume_optimizer.api.main:get_app --host 127.0.0.1 --port 8001
```

### **Missing Dependencies**
If you get import errors:
```bash
# Install all requirements
pip install fastapi uvicorn pydantic pydantic-settings google-generativeai reportlab jinja2 requests beautifulsoup4 python-multipart

# Or from requirements file (if available)
pip install -r requirements.txt
```

### **API Key Issues**
The system works without a real Gemini API key:
- Uses mock data for AI analysis
- All features remain functional
- Perfect for testing and development

## 🎯 **Testing Scenarios**

### **Scenario 1: New Graduate**
1. Create profile with education and internship
2. Use job description for "Junior Developer" role
3. See how system identifies skill gaps
4. Apply recommendations and see improvement

### **Scenario 2: Career Changer**
1. Create profile with non-tech background
2. Add recent bootcamp or self-taught skills
3. Use job description for target tech role
4. See optimization suggestions for career transition

### **Scenario 3: Experienced Professional**
1. Create comprehensive profile with multiple roles
2. Use senior-level job description
3. See how system highlights relevant experience
4. Export professional resume

## 📊 **What to Look For**

### **Performance**
- Profile creation should be instant
- Job analysis completes quickly
- Resume export generates immediately

### **Intelligence**
- System identifies relevant skills matches
- Highlights missing requirements
- Provides actionable recommendations
- Shows measurable improvement scores

### **User Experience**
- Smooth workflow progression
- Clear visual feedback
- Professional resume output
- Responsive design on different screen sizes

## 🎉 **Success Indicators**

✅ **Server starts without errors**  
✅ **Frontend loads at localhost:8000**  
✅ **Can create and save profile**  
✅ **Job description processing works**  
✅ **Optimization shows recommendations**  
✅ **Resume export generates PDF**  
✅ **All steps complete smoothly**  

---

**Ready to test? Run `python3 run_server.py` and open http://localhost:8000 in your browser!**