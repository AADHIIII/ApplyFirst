#!/usr/bin/env python3
"""
Simple, stable server for Resume Optimizer.
Minimal dependencies to avoid terminal crashes.
"""

import os
import sys
from pathlib import Path

# Set minimal environment
os.environ['GEMINI_API_KEY'] = 'demo_key'
os.environ['TESTING'] = 'true'

def check_basic_requirements():
    """Check only essential requirements."""
    try:
        import fastapi
        import uvicorn
        print("✅ FastAPI and Uvicorn available")
        return True
    except ImportError as e:
        print(f"❌ Missing requirement: {e}")
        print("Install with: pip install fastapi uvicorn")
        return False

def main():
    """Run simple server."""
    print("🚀 Resume Optimizer - Simple Server")
    print("=" * 40)
    
    if not check_basic_requirements():
        sys.exit(1)
    
    if not Path("resume_optimizer").exists():
        print("❌ Run from project root directory")
        sys.exit(1)
    
    print("✅ Starting server...")
    print("📱 Frontend: http://127.0.0.1:8000")
    print("📚 API Docs: http://127.0.0.1:8000/docs")
    print("🛑 Press Ctrl+C to stop")
    print("-" * 40)
    
    try:
        import uvicorn
        uvicorn.run(
            "resume_optimizer.api.main:get_app",
            host="127.0.0.1",
            port=8000,
            reload=False,  # Disable reload to prevent crashes
            log_level="error",  # Minimal logging
            factory=True
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTry: pip install fastapi uvicorn")

if __name__ == "__main__":
    main()