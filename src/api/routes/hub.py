"""
Job Hub API Routes - Central orchestration endpoints.

Provides:
- Job submission and management
- Status and result retrieval
- Worker management
- System metrics
"""

import logging
from datetime import datetime
from typing import Any, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query, Depends
from pydantic import BaseModel, Field

from ...hub import (
    JobRouter,
    JobScheduler,
    HealthMonitor,
    Job,
    JobStatus,
    JobPriority,
    WorkerType,
)
from ...hub.models import (
    JobPayload,
    JobMetadata,
    OCROptions,
    WorkerStatus,
    SystemMetrics,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v2", tags=["Job Hub"])

# Initialize components (in production, use dependency injection)
job_router = JobRouter()
scheduler = JobScheduler(router=job_router)
health_monitor = HealthMonitor()


# =============================================================================
# REQUEST/RESPONSE MODELS
# =============================================================================

class OCRSubmitRequest(BaseModel):
    """Request to submit OCR job."""
    image_base64: Optional[str] = Field(default=None, description="Base64 encoded image")
    image_url: Optional[str] = Field(default=None, description="URL to image (GCS or HTTP)")
    language: str = Field(default="en", description="OCR language")
    priority: JobPriority = Field(default=JobPriority.NORMAL)
    routing: WorkerType = Field(default=WorkerType.AUTO)
    callback_url: Optional[str] = Field(default=None, description="Webhook URL")
    options: dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "image_url": "gs://ocr-images/document.jpg",
                "language": "vi",
                "priority": "normal",
                "routing": "auto",
                "options": {
                    "detect_orientation": True,
                    "extract_tables": False
                }
            }
        }


class BatchSubmitRequest(BaseModel):
    """Request to submit batch OCR jobs."""
    images: list[dict[str, str]] = Field(
        ...,
        description="List of images with 'base64' or 'url' keys"
    )
    language: str = Field(default="en")
    priority: JobPriority = Field(default=JobPriority.BATCH)
    callback_url: Optional[str] = None
    options: dict[str, Any] = Field(default_factory=dict)


class JobSubmitResponse(BaseModel):
    """Response after job submission."""
    job_id: str
    status: JobStatus
    priority: JobPriority
    worker_type: Optional[WorkerType]
    estimated_wait_ms: int
    created_at: datetime


class JobStatusResponse(BaseModel):
    """Job status response."""
    job_id: str
    status: JobStatus
    priority: JobPriority
    worker_type: Optional[WorkerType]
    assigned_worker: Optional[str]
    created_at: datetime
    queued_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    attempts: int
    last_error: Optional[str]
    queue_time_ms: Optional[int]
    processing_time_ms: Optional[int]


class JobResultResponse(BaseModel):
    """Job result response."""
    job_id: str
    status: JobStatus
    result: Optional[dict[str, Any]]
    completed_at: Optional[datetime]
    processing_time_ms: Optional[int]
    worker_id: Optional[str]


class WorkerRegisterRequest(BaseModel):
    """Request to register a worker."""
    worker_id: str
    worker_type: WorkerType
    max_capacity: int = 4
    gpu_memory_total_mb: Optional[int] = None


class WorkerHeartbeatRequest(BaseModel):
    """Worker heartbeat update."""
    current_load: int = 0
    queue_depth: int = 0
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0
    gpu_memory_used_mb: Optional[int] = None
    gpu_utilization_percent: Optional[float] = None


# =============================================================================
# DEPENDENCY INJECTION
# =============================================================================

def get_tenant_id(x_tenant_id: str = Query(..., alias="X-Tenant-ID")) -> str:
    """Extract tenant ID from header."""
    return x_tenant_id


def get_api_key(x_api_key: str = Query(None, alias="X-API-Key")) -> Optional[str]:
    """Extract API key from header."""
    return x_api_key


# =============================================================================
# JOB SUBMISSION ENDPOINTS
# =============================================================================

@router.post("/ocr/submit", response_model=JobSubmitResponse)
async def submit_job(
    request: OCRSubmitRequest,
    background_tasks: BackgroundTasks,
    tenant_id: str = Depends(get_tenant_id),
    api_key: Optional[str] = Depends(get_api_key),
):
    """
    Submit a single OCR job for processing.

    The job will be routed to the most appropriate worker based on:
    - Priority level
    - Worker availability
    - Current system load
    """
    # Validate input
    if not request.image_base64 and not request.image_url:
        raise HTTPException(
            status_code=400,
            detail="Either image_base64 or image_url must be provided"
        )

    # Create payload
    payload = JobPayload(
        image_base64=request.image_base64,
        image_url=request.image_url,
        options=OCROptions(
            language=request.language,
            **request.options
        ),
    )

    # Create metadata
    metadata = JobMetadata(
        tenant_id=tenant_id,
        api_key_id=api_key,
        callback_url=request.callback_url,
    )

    # Submit job
    job = await scheduler.submit_job(
        payload=payload,
        metadata=metadata,
        priority=request.priority,
        routing=request.routing,
    )

    # Estimate wait time
    estimated_wait = job_router.estimate_wait_time(job.worker_type or WorkerType.AUTO)

    return JobSubmitResponse(
        job_id=job.job_id,
        status=job.status,
        priority=job.priority,
        worker_type=job.worker_type,
        estimated_wait_ms=estimated_wait,
        created_at=job.created_at,
    )


