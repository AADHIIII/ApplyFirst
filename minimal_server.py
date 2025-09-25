#!/usr/bin/env python3
"""
Minimal server that bypasses configuration issues.
"""

import os
import sys

# Set only required environment variables
os.environ['GEMINI_API_KEY'] = 'test_key'

def main():
    print("🚀 Resume Optimizer - Minimal Server")
    print("=" * 40)
    
    try:
        # Direct uvicorn import and run
        import uvicorn
        
        print("✅ Starting on http://127.0.0.1:8000")
        print("🛑 Press Ctrl+C to stop")
        print("-" * 40)
        
        # Run with minimal configuration
        uvicorn.run(
            "resume_optimizer.api.main:get_app",
            host="127.0.0.1",
            port=8000,
            factory=True,
            log_level="critical"  # Suppress most logs
        )
        
    except ImportError:
        print("❌ Missing uvicorn. Install with:")
        print("   pip install uvicorn fastapi")
    except Exception as e:
        print(f"❌ Server error: {e}")
        print("\nAlternative: Try direct command:")
        print("uvicorn resume_optimizer.api.main:get_app --host 127.0.0.1 --port 8000 --factory")

if __name__ == "__main__":
    main()