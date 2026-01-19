#!/usr/bin/env python
"""
Simple API test script to verify endpoints are working.

Usage:
    python test_api.py
"""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def print_test(name: str, passed: bool, message: str = ""):
    """Print test result."""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {name}")
    if message:
        print(f"       {message}")


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    passed = response.status_code == 200 and response.json()["status"] == "healthy"
    print_test("Health Check", passed, f"Status: {response.status_code}")
    return passed


def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    passed = response.status_code == 200
    print_test("Root Endpoint", passed, f"Service: {response.json().get('service')}")
    return passed


def test_single_ocr():
    """Test single OCR endpoint."""
    request_data = {
        "image": "https://example.com/test.jpg",
        "language": "en",
        "preprocessing": ["denoise"],
        "output_format": "json"
    }
    response = client.post("/api/v1/ocr", json=request_data)
    passed = response.status_code == 200 and "job_id" in response.json()
    print_test(
        "Single OCR",
        passed,
        f"Job ID: {response.json().get('job_id', 'N/A')}"
    )
    return passed


def test_batch_ocr():
    """Test batch OCR endpoint."""
    request_data = {
        "images": [
            "https://example.com/page1.jpg",
            "https://example.com/page2.jpg"
        ],
        "language": "en",
        "async_processing": True
    }
    response = client.post("/api/v1/ocr/batch", json=request_data)
    passed = response.status_code == 202 and "job_id" in response.json()
    print_test(
        "Batch OCR",
        passed,
        f"Job ID: {response.json().get('job_id', 'N/A')}"
    )
    return passed, response.json().get("job_id")


def _test_job_status(job_id: str):
    """Test job status endpoint (helper, requires job_id)."""
    response = client.get(f"/api/v1/ocr/status/{job_id}")
    passed = response.status_code == 200 and "status" in response.json()
    print_test(
        "Job Status",
        passed,
        f"Status: {response.json().get('status', 'N/A')}"
    )
    return passed


def test_create_demo_result():
    """Test creating a demo result."""
    response = client.post("/api/v1/result/demo")
    passed = response.status_code == 200 and "result_id" in response.json()
    print_test(
        "Create Demo Result",
        passed,
        f"Result ID: {response.json().get('result_id', 'N/A')}"
    )
    return passed, response.json().get("result_id")


def _test_update_text(result_id: str):
    """Test updating text (helper, requires result_id)."""
    request_data = {
        "text": "Updated text content",
        "confidence": 0.95,
        "metadata": {"test": "true"}
    }
    response = client.put(
        f"/api/v1/result/{result_id}/text?user_id=test_user",
        json=request_data
    )
    passed = response.status_code == 200 and response.json()["status"] == "success"
    print_test("Update Text", passed, f"Updated: {response.json().get('new_value', 'N/A')}")
    return passed


def _test_update_bbox(result_id: str):
    """Test updating bounding box (helper, requires result_id)."""
    request_data = {
        "bbox": [[100, 100], [200, 100], [200, 150], [100, 150]],
        "confidence": 0.98
    }
    response = client.put(
        f"/api/v1/result/{result_id}/bbox?user_id=test_user",
        json=request_data
    )
    passed = response.status_code == 200 and response.json()["status"] == "success"
    print_test("Update BBox", passed)
    return passed


def _test_verify_result(result_id: str):
    """Test verifying a result (helper, requires result_id)."""
    request_data = {
        "verified": True,
        "verifier": "test_user",
        "corrections": ["Test correction"],
        "notes": "Test verification"
    }
    response = client.post(f"/api/v1/result/{result_id}/verify", json=request_data)
    passed = response.status_code == 200 and response.json()["verified"] is True
    print_test("Verify Result", passed)
    return passed


def _test_get_history(result_id: str):
    """Test getting edit history (helper, requires result_id)."""
    response = client.get(f"/api/v1/result/{result_id}/history")
    passed = response.status_code == 200 and "history" in response.json()
    total_changes = response.json().get("total_changes", 0)
    print_test("Get History", passed, f"Total changes: {total_changes}")
    return passed


def test_validation_error():
    """Test validation error handling."""
    request_data = {
        "image": "invalid",  # Too short to be valid
        "language": "en"
    }
    response = client.post("/api/v1/ocr", json=request_data)
    passed = response.status_code == 422
    print_test("Validation Error Handling", passed, "Correctly rejected invalid input")
    return passed


def test_not_found():
    """Test 404 handling."""
    response = client.get("/api/v1/ocr/status/nonexistent_job")
    passed = response.status_code == 404
    print_test("404 Handling", passed)
    return passed


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*60)
    print("🧪 Running PaddleOCR API Tests")
    print("="*60 + "\n")

    results = []

    # Basic endpoints
    print("📍 Testing Basic Endpoints:")
    results.append(test_health_check())
    results.append(test_root_endpoint())
    print()

    # OCR endpoints
    print("🔍 Testing OCR Endpoints:")
    results.append(test_single_ocr())
    batch_passed, job_id = test_batch_ocr()
    results.append(batch_passed)
    if job_id:
        results.append(_test_job_status(job_id))
    print()

    # Editor endpoints
    print("✏️  Testing Editor Endpoints:")
    demo_passed, result_id = test_create_demo_result()
    results.append(demo_passed)
    if result_id:
        results.append(_test_update_text(result_id))
        results.append(_test_update_bbox(result_id))
        results.append(_test_verify_result(result_id))
        results.append(_test_get_history(result_id))
    print()

    # Error handling
    print("⚠️  Testing Error Handling:")
    results.append(test_validation_error())
    results.append(test_not_found())
    print()

    # Summary
    total = len(results)
    passed = sum(results)
    failed = total - passed

    print("="*60)
    print("📊 Test Summary:")
    print(f"   Total:  {total}")
    print(f"   Passed: {passed} ✅")
    print(f"   Failed: {failed} ❌")
    print("="*60)

    if failed == 0:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
