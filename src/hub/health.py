"""
Health Monitor - Monitors worker health and triggers alerts.

Responsibilities:
- Track worker heartbeats
- Detect unhealthy workers
- Trigger alerts for issues
- Provide health status API
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Callable, Optional

from .models import WorkerStatus, WorkerType, SystemMetrics, QueueStats

logger = logging.getLogger(__name__)


class HealthMonitor:
    """
    Monitors health of all OCR workers.

    Features:
    - Heartbeat tracking
    - Automatic unhealthy detection
    - Alert triggering
    - Metrics aggregation
    """

    # Health thresholds
    HEARTBEAT_TIMEOUT_SECONDS = 30
    ERROR_RATE_THRESHOLD = 0.05  # 5%
    LATENCY_THRESHOLD_MS = 10000  # 10s

    def __init__(self):
        self._workers: dict[str, WorkerStatus] = {}
        self._alerts: list[dict] = []
        self._on_worker_unhealthy: Optional[Callable] = None
        self._on_worker_recovered: Optional[Callable] = None
        self._running = False
        self._monitor_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start health monitoring."""
        self._running = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info("Health monitor started")

    async def stop(self) -> None:
        """Stop health monitoring."""
        self._running = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Health monitor stopped")

    def register_worker(self, worker: WorkerStatus) -> None:
        """Register a new worker."""
        self._workers[worker.worker_id] = worker
        logger.info(f"Registered worker for health monitoring: {worker.worker_id}")

    def update_heartbeat(
        self,
        worker_id: str,
        current_load: int = 0,
        queue_depth: int = 0,
        avg_latency_ms: float = 0.0,
        error_rate: float = 0.0,
        gpu_memory_used_mb: Optional[int] = None,
        gpu_memory_total_mb: Optional[int] = None,
        gpu_utilization_percent: Optional[float] = None,
    ) -> None:
        """Update worker heartbeat and metrics."""
        if worker_id not in self._workers:
            logger.warning(f"Heartbeat from unknown worker: {worker_id}")
            return

        worker = self._workers[worker_id]
        was_unhealthy = not worker.is_healthy

        # Update metrics
        worker.last_heartbeat = datetime.utcnow()
        worker.current_load = current_load
        worker.queue_depth = queue_depth
        worker.avg_latency_ms = avg_latency_ms
        worker.error_rate = error_rate
        worker.gpu_memory_used_mb = gpu_memory_used_mb
        worker.gpu_memory_total_mb = gpu_memory_total_mb
        worker.gpu_utilization_percent = gpu_utilization_percent

        # Check health based on metrics
        worker.is_healthy = self._check_worker_health(worker)

        # Trigger recovery callback
        if was_unhealthy and worker.is_healthy:
            logger.info(f"Worker {worker_id} recovered")
            if self._on_worker_recovered:
                asyncio.create_task(self._on_worker_recovered(worker))

    def remove_worker(self, worker_id: str) -> None:
        """Remove worker from monitoring."""
        if worker_id in self._workers:
            del self._workers[worker_id]
            logger.info(f"Removed worker from health monitoring: {worker_id}")

    def get_worker_status(self, worker_id: str) -> Optional[WorkerStatus]:
        """Get status of a specific worker."""
        return self._workers.get(worker_id)

    def get_all_workers(self) -> list[WorkerStatus]:
        """Get status of all workers."""
        return list(self._workers.values())

    def get_healthy_workers(self) -> list[WorkerStatus]:
        """Get only healthy workers."""
        return [w for w in self._workers.values() if w.is_healthy]

    def get_workers_by_type(self, worker_type: WorkerType) -> list[WorkerStatus]:
        """Get workers of a specific type."""
        return [w for w in self._workers.values() if w.worker_type == worker_type]

    def get_system_metrics(self) -> SystemMetrics:
        """Get aggregated system metrics."""
        workers = list(self._workers.values())
        healthy_workers = [w for w in workers if w.is_healthy]

        # Calculate aggregated metrics
        total_throughput = sum(w.throughput_per_min for w in healthy_workers)

        if healthy_workers:
            avg_latency = sum(w.avg_latency_ms for w in healthy_workers) / len(healthy_workers)
            avg_error_rate = sum(w.error_rate for w in healthy_workers) / len(healthy_workers)
        else:
            avg_latency = 0.0
            avg_error_rate = 0.0

        # Queue stats
        queue_stats = []
        for worker_type in WorkerType:
            if worker_type == WorkerType.AUTO:
                continue
            type_workers = [w for w in workers if w.worker_type == worker_type]
            if type_workers:
                total_depth = sum(w.queue_depth for w in type_workers)
                queue_stats.append(QueueStats(
                    queue_name=worker_type.value,
                    depth=total_depth,
                ))

        return SystemMetrics(
            total_workers=len(workers),
            healthy_workers=len(healthy_workers),
            workers=workers,
            queues=queue_stats,
            total_queue_depth=sum(w.queue_depth for w in workers),
            avg_latency_ms=avg_latency,
            error_rate_percent=avg_error_rate * 100,
            throughput_per_min=total_throughput,
        )

    def _check_worker_health(self, worker: WorkerStatus) -> bool:
        """Check if worker is healthy based on metrics."""
        # Check heartbeat timeout
        time_since_heartbeat = datetime.utcnow() - worker.last_heartbeat
        if time_since_heartbeat.total_seconds() > self.HEARTBEAT_TIMEOUT_SECONDS:
            return False

        # Check error rate
        if worker.error_rate > self.ERROR_RATE_THRESHOLD:
            return False

        # Check latency (warning, not unhealthy)
        # if worker.avg_latency_ms > self.LATENCY_THRESHOLD_MS:
        #     return False

        return True

    async def _monitor_loop(self) -> None:
        """Background loop to check worker health."""
        while self._running:
            try:
                await self._check_all_workers()
                await asyncio.sleep(5)  # Check every 5 seconds
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(1)

    async def _check_all_workers(self) -> None:
        """Check health of all workers."""
        now = datetime.utcnow()

        for worker_id, worker in list(self._workers.items()):
            was_healthy = worker.is_healthy

            # Check heartbeat timeout
            time_since_heartbeat = now - worker.last_heartbeat
            if time_since_heartbeat.total_seconds() > self.HEARTBEAT_TIMEOUT_SECONDS:
                worker.is_healthy = False

                if was_healthy:
                    logger.warning(
                        f"Worker {worker_id} marked unhealthy: "
                        f"no heartbeat for {time_since_heartbeat.total_seconds():.1f}s"
                    )
                    await self._trigger_unhealthy_alert(worker)

    async def _trigger_unhealthy_alert(self, worker: WorkerStatus) -> None:
        """Trigger alert for unhealthy worker."""
        alert = {
            "type": "worker_unhealthy",
            "worker_id": worker.worker_id,
            "worker_type": worker.worker_type.value,
            "timestamp": datetime.utcnow().isoformat(),
            "last_heartbeat": worker.last_heartbeat.isoformat(),
        }
        self._alerts.append(alert)

        if self._on_worker_unhealthy:
            await self._on_worker_unhealthy(worker)

    def get_alerts(self, limit: int = 100) -> list[dict]:
        """Get recent alerts."""
        return self._alerts[-limit:]

    def clear_alerts(self) -> None:
        """Clear all alerts."""
        self._alerts.clear()
