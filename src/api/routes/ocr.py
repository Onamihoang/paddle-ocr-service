"""
OCR endpoints for single and batch image processing.
"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
import time

from fastapi import APIRouter, HTTPException, BackgroundTasks, status, Query
from fastapi.responses import JSONResponse

from ..models import (
    OCRRequest,
    BatchOCRRequest,
    OCRResponse,
    BatchOCRResponse,
    JobStatusResponse,
    JobStatus,
    TextBlock,
    ErrorResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory storage for demo purposes
# In production, use Redis, PostgreSQL, or MongoDB
JOBS_DB: Dict[str, Dict[str, Any]] = {}
RESULTS_DB: Dict[str, Any] = {}


# Helper functions for OCR processing
async def process_single_image(
    image: str,
    language: str,
    preprocessing: list,
    **kwargs
) -> tuple[list[TextBlock], int, Optional[list[int]]]:
    """
    Process a single image with OCR.

    This is a placeholder function. In production, integrate with:
    - PaddleOCR engine
    - Image preprocessing pipeline
    - GPU acceleration
    """
    start_time = time.time()

    # Simulate async OCR processing
    await asyncio.sleep(0.1)  # Simulate processing time

    # Mock OCR results
    results = [
        TextBlock(
            text="Sample detected text from OCR",
            confidence=0.95,
            bbox=[[100, 100], [400, 100], [400, 130], [100, 130]],
            block_id=f"blk_{uuid.uuid4().hex[:8]}",
            language=language,
            is_vertical=False,
            font_size=14,
            line_number=1
        ),
        TextBlock(
            text="Another line of text",
            confidence=0.92,
            bbox=[[100, 150], [350, 150], [350, 180], [100, 180]],
            block_id=f"blk_{uuid.uuid4().hex[:8]}",
            language=language,
            is_vertical=False,
            font_size=14,
            line_number=2
        )
    ]

    processing_time = int((time.time() - start_time) * 1000)
    image_size = [800, 600]  # Mock image dimensions

    return results, processing_time, image_size


async def process_batch_images(
    job_id: str,
    images: list[str],
    language: str,
    preprocessing: list,
    **kwargs
) -> None:
    """
    Background task for batch image processing.

    Args:
        job_id: Unique job identifier
        images: List of image data (base64 or URLs)
        language: Language code
        preprocessing: Preprocessing options
    """
    try:
        # Update job status to processing
        JOBS_DB[job_id]["status"] = JobStatus.PROCESSING
        JOBS_DB[job_id]["started_at"] = datetime.utcnow()

        results = []
        failed_count = 0

        for idx, image in enumerate(images):
            try:
                # Process each image
                text_blocks, proc_time, img_size = await process_single_image(
                    image, language, preprocessing, **kwargs
                )

                results.append({
                    "image_index": idx,
                    "results": [block.dict() for block in text_blocks],
                    "processing_time_ms": proc_time,
                    "image_size": img_size
                })

                # Update progress
                progress = int(((idx + 1) / len(images)) * 100)
                JOBS_DB[job_id]["progress"] = progress
                JOBS_DB[job_id]["processed_images"] = idx + 1

            except Exception as e:
                logger.error(f"Error processing image {idx}: {e}")
                failed_count += 1
                JOBS_DB[job_id]["failed_images"] = failed_count
                results.append({
                    "image_index": idx,
                    "error": str(e)
                })

        # Store results
        RESULTS_DB[job_id] = {
            "results": results,
            "total_images": len(images),
            "successful_images": len(images) - failed_count,
            "failed_images": failed_count
        }

        # Update job status to completed
        JOBS_DB[job_id]["status"] = JobStatus.COMPLETED
        JOBS_DB[job_id]["completed_at"] = datetime.utcnow()
        JOBS_DB[job_id]["progress"] = 100
        JOBS_DB[job_id]["results_available"] = True

        logger.info(f"Batch job {job_id} completed successfully")

    except Exception as e:
        logger.error(f"Batch job {job_id} failed: {e}", exc_info=True)
        JOBS_DB[job_id]["status"] = JobStatus.FAILED
        JOBS_DB[job_id]["error_message"] = str(e)
        JOBS_DB[job_id]["completed_at"] = datetime.utcnow()


@router.post(
    "/ocr",
    response_model=OCRResponse,
    status_code=status.HTTP_200_OK,
    summary="Process single image OCR",
    description="Process a single image with OCR and return detected text blocks",
    responses={
        200: {"description": "OCR processing successful"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Processing error"}
    }
)
async def process_single_ocr(request: OCRRequest) -> OCRResponse:
    """
    Process a single image with OCR.

    This endpoint accepts an image (base64 or URL) and returns detected text blocks
    with bounding boxes, confidence scores, and metadata.

    Args:
        request: OCR request with image and processing options

    Returns:
        OCRResponse with detected text blocks and processing metadata
    """
    try:
        job_id = f"job_{uuid.uuid4().hex}"

        logger.info(f"Processing single OCR request: {job_id}")

        # Process the image
        results, processing_time, image_size = await process_single_image(
            image=request.image,
            language=request.language.value,
            preprocessing=[p.value for p in request.preprocessing],
            detect_orientation=request.detect_orientation,
            extract_tables=request.extract_tables,
            min_confidence=request.min_confidence
        )

        # Filter by confidence threshold
        if request.min_confidence > 0:
            results = [r for r in results if r.confidence >= request.min_confidence]

        response = OCRResponse(
            status="success",
            job_id=job_id,
            results=results,
            processing_time_ms=processing_time,
            image_size=image_size,
            page_count=1,
            metadata={
                "language": request.language.value,
                "preprocessing_applied": [p.value for p in request.preprocessing],
                "orientation_detected": request.detect_orientation,
                "tables_extracted": request.extract_tables
            }
        )

        return response

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION_ERROR", "message": str(e)}
        )
    except Exception as e:
        logger.error(f"OCR processing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "PROCESSING_ERROR", "message": "Failed to process image"}
        )


@router.post(
    "/ocr/batch",
    response_model=BatchOCRResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Process batch OCR",
    description="Process multiple images with OCR asynchronously",
    responses={
        202: {"description": "Batch processing started"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Processing error"}
    }
)
async def process_batch_ocr(
    request: BatchOCRRequest,
    background_tasks: BackgroundTasks
) -> BatchOCRResponse:
    """
    Process multiple images with OCR in batch mode.

    For async processing (default), returns immediately with a job_id.
    Use the status endpoint to check progress and the result endpoint to retrieve results.

    Args:
        request: Batch OCR request with list of images
        background_tasks: FastAPI background tasks

    Returns:
        BatchOCRResponse with job details
    """
    try:
        job_id = f"batch_{uuid.uuid4().hex}"

        logger.info(f"Starting batch OCR job: {job_id} with {len(request.images)} images")

        # Create job entry
        JOBS_DB[job_id] = {
            "job_id": job_id,
            "status": JobStatus.PENDING,
            "progress": 0,
            "total_images": len(request.images),
            "processed_images": 0,
            "failed_images": 0,
            "created_at": datetime.utcnow(),
            "started_at": None,
            "completed_at": None,
            "error_message": None,
            "results_available": False
        }

        if request.async_processing:
            # Schedule background processing
            background_tasks.add_task(
                process_batch_images,
                job_id=job_id,
                images=request.images,
                language=request.language.value,
                preprocessing=[p.value for p in request.preprocessing],
                detect_orientation=request.detect_orientation,
                extract_tables=request.extract_tables
            )

            # Calculate estimated completion time (rough estimate)
            estimated_time = len(request.images) * 2  # 2 seconds per image

            response = BatchOCRResponse(
                status=JobStatus.PENDING,
                job_id=job_id,
                total_images=len(request.images),
                processed_images=0,
                failed_images=0,
                estimated_completion_time=estimated_time,
                results_url=f"/api/v1/ocr/result/{job_id}"
            )

            return response

        else:
            # Synchronous processing (not recommended for large batches)
            await process_batch_images(
                job_id=job_id,
                images=request.images,
                language=request.language.value,
                preprocessing=[p.value for p in request.preprocessing],
                detect_orientation=request.detect_orientation,
                extract_tables=request.extract_tables
            )

            response = BatchOCRResponse(
                status=JobStatus.COMPLETED,
                job_id=job_id,
                total_images=len(request.images),
                processed_images=len(request.images),
                failed_images=JOBS_DB[job_id]["failed_images"],
                estimated_completion_time=0,
                results_url=f"/api/v1/ocr/result/{job_id}"
            )

            return response

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION_ERROR", "message": str(e)}
        )
    except Exception as e:
        logger.error(f"Batch OCR error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "PROCESSING_ERROR", "message": "Failed to start batch processing"}
        )


@router.get(
    "/ocr/status/{job_id}",
    response_model=JobStatusResponse,
    summary="Get job status",
    description="Check the status of an OCR job (single or batch)",
    responses={
        200: {"description": "Job status retrieved"},
        404: {"model": ErrorResponse, "description": "Job not found"}
    }
)
async def get_job_status(job_id: str) -> JobStatusResponse:
    """
    Get the current status of an OCR job.

    Args:
        job_id: Unique job identifier

    Returns:
        JobStatusResponse with current job status and progress
    """
    if job_id not in JOBS_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "JOB_NOT_FOUND", "message": f"Job {job_id} not found"}
        )

    job_data = JOBS_DB[job_id]

    response = JobStatusResponse(
        job_id=job_id,
        status=job_data["status"],
        progress=job_data["progress"],
        created_at=job_data["created_at"],
        started_at=job_data.get("started_at"),
        completed_at=job_data.get("completed_at"),
        error_message=job_data.get("error_message"),
        results_available=job_data.get("results_available", False)
    )

    return response


@router.get(
    "/ocr/result/{job_id}",
    summary="Get job results",
    description="Retrieve the results of a completed OCR job",
    responses={
        200: {"description": "Job results retrieved"},
        404: {"model": ErrorResponse, "description": "Job or results not found"},
        425: {"model": ErrorResponse, "description": "Job not yet completed"}
    }
)
async def get_job_result(
    job_id: str,
    page: int = Query(default=1, ge=1, description="Page number for paginated results"),
    page_size: int = Query(default=50, ge=1, le=100, description="Results per page")
) -> Dict[str, Any]:
    """
    Get the results of a completed OCR job.

    Args:
        job_id: Unique job identifier
        page: Page number for pagination
        page_size: Number of results per page

    Returns:
        Job results with OCR data
    """
    if job_id not in JOBS_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "JOB_NOT_FOUND", "message": f"Job {job_id} not found"}
        )

    job_data = JOBS_DB[job_id]

    if job_data["status"] not in [JobStatus.COMPLETED, JobStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_425_TOO_EARLY,
            detail={
                "code": "JOB_NOT_COMPLETED",
                "message": f"Job {job_id} is still {job_data['status'].value}",
                "progress": job_data["progress"]
            }
        )

    if job_id not in RESULTS_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESULTS_NOT_FOUND", "message": f"Results for job {job_id} not found"}
        )

    results_data = RESULTS_DB[job_id]

    # Pagination for batch results
    results = results_data["results"]
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_results = results[start_idx:end_idx]

    response = {
        "status": "success",
        "job_id": job_id,
        "job_status": job_data["status"].value,
        "total_images": results_data["total_images"],
        "successful_images": results_data["successful_images"],
        "failed_images": results_data["failed_images"],
        "page": page,
        "page_size": page_size,
        "total_pages": (len(results) + page_size - 1) // page_size,
        "results": paginated_results,
        "completed_at": job_data.get("completed_at").isoformat() if job_data.get("completed_at") else None
    }

    return response


@router.delete(
    "/ocr/job/{job_id}",
    summary="Cancel or delete job",
    description="Cancel a running job or delete job data",
    responses={
        200: {"description": "Job cancelled/deleted"},
        404: {"model": ErrorResponse, "description": "Job not found"}
    }
)
async def delete_job(job_id: str) -> Dict[str, Any]:
    """
    Cancel a running job or delete job data.

    Args:
        job_id: Unique job identifier

    Returns:
        Deletion confirmation
    """
    if job_id not in JOBS_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "JOB_NOT_FOUND", "message": f"Job {job_id} not found"}
        )

    job_data = JOBS_DB[job_id]

    # Cancel if still processing
    if job_data["status"] in [JobStatus.PENDING, JobStatus.PROCESSING]:
        job_data["status"] = JobStatus.CANCELLED
        job_data["completed_at"] = datetime.utcnow()
        message = f"Job {job_id} cancelled"
    else:
        message = f"Job {job_id} data deleted"

    # Clean up
    del JOBS_DB[job_id]
    if job_id in RESULTS_DB:
        del RESULTS_DB[job_id]

    return {
        "status": "success",
        "message": message,
        "job_id": job_id
    }
