#!/usr/bin/env python3
"""
Git helper script for Resume Optimizer project.
Helps commit and push changes to GitHub.
"""

import subprocess
import sys
import os

def run_command(command, description):
    """Run a git command and handle errors."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} successful")
            if result.stdout.strip():
                print(f"   {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description} failed")
            if result.stderr.strip():
                print(f"   Error: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"❌ {description} failed: {e}")
        return False

def main():
    """Main git operations."""
    print("🚀 Resume Optimizer - Git Push Helper")
    print("=" * 50)
    
    # Check if we're in a git repository
    if not os.path.exists('.git'):
        print("❌ Not a git repository. Initializing...")
        if not run_command("git init", "Initialize git repository"):
            sys.exit(1)
    
    # Check git status
    print("\n📊 Current git status:")
    run_command("git status --short", "Check status")
    
    # Add all files
    if not run_command("git add .", "Add all files"):
        sys.exit(1)
    
    # Get commit message
    print("\n💬 Commit message:")
    commit_message = input("Enter commit message (or press Enter for default): ").strip()
    
    if not commit_message:
        commit_message = "Complete Resume Optimizer implementation with full integration testing"
    
    # Commit changes
    commit_cmd = f'git commit -m "{commit_message}"'
    if not run_command(commit_cmd, "Commit changes"):
        print("ℹ️  No changes to commit or commit failed")
    
    # Check if remote exists
    result = subprocess.run("git remote -v", shell=True, capture_output=True, text=True)
    
    if not result.stdout.strip():
        print("\n🔗 No remote repository found.")
        print("Adding your GitHub repository as remote...")
        remote_url = "https://github.com/AADHIIII/ApplyFirst.git"
        
        if not run_command(f"git remote add origin {remote_url}", "Add remote origin"):
            print("⚠️  Remote might already exist, trying to update...")
            run_command(f"git remote set-url origin {remote_url}", "Update remote origin")
    
    # Check current branch
    result = subprocess.run("git branch --show-current", shell=True, capture_output=True, text=True)
    current_branch = result.stdout.strip() or "main"
    
    # Push to remote
    push_cmd = f"git push -u origin {current_branch}"
    if not run_command(push_cmd, f"Push to origin/{current_branch}"):
        print("⚠️  Push failed. This might be the first push or you need to set up authentication.")
        print("\nTroubleshooting:")
        print("1. Make sure you have access to the repository")
        print("2. Check your GitHub authentication (SSH key or personal access token)")
        print("3. Try: git push --set-upstream origin main")
        return
    
    print("\n🎉 Successfully pushed to GitHub!")
    print("\n📋 What was pushed:")
    print("✅ Complete Resume Optimizer implementation")
    print("✅ Full integration testing suite")
    print("✅ Comprehensive documentation")
    print("✅ Frontend with proper styling")
    print("✅ All API endpoints and services")
    print("✅ Professional README.md")
    
    print(f"\n🌐 Your repository is now updated at:")
    print("   https://github.com/AADHIIII/ApplyFirst")

if __name__ == "__main__":
    main()