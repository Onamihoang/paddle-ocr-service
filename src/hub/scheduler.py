"""
Job Scheduler - Manages job queues and dispatching.

Responsibilities:
- Accept and validate incoming jobs
- Place jobs in appropriate priority queues
- Dispatch jobs to workers
- Handle job completion and failures
- Manage retries
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

from .models import (
    Job,
    JobPayload,
    JobMetadata,
    JobStatus,
    JobPriority,
    WorkerType,
)
from .router import JobRouter

logger = logging.getLogger(__name__)


class JobQueue:
    """In-memory priority queue for jobs (Redis in production)."""

    def __init__(self, name: str):
        self.name = name
        self._queue: list[Job] = []
        self._lock = asyncio.Lock()

    async def push(self, job: Job) -> None:
        """Add job to queue with priority ordering."""
        async with self._lock:
            # Priority order: urgent > high > normal > batch
            priority_order = {
                JobPriority.URGENT: 0,
                JobPriority.HIGH: 1,
                JobPriority.NORMAL: 2,
                JobPriority.BATCH: 3,
            }

            job.status = JobStatus.QUEUED
            job.queued_at = datetime.utcnow()

            # Insert in priority order
            insert_idx = 0
            for i, existing in enumerate(self._queue):
                if priority_order[job.priority] <= priority_order[existing.priority]:
                    insert_idx = i
                    break
                insert_idx = i + 1

            self._queue.insert(insert_idx, job)
            logger.debug(f"Job {job.job_id} queued at position {insert_idx}")

    async def pop(self) -> Optional[Job]:
        """Remove and return highest priority job."""
        async with self._lock:
            if self._queue:
                return self._queue.pop(0)
            return None

    async def peek(self) -> Optional[Job]:
        """View highest priority job without removing."""
        async with self._lock:
            if self._queue:
                return self._queue[0]
            return None

    @property
    def depth(self) -> int:
        """Get current queue depth."""
        return len(self._queue)

    async def get_job(self, job_id: str) -> Optional[Job]:
        """Find job by ID."""
        async with self._lock:
            for job in self._queue:
                if job.job_id == job_id:
                    return job
            return None

    async def remove_job(self, job_id: str) -> bool:
        """Remove job from queue."""
        async with self._lock:
            for i, job in enumerate(self._queue):
                if job.job_id == job_id:
                    self._queue.pop(i)
                    return True
            return False


class JobScheduler:
    """
    Central job scheduler for OCR processing.

    Manages:
    - Job submission and validation
    - Priority queue management
    - Worker dispatch
    - Result handling
    - Retry logic
    """

    def __init__(self, router: Optional[JobRouter] = None):
        self.router = router or JobRouter()

        # Job storage (Redis in production)
        self._jobs: dict[str, Job] = {}
        self._results: dict[str, dict[str, Any]] = {}

        # Priority queues
        self._queues: dict[str, JobQueue] = {
            "local": JobQueue("ocr:queue:local"),
            "cloud_gpu": JobQueue("ocr:queue:cloud_gpu"),
            "cloud_cpu": JobQueue("ocr:queue:cloud_cpu"),
        }

        # Callbacks
        self._on_job_complete: Optional[Callable] = None
        self._on_job_failed: Optional[Callable] = None

        # Background tasks
        self._running = False
        self._dispatch_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the scheduler."""
        self._running = True
        self._dispatch_task = asyncio.create_task(self._dispatch_loop())
        logger.info("Job scheduler started")

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        if self._dispatch_task:
            self._dispatch_task.cancel()
            try:
                await self._dispatch_task
            except asyncio.CancelledError:
                pass
        logger.info("Job scheduler stopped")

    async def submit_job(
        self,
        payload: JobPayload,
        metadata: JobMetadata,
        priority: JobPriority = JobPriority.NORMAL,
        routing: WorkerType = WorkerType.AUTO,
    ) -> Job:
        """
        Submit a new OCR job.

        Returns:
            Job object with assigned job_id
        """
        # Create job
        job = Job(
            payload=payload,
            metadata=metadata,
            priority=priority,
            routing=routing,
            status=JobStatus.CREATED,
        )

        # Store job
        self._jobs[job.job_id] = job

        # Route and queue
        worker_type, worker_id = self.router.route_job(job)
        job.worker_type = worker_type
        job.assigned_worker = worker_id
        job.status = JobStatus.ROUTING

        # Add to appropriate queue
        queue = self._get_queue_for_type(worker_type)
        await queue.push(job)

        logger.info(
            f"Job {job.job_id} submitted: priority={priority}, "
            f"routing={worker_type}, queue_depth={queue.depth}"
        )

        return job

    async def submit_batch(
        self,
        payloads: list[JobPayload],
        metadata: JobMetadata,
        priority: JobPriority = JobPriority.BATCH,
    ) -> list[Job]:
        """Submit multiple jobs as a batch."""
        jobs = []
        for payload in payloads:
            job = await self.submit_job(
                payload=payload,
                metadata=metadata,
                priority=priority,
                routing=WorkerType.AUTO,
            )
            jobs.append(job)

        logger.info(f"Batch of {len(jobs)} jobs submitted")
        return jobs

    async def get_job_status(self, job_id: str) -> Optional[Job]:
        """Get current job status."""
        return self._jobs.get(job_id)

    async def get_job_result(self, job_id: str) -> Optional[dict[str, Any]]:
        """Get job result if completed."""
        job = self._jobs.get(job_id)
        if job and job.status == JobStatus.COMPLETED:
            return self._results.get(job_id)
        return None

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a queued or processing job."""
        job = self._jobs.get(job_id)
        if not job:
            return False

        if job.status in [JobStatus.QUEUED, JobStatus.ROUTING]:
            # Remove from queue
            queue = self._get_queue_for_type(job.worker_type)
            await queue.remove_job(job_id)
            job.status = JobStatus.CANCELLED
            job.updated_at = datetime.utcnow()
            logger.info(f"Job {job_id} cancelled")
            return True

        if job.status == JobStatus.PROCESSING:
            # Mark for cancellation (worker should check)
            job.status = JobStatus.CANCELLED
            job.updated_at = datetime.utcnow()
            logger.info(f"Job {job_id} marked for cancellation")
            return True

        return False

    async def complete_job(
        self,
        job_id: str,
        result: dict[str, Any],
        worker_id: Optional[str] = None,
    ) -> None:
        """Mark job as completed with result."""
        job = self._jobs.get(job_id)
        if not job:
            logger.warning(f"Job {job_id} not found for completion")
            return

        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.utcnow()
        job.updated_at = datetime.utcnow()
        if worker_id:
            job.assigned_worker = worker_id

        # Store result
        self._results[job_id] = {
            "job_id": job_id,
            "result": result,
            "completed_at": job.completed_at.isoformat(),
            "processing_time_ms": job.get_processing_time_ms(),
            "worker_id": worker_id,
        }

        logger.info(
            f"Job {job_id} completed in {job.get_processing_time_ms()}ms "
            f"by worker {worker_id}"
        )

        # Trigger callback
        if self._on_job_complete:
            await self._on_job_complete(job, result)

        # Trigger webhook if configured
        if job.metadata.callback_url:
            await self._send_webhook(job, result)

    async def fail_job(
        self,
        job_id: str,
        error: str,
        worker_id: Optional[str] = None,
    ) -> None:
        """Mark job as failed."""
        job = self._jobs.get(job_id)
        if not job:
            logger.warning(f"Job {job_id} not found for failure")
            return

        job.last_error = error
        job.attempts += 1
        job.updated_at = datetime.utcnow()

        if job.is_retriable():
            # Retry the job
            job.status = JobStatus.RETRYING
            logger.info(f"Job {job_id} failed, retrying (attempt {job.attempts})")

            # Re-queue with delay
            await asyncio.sleep(2 ** job.attempts)  # Exponential backoff
            job.status = JobStatus.QUEUED
            queue = self._get_queue_for_type(job.worker_type)
            await queue.push(job)
        else:
            # Max retries exceeded
            job.status = JobStatus.FAILED
            job.completed_at = datetime.utcnow()
            logger.error(f"Job {job_id} failed permanently after {job.attempts} attempts: {error}")

            if self._on_job_failed:
                await self._on_job_failed(job, error)

    def _get_queue_for_type(self, worker_type: Optional[WorkerType]) -> JobQueue:
        """Get queue for worker type."""
        if worker_type == WorkerType.LOCAL_GPU:
            return self._queues["local"]
        elif worker_type == WorkerType.CLOUD_CPU:
            return self._queues["cloud_cpu"]
        else:
            return self._queues["cloud_gpu"]

    async def _dispatch_loop(self) -> None:
        """Background loop to dispatch jobs to workers."""
        while self._running:
            try:
                # Check each queue and dispatch available jobs
                for queue_name, queue in self._queues.items():
                    if queue.depth > 0:
                        job = await queue.peek()
                        if job and job.assigned_worker:
                            # Worker assigned, dispatch directly
                            await self._dispatch_to_worker(job)
                        elif job:
                            # No worker assigned, publish to topic
                            await self._publish_to_topic(job)

                await asyncio.sleep(0.1)  # 100ms poll interval

            except Exception as e:
                logger.error(f"Dispatch loop error: {e}")
                await asyncio.sleep(1)

    async def _dispatch_to_worker(self, job: Job) -> None:
        """Dispatch job directly to assigned worker."""
        # In production, this would use gRPC or HTTP to send to worker
        job.status = JobStatus.PROCESSING
        job.started_at = datetime.utcnow()
        job.updated_at = datetime.utcnow()

        logger.debug(f"Dispatched job {job.job_id} to worker {job.assigned_worker}")

    async def _publish_to_topic(self, job: Job) -> None:
        """Publish job to Pub/Sub topic for Cloud Run workers."""
        # In production, this would use google.cloud.pubsub_v1
        topic = self.router.get_queue_for_worker_type(job.worker_type)

        job.status = JobStatus.QUEUED
        job.updated_at = datetime.utcnow()

        logger.debug(f"Published job {job.job_id} to topic {topic}")

    async def _send_webhook(self, job: Job, result: dict[str, Any]) -> None:
        """Send webhook notification for job completion."""
        if not job.metadata.callback_url:
            return

        # In production, this would use aiohttp
        payload = {
            "job_id": job.job_id,
            "status": job.status.value,
            "result": result,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        }

        logger.info(f"Webhook sent to {job.metadata.callback_url} for job {job.job_id}")

    def get_metrics(self) -> dict[str, Any]:
        """Get scheduler metrics."""
        total_jobs = len(self._jobs)
        completed = sum(1 for j in self._jobs.values() if j.status == JobStatus.COMPLETED)
        failed = sum(1 for j in self._jobs.values() if j.status == JobStatus.FAILED)
        processing = sum(1 for j in self._jobs.values() if j.status == JobStatus.PROCESSING)

        return {
            "total_jobs": total_jobs,
            "completed_jobs": completed,
            "failed_jobs": failed,
            "processing_jobs": processing,
            "queues": {
                name: queue.depth for name, queue in self._queues.items()
            },
        }
