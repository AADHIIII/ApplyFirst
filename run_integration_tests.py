#!/usr/bin/env python3
"""
Comprehensive integration test runner for Resume Optimizer.

This script runs all integration tests to validate the complete end-to-end workflow
and verify that all requirements are met.
"""

import os
import sys
import subprocess
import time
from pathlib import Path


def run_command(command, description):
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"Duration: {duration:.2f} seconds")
        
        if result.returncode == 0:
            print(f"✅ SUCCESS: {description}")
            if result.stdout:
                print("STDOUT:")
                print(result.stdout)
        else:
            print(f"❌ FAILED: {description}")
            print(f"Return code: {result.returncode}")
            if result.stdout:
                print("STDOUT:")
                print(result.stdout)
            if result.stderr:
                print("STDERR:")
                print(result.stderr)
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print(f"❌ TIMEOUT: {description} (exceeded 5 minutes)")
        return False
    except Exception as e:
        print(f"❌ ERROR: {description} - {str(e)}")
        return False


def check_environment():
    """Check that the environment is properly set up for testing."""
    print("Checking environment setup...")
    
    # Check Python version
    python_version = sys.version_info
    if python_version < (3, 9):
        print(f"❌ Python {python_version.major}.{python_version.minor} is too old. Need Python 3.9+")
        return False
    
    print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # Check if we're in the right directory
    if not Path("resume_optimizer").exists():
        print("❌ Not in the correct directory. Please run from the project root.")
        return False
    
    print("✅ In correct project directory")
    
    # Set test environment variables
    os.environ['GEMINI_API_KEY'] = 'test_api_key_for_integration_tests'
    os.environ['TESTING'] = 'true'
    
    print("✅ Environment variables set")
    
    return True


def run_integration_tests():
    """Run all integration tests."""
    print("\n" + "="*80)
    print("RESUME OPTIMIZER - COMPREHENSIVE INTEGRATION TEST SUITE")
    print("="*80)
    
    if not check_environment():
        return False
    
    # Test categories to run
    test_categories = [
        {
            "name": "Unit Tests - Core Models",
            "command": "python -m pytest tests/test_models.py -v",
            "description": "Validate core data models and validation"
        },
        {
            "name": "Unit Tests - Services",
            "command": "python -m pytest tests/test_profile_service.py tests/test_job_description_service.py tests/test_optimization_service.py tests/test_export_service.py tests/test_analytics_service.py -v",
            "description": "Test individual service functionality"
        },
        {
            "name": "API Integration Tests",
            "command": "python -m pytest tests/test_api_integration.py -v",
            "description": "Test API endpoints and middleware"
        },
        {
            "name": "Service Integration Tests",
            "command": "python -m pytest tests/test_service_integration.py -v",
            "description": "Test services working together"
        },
        {
            "name": "Profile Integration Tests",
            "command": "python -m pytest tests/test_profile_integration.py -v",
            "description": "Test complete profile workflow"
        },
        {
            "name": "Optimization Integration Tests",
            "command": "python -m pytest tests/test_optimization_integration.py -v",
            "description": "Test optimization and scoring workflow"
        },
        {
            "name": "End-to-End Integration Tests",
            "command": "python -m pytest tests/test_end_to_end_integration.py -v",
            "description": "Test complete user journey from start to finish"
        },
        {
            "name": "Requirements Validation Tests",
            "command": "python -m pytest tests/test_requirements_validation.py -v",
            "description": "Validate all specification requirements"
        },
        {
            "name": "Error Handling Integration Tests",
            "command": "python -m pytest tests/test_error_integration.py -v",
            "description": "Test error handling and recovery"
        },
        {
            "name": "Analytics Integration Tests",
            "command": "python -m pytest tests/test_analytics_integration.py -v",
            "description": "Test analytics and KPI tracking"
        },
        {
            "name": "Performance Tests",
            "command": "python -m pytest tests/test_performance.py -v",
            "description": "Test performance requirements and optimization"
        }
    ]
    
    # Track results
    results = []
    total_start_time = time.time()
    
    for test_category in test_categories:
        success = run_command(
            test_category["command"],
            test_category["description"]
        )
        
        results.append({
            "name": test_category["name"],
            "success": success
        })
    
    # Run comprehensive test suite
    print(f"\n{'='*60}")
    print("Running Comprehensive Test Suite")
    print(f"{'='*60}")
    
    comprehensive_success = run_command(
        "python -m pytest tests/ -v --tb=short -x",
        "Complete test suite with fail-fast"
    )
    
    results.append({
        "name": "Comprehensive Test Suite",
        "success": comprehensive_success
    })
    
    total_end_time = time.time()
    total_duration = total_end_time - total_start_time
    
    # Print summary
    print(f"\n{'='*80}")
    print("INTEGRATION TEST RESULTS SUMMARY")
    print(f"{'='*80}")
    print(f"Total Duration: {total_duration:.2f} seconds ({total_duration/60:.1f} minutes)")
    print()
    
    passed = 0
    failed = 0
    
    for result in results:
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{status} - {result['name']}")
        
        if result["success"]:
            passed += 1
        else:
            failed += 1
    
    print(f"\nSummary: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n🎉 ALL INTEGRATION TESTS PASSED! 🎉")
        print("The Resume Optimizer is ready for deployment.")
        return True
    else:
        print(f"\n💥 {failed} TEST CATEGORIES FAILED")
        print("Please review the failures above and fix issues before deployment.")
        return False


def run_performance_validation():
    """Run specific performance validation tests."""
    print(f"\n{'='*60}")
    print("PERFORMANCE VALIDATION")
    print(f"{'='*60}")
    
    performance_tests = [
        {
            "name": "API Response Time Test",
            "command": "python -c \"import time; from fastapi.testclient import TestClient; from resume_optimizer.api.main import create_app; import os; os.environ['GEMINI_API_KEY']='test'; app=create_app(); client=TestClient(app); start=time.time(); r=client.get('/health'); end=time.time(); print(f'Health check: {(end-start)*1000:.1f}ms'); assert (end-start) < 1.0\"",
            "description": "API health check under 1 second"
        },
        {
            "name": "Profile Creation Performance",
            "command": "python -c \"import asyncio; from resume_optimizer.services.profile import ProfileService; from resume_optimizer.models.profile import ProfileData; import time; import os; os.environ['GEMINI_API_KEY']='test'; async def test(): s=ProfileService(); start=time.time(); p=await s.create_profile(ProfileData(name='Test', email='test@test.com', phone='123', location='Test')); end=time.time(); print(f'Profile creation: {(end-start)*1000:.1f}ms'); assert (end-start) < 5.0; s.cleanup(); asyncio.run(test())\"",
            "description": "Profile creation under 5 seconds"
        }
    ]
    
    all_passed = True
    
    for test in performance_tests:
        success = run_command(test["command"], test["description"])
        if not success:
            all_passed = False
    
    return all_passed


def main():
    """Main test runner function."""
    print("Resume Optimizer - Integration Test Runner")
    print("=========================================")
    
    # Run integration tests
    integration_success = run_integration_tests()
    
    # Run performance validation
    performance_success = run_performance_validation()
    
    # Final result
    if integration_success and performance_success:
        print(f"\n{'='*80}")
        print("🎉 ALL TESTS PASSED - SYSTEM READY FOR DEPLOYMENT! 🎉")
        print(f"{'='*80}")
        sys.exit(0)
    else:
        print(f"\n{'='*80}")
        print("❌ SOME TESTS FAILED - PLEASE REVIEW AND FIX ISSUES")
        print(f"{'='*80}")
        sys.exit(1)


if __name__ == "__main__":
    main()