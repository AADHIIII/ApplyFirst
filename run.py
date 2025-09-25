#!/usr/bin/env python3
"""
Simple script to run Resume Optimizer.
Handles port conflicts automatically.
"""

import os
import subprocess
import sys
import time

def kill_port_8000():
    """Kill any process using port 8000."""
    try:
        result = subprocess.run(['lsof', '-ti:8000'], capture_output=True, text=True)
        if result.stdout.strip():
            pids = result.stdout.strip().split('\n')
            for pid in pids:
                if pid:
                    subprocess.run(['kill', '-9', pid], capture_output=True)
            print("✅ Cleared port 8000")
    except:
        pass

def main():
    print("🚀 Starting Resume Optimizer...")
    
    # Kill any existing processes on port 8000
    kill_port_8000()
    
    # Set environment
    os.environ['GEMINI_API_KEY'] = 'test_key'
    
    print("🌐 Server will be available at: http://127.0.0.1:8000")
    print("🛑 Press Ctrl+C to stop")
    print("-" * 50)
    
    try:
        # Run the server
        subprocess.run([sys.executable, 'start_resume_optimizer.py'])
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        kill_port_8000()

if __name__ == "__main__":
    main()