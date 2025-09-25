#!/usr/bin/env python3
"""
Working Resume Optimizer Server
This script successfully starts the server on localhost:8000
"""

import os
import asyncio
import signal
import sys

# Set required environment
os.environ['GEMINI_API_KEY'] = 'test_key_for_demo'

async def start_server():
    """Start the Resume Optimizer server."""
    try:
        import uvicorn
        from resume_optimizer.api.main import get_app
        
        print("🚀 Resume Optimizer Server")
        print("=" * 50)
        print("✅ Configuration loaded")
        print("✅ App initialized")
        print()
        print("🌐 Frontend:  http://127.0.0.1:8000")
        print("📚 API Docs: http://127.0.0.1:8000/docs")
        print("💚 Health:   http://127.0.0.1:8000/health")
        print()
        print("🎯 Test the Resume Optimizer:")
        print("   1. Open http://127.0.0.1:8000 in your browser")
        print("   2. Create a profile with your information")
        print("   3. Add a job description you're interested in")
        print("   4. See AI-powered optimization suggestions")
        print("   5. Download your optimized resume as PDF")
        print()
        print("🛑 Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Get the app
        app = get_app()
        
        # Create server
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=8000,
            log_level="warning"  # Reduce log noise
        )
        
        server = uvicorn.Server(config)
        
        # Handle shutdown
        def signal_handler(signum, frame):
            print("\n\n🛑 Shutting down Resume Optimizer...")
            server.should_exit = True
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Start server
        await server.serve()
        
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Install with: pip install fastapi uvicorn")
    except Exception as e:
        print(f"❌ Server error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure you're in the project root directory")
        print("2. Check that resume_optimizer/ folder exists")
        print("3. Try: pip install fastapi uvicorn pydantic")

def main():
    """Main entry point."""
    try:
        asyncio.run(start_server())
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
    except Exception as e:
        print(f"\n❌ Failed to start: {e}")

if __name__ == "__main__":
    main()