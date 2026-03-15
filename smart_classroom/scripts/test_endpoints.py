"""
End-to-end API testing script.
Tests all backend endpoints.
"""

import requests
import json
from typing import Dict, Any
import time


API_BASE_URL = "http://localhost:8000/api/v1"
API_TOKEN = "default-dev-token"

HEADERS = {
    "x-api-token": API_TOKEN,
    "Content-Type": "application/json"
}


def print_test(name: str):
    """Print test header."""
    print("\n" + "=" * 60)
    print(f"  TEST: {name}")
    print("=" * 60)


def print_result(success: bool, message: str):
    """Print test result."""
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")


def test_health_check():
    """Test health check endpoint."""
    print_test("Health Check")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        success = response.status_code == 200
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json()
            print(f"  Service: {data.get('service', 'N/A')}")
            print(f"  Status: {data.get('status', 'N/A')}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_upload_material():
    """Test material upload endpoint."""
    print_test("Upload Material")
    
    try:
        payload = {
            "title": "Test Lecture",
            "content": "This is test content about machine learning.",
            "material_type": "text",
            "course_id": "TEST101"
        }
        
        response = requests.post(
            f"{API_BASE_URL}/upload_material",
            json=payload,
            headers=HEADERS,
            timeout=10
        )
        
        success = response.status_code == 200
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json()
            print(f"  Material ID: {data.get('material_id', 'N/A')}")
            return data.get('material_id')
        
        return None
    except Exception as e:
        print_result(False, f"Error: {e}")
        return None


def test_generate_notes():
    """Test note generation endpoint."""
    print_test("Generate Notes")
    
    try:
        payload = {
            "content": "Machine learning is a subset of AI. It includes supervised and unsupervised learning.",
            "style": "structured",
            "include_summary": True
        }
        
        response = requests.post(
            f"{API_BASE_URL}/generate_notes",
            json=payload,
            headers=HEADERS,
            timeout=30
        )
        
        success = response.status_code == 200 and response.json().get("success", False)
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json().get("data", {})
            print(f"  Title: {data.get('title', 'N/A')}")
            print(f"  Sections: {len(data.get('sections', []))}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_ask_ai():
    """Test AI question answering endpoint."""
    print_test("Ask AI")
    
    try:
        payload = {
            "question": "What is machine learning?",
            "context": None,
            "session_id": "test_session",
            "use_rag": True
        }
        
        response = requests.post(
            f"{API_BASE_URL}/ask_ai",
            json=payload,
            headers=HEADERS,
            timeout=30
        )
        
        success = response.status_code == 200
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json().get("data", {})
            answer = data.get("answer", "")
            print(f"  Answer length: {len(answer)} chars")
            print(f"  Confidence: {data.get('confidence', 0):.2f}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_generate_quiz():
    """Test quiz generation endpoint."""
    print_test("Generate Quiz")
    
    try:
        payload = {
            "topic": "Python Programming",
            "num_questions": 3,
            "difficulty": "medium",
            "question_types": ["mcq", "fill_blank"]
        }
        
        response = requests.post(
            f"{API_BASE_URL}/generate_quiz",
            json=payload,
            headers=HEADERS,
            timeout=30
        )
        
        success = response.status_code == 200 and response.json().get("success", False)
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json().get("data", {})
            print(f"  Topic: {data.get('topic', 'N/A')}")
            print(f"  Questions: {len(data.get('questions', []))}")
            print(f"  Total Points: {data.get('total_points', 0)}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_track_engagement():
    """Test engagement tracking endpoint."""
    print_test("Track Engagement")
    
    try:
        payload = {
            "student_id": "test_student",
            "event_type": "test_event",
            "session_id": "test_session",
            "metadata": {"test": True}
        }
        
        response = requests.post(
            f"{API_BASE_URL}/track_engagement",
            json=payload,
            headers=HEADERS,
            timeout=10
        )
        
        success = response.status_code == 200 and response.json().get("success", False)
        print_result(success, f"Status: {response.status_code}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_get_summary():
    """Test session summary endpoint."""
    print_test("Get Session Summary")
    
    try:
        response = requests.get(
            f"{API_BASE_URL}/summary/test_session",
            headers=HEADERS,
            timeout=30
        )
        
        success = response.status_code == 200
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json().get("data", {})
            print(f"  Session ID: {data.get('session_id', 'N/A')}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_list_notes():
    """Test list notes endpoint."""
    print_test("List Notes")
    
    try:
        response = requests.get(
            f"{API_BASE_URL}/notes?limit=10",
            headers=HEADERS,
            timeout=10
        )
        
        success = response.status_code == 200
        print_result(success, f"Status: {response.status_code}")
        
        if success:
            data = response.json()
            print(f"  Count: {data.get('count', 0)}")
        
        return success
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("  🧪 SMART CLASSROOM API TESTING")
    print("=" * 60)
    print(f"\nAPI Base URL: {API_BASE_URL}")
    print(f"API Token: {API_TOKEN[:10]}...")
    
    # Check if backend is running
    print("\n🔍 Checking backend availability...")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("❌ Backend is not responding correctly!")
            print("Please start the backend: python backend/main.py")
            return
    except:
        print("❌ Cannot connect to backend!")
        print("Please start the backend: python backend/main.py")
        return
    
    print("✅ Backend is running\n")
    
    # Run tests
    results = []
    
    results.append(("Health Check", test_health_check()))
    time.sleep(0.5)
    
    results.append(("Upload Material", test_upload_material() is not None))
    time.sleep(0.5)
    
    results.append(("Generate Notes", test_generate_notes()))
    time.sleep(0.5)
    
    results.append(("Ask AI", test_ask_ai()))
    time.sleep(0.5)
    
    results.append(("Generate Quiz", test_generate_quiz()))
    time.sleep(0.5)
    
    results.append(("Track Engagement", test_track_engagement()))
    time.sleep(0.5)
    
    results.append(("Get Summary", test_get_summary()))
    time.sleep(0.5)
    
    results.append(("List Notes", test_list_notes()))
    
    # Summary
    print("\n" + "=" * 60)
    print("  📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for name, success in results:
        status = "✅" if success else "❌"
        print(f"{status} {name}")
    
    print(f"\n📈 Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")


if __name__ == "__main__":
    main()
