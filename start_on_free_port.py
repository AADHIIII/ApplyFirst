#!/usr/bin/env python3
"""
Start Resume Optimizer on the first available port.
"""

import os
import socket
import asyncio
import uvicorn

# Set environment
os.environ['GEMINI_API_KEY'] = 'test_key'

def find_free_port():
    """Find a free port starting from 8000."""
    for port in range(8000, 8010):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return port
        except OSError:
            continue
    return 8000  # fallback

async def start_server():
    """Start server on free port."""
    try:
        from resume_optimizer.api.main import get_app
        
        port = find_free_port()
        
        print("🚀 Resume Optimizer Server")
        print("=" * 50)
        print(f"🌐 Frontend:  http://127.0.0.1:{port}")
        print(f"📚 API Docs: http://127.0.0.1:{port}/docs")
        print(f"💚 Health:   http://127.0.0.1:{port}/health")
        print()
        print("🎯 Open the Frontend URL in your browser!")
        print("🛑 Press Ctrl+C to stop")
        print("=" * 50)
        
        app = get_app()
        
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=port,
            log_level="warning"
        )
        
        server = uvicorn.Server(config)
        await server.serve()
        
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    try:
        asyncio.run(start_server())
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")

if __name__ == "__main__":
    main()