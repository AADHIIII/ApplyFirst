#!/usr/bin/env python3
"""
Robust Resume Optimizer server that finds an available port.
"""

import os
import socket
import sys
import asyncio
import signal

# Set environment
os.environ['GEMINI_API_KEY'] = 'test_key'

def find_free_port(start_port=8000, max_port=8010):
    """Find a free port starting from start_port."""
    for port in range(start_port, max_port):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return port
        except OSError:
            continue
    return None

async def start_server():
    """Start the server on an available port."""
    try:
        import uvicorn
        from resume_optimizer.api.main import get_app
        
        # Find available port
        port = find_free_port()
        if not port:
            print("❌ No available ports found (8000-8009)")
            return
        
        print("🚀 Resume Optimizer Server")
        print("=" * 50)
        print(f"🌐 Frontend:  http://127.0.0.1:{port}")
        print(f"📚 API Docs: http://127.0.0.1:{port}/docs")
        print(f"💚 Health:   http://127.0.0.1:{port}/health")
        print()
        print("🎯 Open your browser and go to:")
        print(f"   http://127.0.0.1:{port}")
        print()
        print("🛑 Press Ctrl+C to stop")
        print("=" * 50)
        
        # Get app
        app = get_app()
        
        # Create server
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=port,
            log_level="warning"
        )
        
        server = uvicorn.Server(config)
        
        # Handle shutdown
        def signal_handler(signum, frame):
            print(f"\n🛑 Shutting down server on port {port}...")
            server.should_exit = True
        
        signal.signal(signal.SIGINT, signal_handler)
        
        # Start server
        await server.serve()
        
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Install: pip install fastapi uvicorn")
    except Exception as e:
        print(f"❌ Server error: {e}")

def main():
    """Main entry point."""
    try:
        asyncio.run(start_server())
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
    except Exception as e:
        print(f"❌ Failed: {e}")

if __name__ == "__main__":
    main()