"""Tests for Batch Processing (API routes and services)."""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import patch, MagicMock, AsyncMock

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes.ocr import JOBS_DB, RESULTS_DB, process_single_image, process_batch_images
from src.api.models import JobStatus


@pytest.fixture
def client():
    """Create a test client."""
    # Clear the in-memory databases before each test
    JOBS_DB.clear()
    RESULTS_DB.clear()
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_jobs():
    """Clear jobs database before each test."""
    JOBS_DB.clear()
    RESULTS_DB.clear()


class TestBatchOCREndpoint:
    """Test batch OCR API endpoint."""

    def test_batch_ocr_async(self, client):
        """Test async batch OCR processing."""
        response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": [
                    "data:image/png;base64,iVBORw0KGgo=",
                    "data:image/png;base64,iVBORw0KGgo=",
                ],
                "language": "en",
                "preprocessing": ["deskew"],
                "async_processing": True,
            }
        )

        assert response.status_code == 202
        data = response.json()

        assert data["status"] == "pending"
        assert "job_id" in data
        assert data["total_images"] == 2
        assert data["processed_images"] == 0
        assert "results_url" in data

    def test_batch_ocr_sync(self, client):
        """Test synchronous batch OCR processing."""
        response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": [
                    "data:image/png;base64,iVBORw0KGgo=",
                ],
                "language": "en",
                "async_processing": False,
            }
        )

        assert response.status_code == 202
        data = response.json()

        assert data["status"] == "completed"
        assert data["total_images"] == 1
        assert data["processed_images"] == 1

    def test_batch_ocr_invalid_request(self, client):
        """Test batch OCR with invalid request."""
        response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": [],  # Empty list
                "language": "en",
            }
        )

        # Should fail validation
        assert response.status_code in [400, 422]


class TestJobStatusEndpoint:
    """Test job status endpoint."""

    def test_get_job_status_pending(self, client):
        """Test getting status of pending job."""
        # Create a batch job first
        batch_response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": ["data:image/png;base64,iVBORw0KGgo="],
                "language": "en",
                "async_processing": True,
            }
        )

        job_id = batch_response.json()["job_id"]

        # Get status
        status_response = client.get(f"/api/v1/ocr/status/{job_id}")

        assert status_response.status_code == 200
        data = status_response.json()

        assert data["job_id"] == job_id
        assert data["status"] in ["pending", "processing", "completed"]

    def test_get_job_status_not_found(self, client):
        """Test getting status of non-existent job."""
        response = client.get("/api/v1/ocr/status/non_existent_job")

        assert response.status_code == 404
        data = response.json()
        assert "JOB_NOT_FOUND" in str(data)


class TestJobResultEndpoint:
    """Test job result endpoint."""

    def test_get_job_result_completed(self, client):
        """Test getting result of completed job."""
        # Create and wait for job completion
        batch_response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": ["data:image/png;base64,iVBORw0KGgo="],
                "language": "en",
                "async_processing": False,  # Sync to ensure completion
            }
        )

        job_id = batch_response.json()["job_id"]

        # Get results
        result_response = client.get(f"/api/v1/ocr/result/{job_id}")

        assert result_response.status_code == 200
        data = result_response.json()

        assert data["job_id"] == job_id
        assert "results" in data
        assert data["total_images"] == 1

    def test_get_job_result_not_found(self, client):
        """Test getting result of non-existent job."""
        response = client.get("/api/v1/ocr/result/non_existent_job")

        assert response.status_code == 404

    def test_get_job_result_with_pagination(self, client):
        """Test getting paginated results."""
        # Create job with multiple images
        batch_response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": [
                    "data:image/png;base64,iVBORw0KGgo=",
                    "data:image/png;base64,iVBORw0KGgo=",
                    "data:image/png;base64,iVBORw0KGgo=",
                ],
                "language": "en",
                "async_processing": False,
            }
        )

        job_id = batch_response.json()["job_id"]

        # Get paginated results
        result_response = client.get(
            f"/api/v1/ocr/result/{job_id}?page=1&page_size=2"
        )

        assert result_response.status_code == 200
        data = result_response.json()

        assert data["page"] == 1
        assert data["page_size"] == 2


