# 🚀 Resume Optimizer - Quick Start (Terminal-Safe)

## If Your Terminal is Crashing

### **Option 1: Simple Server (Recommended)**
```bash
python3 simple_server.py
```

### **Option 2: Direct Uvicorn**
```bash
uvicorn resume_optimizer.api.main:get_app --host 127.0.0.1 --port 8000 --factory
```

### **Option 3: Minimal Dependencies**
```bash
pip install fastapi uvicorn
python3 -c "
import uvicorn
uvicorn.run('resume_optimizer.api.main:get_app', host='127.0.0.1', port=8000, factory=True)
"
```

## 🌐 **Access the Frontend**

Once any server starts successfully:

**Frontend URL**: http://127.0.0.1:8000  
**API Docs**: http://127.0.0.1:8000/docs  
**Health Check**: http://127.0.0.1:8000/health  

## 🔧 **If Still Having Issues**

### **Check Python Version**
```bash
python3 --version
# Should be 3.9 or higher
```

### **Install Only Essential Packages**
```bash
pip install fastapi uvicorn pydantic
```

### **Test Basic Import**
```bash
python3 -c "import fastapi, uvicorn; print('✅ Ready')"
```

### **Alternative: Use Python HTTP Server**
If FastAPI won't work, serve static files only:
```bash
cd resume_optimizer/static
python3 -m http.server 8080
# Then visit: http://127.0.0.1:8080
```

## 📱 **What You Should See**

### **Working Frontend**
- Resume Optimizer interface loads
- Can fill out profile form
- Step-by-step workflow visible
- Professional design with progress bar

### **Working API**
- `/docs` shows interactive API documentation
- `/health` returns system status
- Profile endpoints accept data

## 🎯 **Test the Core Features**

1. **Profile Creation**: Fill out personal info, education, experience
2. **Job Description**: Paste any job posting text  
3. **Optimization**: See match scores and recommendations
4. **Export**: Download resume as PDF or JSON

## 🆘 **Still Not Working?**

### **Minimal Test**
```bash
# Test if the main module loads
python3 -c "from resume_optimizer.api.main import create_app; print('✅ App loads')"
```

### **Check File Structure**
```bash
ls resume_optimizer/
# Should show: api/ models/ services/ static/ templates/
```

### **Use Docker (Alternative)**
If Python environment is problematic:
```bash
# Create simple Dockerfile
echo "FROM python:3.9
COPY . /app
WORKDIR /app
RUN pip install fastapi uvicorn pydantic
CMD uvicorn resume_optimizer.api.main:get_app --host 0.0.0.0 --port 8000 --factory" > Dockerfile

docker build -t resume-optimizer .
docker run -p 8000:8000 resume-optimizer
```

---

**Goal**: Get http://127.0.0.1:8000 working in your browser so you can test the Resume Optimizer frontend! 🎉