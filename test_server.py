#!/usr/bin/env python3
"""
Test if the server can start and stay running.
"""

import os
import asyncio
import signal
import sys

# Set environment
os.environ['GEMINI_API_KEY'] = 'test_key'

async def test_server():
    """Test server startup."""
    try:
        import uvicorn
        from resume_optimizer.api.main import get_app
        
        print("🚀 Testing Resume Optimizer Server")
        print("=" * 40)
        
        # Get the app
        app = get_app()
        print("✅ App created successfully")
        
        # Create server config
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=8000,
            log_level="info"
        )
        
        server = uvicorn.Server(config)
        
        print("✅ Server configured")
        print("🌐 Starting on http://127.0.0.1:8000")
        print("🛑 Press Ctrl+C to stop")
        print("-" * 40)
        
        # Handle shutdown gracefully
        def signal_handler(signum, frame):
            print("\n🛑 Shutting down server...")
            server.should_exit = True
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Start server
        await server.serve()
        
    except Exception as e:
        print(f"❌ Server failed: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Run the test server."""
    try:
        asyncio.run(test_server())
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()