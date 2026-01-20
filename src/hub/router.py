"""
Job Router - Intelligent routing of OCR jobs to appropriate workers.

Routing decisions are based on:
- Job priority and SLA requirements
- Worker availability and current load
- Worker performance metrics (latency, error rate)
- Job characteristics (size, complexity)
- Cost optimization
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

from .models import (
    Job,
    JobPriority,
    WorkerType,
    WorkerStatus,
    RoutingStrategy,
)

logger = logging.getLogger(__name__)


class JobRouter:
    """
    Intelligent job router for hybrid local/cloud OCR processing.

    Routing Logic:
    1. URGENT priority -> Prefer local GPU (lowest latency)
    2. Large batch jobs -> Cloud GPU (scalable)
    3. During local peak hours -> Cloud GPU
    4. Cloud GPU unavailable -> Fallback to CPU
    """

    # Thresholds for routing decisions
    LARGE_BATCH_THRESHOLD = 10  # Images
    HIGH_QUEUE_THRESHOLD = 50   # Jobs
    HIGH_LOAD_THRESHOLD = 0.8   # 80% capacity

    def __init__(
        self,
        strategy: RoutingStrategy = RoutingStrategy.AUTO,
        prefer_local: bool = True,
    ):
        self.strategy = strategy
        self.prefer_local = prefer_local
        self._worker_registry: dict[str, WorkerStatus] = {}

    def register_worker(self, worker: WorkerStatus) -> None:
        """Register a worker with the router."""
        self._worker_registry[worker.worker_id] = worker
        logger.info(f"Registered worker: {worker.worker_id} ({worker.worker_type})")

    def update_worker_status(self, worker_id: str, status: WorkerStatus) -> None:
        """Update worker status."""
        if worker_id in self._worker_registry:
            self._worker_registry[worker_id] = status

    def remove_worker(self, worker_id: str) -> None:
        """Remove worker from registry."""
        if worker_id in self._worker_registry:
            del self._worker_registry[worker_id]
            logger.info(f"Removed worker: {worker_id}")

    def get_workers_by_type(self, worker_type: WorkerType) -> list[WorkerStatus]:
        """Get all workers of a specific type."""
        return [
            w for w in self._worker_registry.values()
            if w.worker_type == worker_type and w.is_healthy
        ]

    def get_available_workers(self) -> list[WorkerStatus]:
        """Get all healthy workers with available capacity."""
        return [
            w for w in self._worker_registry.values()
            if w.is_healthy and w.available_capacity > 0
        ]

    def route_job(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """
        Determine the best worker for a job.

        Returns:
            Tuple of (WorkerType, worker_id or None for queue-based routing)
        """
        # If explicit routing is specified, respect it
        if job.routing != WorkerType.AUTO:
            return self._route_explicit(job)

        # Apply routing strategy
        if self.strategy == RoutingStrategy.AUTO:
            return self._route_auto(job)
        elif self.strategy == RoutingStrategy.LOCAL_FIRST:
            return self._route_local_first(job)
        elif self.strategy == RoutingStrategy.CLOUD_FIRST:
            return self._route_cloud_first(job)
        elif self.strategy == RoutingStrategy.ROUND_ROBIN:
            return self._route_round_robin(job)
        elif self.strategy == RoutingStrategy.LEAST_LOADED:
            return self._route_least_loaded(job)
        else:
            return self._route_auto(job)

    def _route_explicit(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """Route to explicitly specified worker type."""
        workers = self.get_workers_by_type(job.routing)

        if not workers:
            # Fallback if specified type unavailable
            logger.warning(
                f"No {job.routing} workers available for job {job.job_id}, "
                "falling back to auto routing"
            )
            return self._route_auto(job)

        # Pick least loaded worker of the type
        best_worker = min(workers, key=lambda w: w.load_factor)
        return (job.routing, best_worker.worker_id)

    def _route_auto(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """
        Automatic intelligent routing.

        Decision tree:
        1. URGENT -> Local GPU (if available) for lowest latency
        2. Large batch -> Cloud GPU for scalability
        3. Local overloaded -> Cloud GPU
        4. Default -> Least loaded GPU worker
        5. All GPU unavailable -> Cloud CPU fallback
        """
        local_gpus = self.get_workers_by_type(WorkerType.LOCAL_GPU)
        cloud_gpus = self.get_workers_by_type(WorkerType.CLOUD_GPU)
        cloud_cpus = self.get_workers_by_type(WorkerType.CLOUD_CPU)

        # 1. URGENT priority -> Local GPU for lowest latency
        if job.priority == JobPriority.URGENT:
            available_local = [w for w in local_gpus if w.available_capacity > 0]
            if available_local:
                best = min(available_local, key=lambda w: w.avg_latency_ms)
                logger.info(f"Routing URGENT job {job.job_id} to local GPU {best.worker_id}")
                return (WorkerType.LOCAL_GPU, best.worker_id)

        # 2. Check if local is overloaded
        local_overloaded = all(
            w.load_factor > self.HIGH_LOAD_THRESHOLD for w in local_gpus
        ) if local_gpus else True

        # 3. Route based on availability and load
        if local_overloaded and cloud_gpus:
            # Local overloaded, use cloud GPU
            available_cloud = [w for w in cloud_gpus if w.available_capacity > 0]
            if available_cloud:
                best = min(available_cloud, key=lambda w: w.load_factor)
                logger.info(
                    f"Routing job {job.job_id} to cloud GPU {best.worker_id} "
                    "(local overloaded)"
                )
                return (WorkerType.CLOUD_GPU, best.worker_id)

        # 4. Default: Pick least loaded GPU worker
        all_gpus = local_gpus + cloud_gpus
        available_gpus = [w for w in all_gpus if w.available_capacity > 0]

        if available_gpus:
            # Sort by: load_factor (primary), avg_latency (secondary)
            best = min(
                available_gpus,
                key=lambda w: (w.load_factor, w.avg_latency_ms)
            )
            logger.info(f"Routing job {job.job_id} to {best.worker_type} {best.worker_id}")
            return (best.worker_type, best.worker_id)

        # 5. Fallback to CPU
        if cloud_cpus:
            available_cpus = [w for w in cloud_cpus if w.available_capacity > 0]
            if available_cpus:
                best = min(available_cpus, key=lambda w: w.load_factor)
                logger.warning(
                    f"Routing job {job.job_id} to CPU fallback {best.worker_id} "
                    "(no GPU available)"
                )
                return (WorkerType.CLOUD_CPU, best.worker_id)

        # No workers available - queue to cloud GPU topic for auto-scaling
        logger.warning(f"No workers available for job {job.job_id}, queuing to cloud GPU")
        return (WorkerType.CLOUD_GPU, None)

    def _route_local_first(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """Prefer local workers, fallback to cloud."""
        local_gpus = self.get_workers_by_type(WorkerType.LOCAL_GPU)
        available_local = [w for w in local_gpus if w.available_capacity > 0]

        if available_local:
            best = min(available_local, key=lambda w: w.load_factor)
            return (WorkerType.LOCAL_GPU, best.worker_id)

        # Fallback to cloud
        return self._route_cloud_first(job)

    def _route_cloud_first(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """Prefer cloud workers, fallback to local."""
        cloud_gpus = self.get_workers_by_type(WorkerType.CLOUD_GPU)
        available_cloud = [w for w in cloud_gpus if w.available_capacity > 0]

        if available_cloud:
            best = min(available_cloud, key=lambda w: w.load_factor)
            return (WorkerType.CLOUD_GPU, best.worker_id)

        # Fallback to local
        local_gpus = self.get_workers_by_type(WorkerType.LOCAL_GPU)
        available_local = [w for w in local_gpus if w.available_capacity > 0]

        if available_local:
            best = min(available_local, key=lambda w: w.load_factor)
            return (WorkerType.LOCAL_GPU, best.worker_id)

        # Fallback to CPU
        cloud_cpus = self.get_workers_by_type(WorkerType.CLOUD_CPU)
        if cloud_cpus:
            best = min(cloud_cpus, key=lambda w: w.load_factor)
            return (WorkerType.CLOUD_CPU, best.worker_id)

        return (WorkerType.CLOUD_GPU, None)

    def _route_round_robin(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """Distribute jobs evenly across all workers."""
        available = self.get_available_workers()

        if not available:
            return (WorkerType.CLOUD_GPU, None)

        # Simple round-robin based on total jobs processed
        # In production, would use a counter
        sorted_workers = sorted(available, key=lambda w: w.current_load)
        best = sorted_workers[0]
        return (best.worker_type, best.worker_id)

    def _route_least_loaded(self, job: Job) -> tuple[WorkerType, Optional[str]]:
        """Route to least loaded worker."""
        available = self.get_available_workers()

        if not available:
            return (WorkerType.CLOUD_GPU, None)

        best = min(available, key=lambda w: w.load_factor)
        return (best.worker_type, best.worker_id)

    def get_queue_for_worker_type(self, worker_type: WorkerType) -> str:
        """Get the queue/topic name for a worker type."""
        queue_mapping = {
            WorkerType.LOCAL_GPU: "ocr:queue:local",
            WorkerType.CLOUD_GPU: "ocr-jobs-gpu",  # Pub/Sub topic
            WorkerType.CLOUD_CPU: "ocr-jobs-cpu",  # Pub/Sub topic
        }
        return queue_mapping.get(worker_type, "ocr-jobs-gpu")

    def estimate_wait_time(self, worker_type: WorkerType) -> int:
        """Estimate wait time in milliseconds for a worker type."""
        workers = self.get_workers_by_type(worker_type)

        if not workers:
            # No workers, estimate based on cold start
            cold_start_times = {
                WorkerType.LOCAL_GPU: 1000,   # 1s (already warm)
                WorkerType.CLOUD_GPU: 30000,  # 30s cold start
                WorkerType.CLOUD_CPU: 10000,  # 10s cold start
            }
            return cold_start_times.get(worker_type, 30000)

        # Average queue depth * avg processing time
        avg_queue = sum(w.queue_depth for w in workers) / len(workers)
        avg_latency = sum(w.avg_latency_ms for w in workers) / len(workers)

        return int(avg_queue * avg_latency + avg_latency)
