#!/usr/bin/env python3
"""
Setup script for local Resume Optimizer development.
This script checks dependencies and prepares the environment.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version < (3, 9):
        print(f"❌ Python {version.major}.{version.minor} is too old")
        print("   Resume Optimizer requires Python 3.9 or newer")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True

def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        'fastapi',
        'uvicorn',
        'pydantic',
        'pydantic-settings',
        'google-generativeai',
        'reportlab',
        'jinja2',
        'requests',
        'beautifulsoup4',
        'python-multipart'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} (missing)")
            missing_packages.append(package)
    
    return missing_packages

def install_dependencies(packages):
    """Install missing dependencies."""
    if not packages:
        return True
    
    print(f"\n📦 Installing {len(packages)} missing packages...")
    
    try:
        cmd = [sys.executable, "-m", "pip", "install"] + packages
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ All packages installed successfully")
            return True
        else:
            print(f"❌ Installation failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Installation error: {e}")
        return False

def check_project_structure():
    """Check if project structure is correct."""
    required_dirs = [
        "resume_optimizer",
        "resume_optimizer/api",
        "resume_optimizer/services",
        "resume_optimizer/models",
        "resume_optimizer/static",
        "tests"
    ]
    
    required_files = [
        "resume_optimizer/__init__.py",
        "resume_optimizer/api/main.py",
        "resume_optimizer/static/index.html",
        "resume_optimizer/static/app.js",
        "resume_optimizer/static/styles.css"
    ]
    
    missing_items = []
    
    # Check directories
    for dir_path in required_dirs:
        if not Path(dir_path).exists():
            print(f"❌ Missing directory: {dir_path}")
            missing_items.append(dir_path)
        else:
            print(f"✅ {dir_path}/")
    
    # Check files
    for file_path in required_files:
        if not Path(file_path).exists():
            print(f"❌ Missing file: {file_path}")
            missing_items.append(file_path)
        else:
            print(f"✅ {file_path}")
    
    return len(missing_items) == 0

def setup_environment():
    """Setup environment variables."""
    env_file = Path(".env")
    
    if not env_file.exists():
        print("📝 Creating .env file for local development...")
        
        env_content = """# Resume Optimizer Local Development Environment
GEMINI_API_KEY=your_gemini_api_key_here
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# Optional: Customize these settings
# SESSION_TTL_MINUTES=60
# API_TIMEOUT_SECONDS=30
# MAX_RETRIES=3
"""
        
        with open(env_file, 'w') as f:
            f.write(env_content)
        
        print(f"✅ Created {env_file}")
        print("   Please edit .env and add your Gemini API key")
    else:
        print(f"✅ Environment file exists: {env_file}")
    
    return True

def main():
    """Run the setup process."""
    print("🔧 Resume Optimizer - Local Setup")
    print("=" * 40)
    
    # Check Python version
    print("\n1. Checking Python version...")
    if not check_python_version():
        sys.exit(1)
    
    # Check project structure
    print("\n2. Checking project structure...")
    if not check_project_structure():
        print("\n❌ Project structure is incomplete")
        print("   Make sure you're in the correct directory")
        sys.exit(1)
    
    # Check dependencies
    print("\n3. Checking dependencies...")
    missing = check_dependencies()
    
    if missing:
        print(f"\n📦 Found {len(missing)} missing packages")
        install_choice = input("Install missing packages? (y/n): ").lower().strip()
        
        if install_choice == 'y':
            if not install_dependencies(missing):
                print("❌ Failed to install dependencies")
                sys.exit(1)
        else:
            print("⚠️  Skipping dependency installation")
            print("   You may need to install them manually:")
            print(f"   pip install {' '.join(missing)}")
    
    # Setup environment
    print("\n4. Setting up environment...")
    setup_environment()
    
    # Final instructions
    print("\n🎉 Setup Complete!")
    print("=" * 40)
    print("Next steps:")
    print("1. Edit .env file and add your Gemini API key (optional for testing)")
    print("2. Run the server: python3 run_server.py")
    print("3. Open http://localhost:8000 in your browser")
    print("4. Test the Resume Optimizer frontend!")
    print()
    print("For testing without API key:")
    print("- The system will work with mock data")
    print("- All core features will be functional")
    print("- AI analysis will use simulated responses")

if __name__ == "__main__":
    main()