@router.post("/ocr/batch", response_model=list[JobSubmitResponse])
async def submit_batch(
    request: BatchSubmitRequest,
    background_tasks: BackgroundTasks,
    tenant_id: str = Depends(get_tenant_id),
    api_key: Optional[str] = Depends(get_api_key),
):
    """
    Submit multiple OCR jobs as a batch.

    Batch jobs are processed with lower priority by default,
    but can be upgraded to higher priority if needed.
    """
    if len(request.images) > 100:
        raise HTTPException(
            status_code=400,
            detail="Batch size cannot exceed 100 images"
        )

    # Create payloads
    payloads = []
    for img in request.images:
        payloads.append(JobPayload(
            image_base64=img.get("base64"),
            image_url=img.get("url"),
            options=OCROptions(
                language=request.language,
                **request.options
            ),
        ))

    # Create metadata
    metadata = JobMetadata(
        tenant_id=tenant_id,
        api_key_id=api_key,
        callback_url=request.callback_url,
    )

    # Submit batch
    jobs = await scheduler.submit_batch(
        payloads=payloads,
        metadata=metadata,
        priority=request.priority,
    )

    return [
        JobSubmitResponse(
            job_id=job.job_id,
            status=job.status,
            priority=job.priority,
            worker_type=job.worker_type,
            estimated_wait_ms=job_router.estimate_wait_time(job.worker_type or WorkerType.AUTO),
            created_at=job.created_at,
        )
        for job in jobs
    ]


# =============================================================================
# JOB STATUS ENDPOINTS
# =============================================================================

@router.get("/ocr/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get current status of a job."""
    job = await scheduler.get_job_status(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusResponse(
        job_id=job.job_id,
        status=job.status,
        priority=job.priority,
        worker_type=job.worker_type,
        assigned_worker=job.assigned_worker,
        created_at=job.created_at,
        queued_at=job.queued_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        attempts=job.attempts,
        last_error=job.last_error,
        queue_time_ms=job.get_queue_time_ms(),
        processing_time_ms=job.get_processing_time_ms(),
    )


@router.get("/ocr/result/{job_id}", response_model=JobResultResponse)
async def get_job_result(job_id: str):
    """Get result of a completed job."""
    job = await scheduler.get_job_status(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != JobStatus.COMPLETED:
        return JobResultResponse(
            job_id=job.job_id,
            status=job.status,
            result=None,
            completed_at=None,
            processing_time_ms=None,
            worker_id=None,
        )

    result = await scheduler.get_job_result(job_id)

    return JobResultResponse(
        job_id=job.job_id,
        status=job.status,
        result=result.get("result") if result else None,
        completed_at=job.completed_at,
        processing_time_ms=job.get_processing_time_ms(),
        worker_id=job.assigned_worker,
    )


@router.delete("/ocr/job/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a queued or processing job."""
    success = await scheduler.cancel_job(job_id)

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Job cannot be cancelled (not found or already completed)"
        )

    return {"status": "cancelled", "job_id": job_id}


# =============================================================================
# WORKER MANAGEMENT ENDPOINTS
# =============================================================================

@router.post("/workers/register")
async def register_worker(request: WorkerRegisterRequest):
    """Register a new worker with the hub."""
    worker = WorkerStatus(
        worker_id=request.worker_id,
        worker_type=request.worker_type,
        max_capacity=request.max_capacity,
        gpu_memory_total_mb=request.gpu_memory_total_mb,
        is_healthy=True,
        last_heartbeat=datetime.utcnow(),
    )

    job_router.register_worker(worker)
    health_monitor.register_worker(worker)

    logger.info(f"Worker registered: {request.worker_id} ({request.worker_type})")

    return {
        "status": "registered",
        "worker_id": request.worker_id,
        "worker_type": request.worker_type.value,
    }


@router.post("/workers/{worker_id}/heartbeat")
async def worker_heartbeat(worker_id: str, request: WorkerHeartbeatRequest):
    """Update worker heartbeat and metrics."""
    health_monitor.update_heartbeat(
        worker_id=worker_id,
        current_load=request.current_load,
        queue_depth=request.queue_depth,
        avg_latency_ms=request.avg_latency_ms,
        error_rate=request.error_rate,
        gpu_memory_used_mb=request.gpu_memory_used_mb,
        gpu_utilization_percent=request.gpu_utilization_percent,
    )

    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@router.delete("/workers/{worker_id}")
async def deregister_worker(worker_id: str):
    """Remove a worker from the hub."""
    job_router.remove_worker(worker_id)
    health_monitor.remove_worker(worker_id)

    return {"status": "deregistered", "worker_id": worker_id}


@router.get("/workers/status")
async def get_all_workers_status():
    """Get status of all registered workers."""
    workers = health_monitor.get_all_workers()

    return {
        "total_workers": len(workers),
        "healthy_workers": len([w for w in workers if w.is_healthy]),
        "workers": [
            {
                "worker_id": w.worker_id,
                "worker_type": w.worker_type.value,
                "is_healthy": w.is_healthy,
                "current_load": w.current_load,
                "max_capacity": w.max_capacity,
                "available_capacity": w.available_capacity,
                "queue_depth": w.queue_depth,
                "avg_latency_ms": w.avg_latency_ms,
                "error_rate": w.error_rate,
                "last_heartbeat": w.last_heartbeat.isoformat(),
            }
            for w in workers
        ],
    }


# =============================================================================
# METRICS ENDPOINTS
# =============================================================================

@router.get("/metrics", response_model=SystemMetrics)
async def get_system_metrics():
    """Get overall system metrics."""
    return health_monitor.get_system_metrics()


@router.get("/metrics/scheduler")
async def get_scheduler_metrics():
    """Get scheduler-specific metrics."""
    return scheduler.get_metrics()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    metrics = health_monitor.get_system_metrics()

    return {
        "status": "healthy" if metrics.healthy_workers > 0 else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "total_workers": metrics.total_workers,
        "healthy_workers": metrics.healthy_workers,
        "queue_depth": metrics.total_queue_depth,
    }