class TestDeleteJobEndpoint:
    """Test job deletion endpoint."""

    def test_delete_pending_job(self, client):
        """Test deleting/cancelling a pending job."""
        # Create a job
        batch_response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": ["data:image/png;base64,iVBORw0KGgo="],
                "language": "en",
                "async_processing": True,
            }
        )

        job_id = batch_response.json()["job_id"]

        # Delete the job
        delete_response = client.delete(f"/api/v1/ocr/job/{job_id}")

        assert delete_response.status_code == 200
        data = delete_response.json()
        assert data["status"] == "success"

        # Verify job is gone
        status_response = client.get(f"/api/v1/ocr/status/{job_id}")
        assert status_response.status_code == 404

    def test_delete_completed_job(self, client):
        """Test deleting a completed job."""
        # Create and complete a job
        batch_response = client.post(
            "/api/v1/ocr/batch",
            json={
                "images": ["data:image/png;base64,iVBORw0KGgo="],
                "language": "en",
                "async_processing": False,
            }
        )

        job_id = batch_response.json()["job_id"]

        # Delete the job
        delete_response = client.delete(f"/api/v1/ocr/job/{job_id}")

        assert delete_response.status_code == 200

    def test_delete_non_existent_job(self, client):
        """Test deleting a non-existent job."""
        response = client.delete("/api/v1/ocr/job/non_existent_job")

        assert response.status_code == 404


class TestProcessSingleImage:
    """Test process_single_image function."""

    @pytest.mark.asyncio
    async def test_process_single_image(self):
        """Test single image processing."""
        results, processing_time, image_size = await process_single_image(
            image="data:image/png;base64,iVBORw0KGgo=",
            language="en",
            preprocessing=["deskew"],
        )

        assert isinstance(results, list)
        assert len(results) > 0
        assert processing_time >= 0
        assert image_size is not None


class TestProcessBatchImages:
    """Test process_batch_images function."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup for batch processing tests."""
        JOBS_DB.clear()
        RESULTS_DB.clear()

    @pytest.mark.asyncio
    async def test_process_batch_images_success(self):
        """Test successful batch image processing."""
        job_id = "test_batch_001"
        images = [
            "data:image/png;base64,iVBORw0KGgo=",
            "data:image/png;base64,iVBORw0KGgo=",
        ]

        # Create job entry
        JOBS_DB[job_id] = {
            "job_id": job_id,
            "status": JobStatus.PENDING,
            "progress": 0,
            "total_images": len(images),
            "processed_images": 0,
            "failed_images": 0,
            "created_at": datetime.utcnow(),
        }

        # Process images
        await process_batch_images(
            job_id=job_id,
            images=images,
            language="en",
            preprocessing=["deskew"],
        )

        # Verify job status
        assert JOBS_DB[job_id]["status"] == JobStatus.COMPLETED
        assert JOBS_DB[job_id]["progress"] == 100
        assert JOBS_DB[job_id]["processed_images"] == 2

        # Verify results
        assert job_id in RESULTS_DB
        assert RESULTS_DB[job_id]["total_images"] == 2
        assert RESULTS_DB[job_id]["successful_images"] == 2

    @pytest.mark.asyncio
    async def test_process_batch_images_updates_progress(self):
        """Test that batch processing updates progress."""
        job_id = "test_batch_002"
        images = [
            "data:image/png;base64,iVBORw0KGgo=",
            "data:image/png;base64,iVBORw0KGgo=",
            "data:image/png;base64,iVBORw0KGgo=",
        ]

        JOBS_DB[job_id] = {
            "job_id": job_id,
            "status": JobStatus.PENDING,
            "progress": 0,
            "total_images": len(images),
            "processed_images": 0,
            "failed_images": 0,
            "created_at": datetime.utcnow(),
        }

        await process_batch_images(
            job_id=job_id,
            images=images,
            language="en",
            preprocessing=[],
        )

        # Final progress should be 100%
        assert JOBS_DB[job_id]["progress"] == 100
        assert JOBS_DB[job_id]["processed_images"] == 3


class TestSingleOCREndpoint:
    """Test single OCR endpoint."""

    def test_single_ocr_success(self, client):
        """Test successful single OCR."""
        response = client.post(
            "/api/v1/ocr",
            json={
                "image": "data:image/png;base64,iVBORw0KGgo=",
                "language": "en",
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "success"
        assert "job_id" in data
        assert "results" in data
        assert "processing_time_ms" in data

    def test_single_ocr_with_preprocessing(self, client):
        """Test single OCR with preprocessing options."""
        response = client.post(
            "/api/v1/ocr",
            json={
                "image": "data:image/png;base64,iVBORw0KGgo=",
                "language": "ch",  # Chinese - valid language code
                "preprocessing": ["deskew", "denoise", "contrast"],
                "detect_orientation": True,
                "extract_tables": True,
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["metadata"]["language"] == "ch"
        assert "deskew" in data["metadata"]["preprocessing_applied"]

    def test_single_ocr_with_confidence_filter(self, client):
        """Test single OCR with confidence threshold."""
        response = client.post(
            "/api/v1/ocr",
            json={
                "image": "data:image/png;base64,iVBORw0KGgo=",
                "language": "en",
                "min_confidence": 0.9,
            }
        )

        assert response.status_code == 200
        data = response.json()

        # All results should have confidence >= 0.9
        for result in data["results"]:
            assert result["confidence"] >= 0.9


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
