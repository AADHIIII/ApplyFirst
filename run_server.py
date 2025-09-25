#!/usr/bin/env python3
"""
Local server runner for Resume Optimizer with frontend.
This script starts the FastAPI server with the frontend accessible at localhost.
"""

import os
import sys
import uvicorn
from pathlib import Path

# Set environment variables for local development
os.environ['GEMINI_API_KEY'] = os.getenv('GEMINI_API_KEY', 'demo_api_key_for_local_testing')
os.environ['ENVIRONMENT'] = 'development'

def main():
    """Run the Resume Optimizer server locally."""
    
    print("🚀 Starting Resume Optimizer Server")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("resume_optimizer").exists():
        print("❌ Error: Please run this script from the project root directory")
        print("   Current directory should contain 'resume_optimizer' folder")
        sys.exit(1)
    
    # Check if static files exist
    static_dir = Path("resume_optimizer/static")
    if not static_dir.exists():
        print("❌ Error: Static files not found")
        print(f"   Expected directory: {static_dir}")
        sys.exit(1)
    
    # Check for main files
    index_file = static_dir / "index.html"
    if not index_file.exists():
        print("❌ Error: Frontend index.html not found")
        print(f"   Expected file: {index_file}")
        sys.exit(1)
    
    print("✅ Environment setup complete")
    print("✅ Static files found")
    print("✅ Frontend files ready")
    print()
    
    # Server configuration
    host = "127.0.0.1"  # localhost
    port = 8000
    
    print(f"🌐 Server will be available at:")
    print(f"   Frontend: http://{host}:{port}/")
    print(f"   API Docs: http://{host}:{port}/docs")
    print(f"   Health:   http://{host}:{port}/health")
    print()
    print("📝 To test the frontend:")
    print("   1. Open your browser")
    print(f"   2. Go to http://{host}:{port}/")
    print("   3. Create a profile and test the workflow")
    print()
    print("🛑 Press Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        # Start the server
        uvicorn.run(
            "resume_optimizer.api.main:get_app",
            host=host,
            port=port,
            reload=True,  # Auto-reload on code changes
            log_level="info",
            factory=True,
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Server failed to start: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure port 8000 is not already in use")
        print("2. Check that all dependencies are installed: pip install -r requirements.txt")
        print("3. Ensure you're in the project root directory")
        sys.exit(1)

if __name__ == "__main__":
    main()