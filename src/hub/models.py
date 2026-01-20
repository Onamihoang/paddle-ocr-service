"""
Data models for Job Hub Gateway.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
import uuid


class JobStatus(str, Enum):
    """Job lifecycle states."""
    CREATED = "created"
    QUEUED = "queued"
    ROUTING = "routing"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    RETRYING = "retrying"


class JobPriority(str, Enum):
    """Job priority levels with SLA targets."""
    URGENT = "urgent"      # SLA: < 5s
    HIGH = "high"          # SLA: < 30s
    NORMAL = "normal"      # SLA: < 120s
    BATCH = "batch"        # SLA: < 600s


class WorkerType(str, Enum):
    """Worker deployment types."""
    LOCAL_GPU = "local_gpu"
    CLOUD_GPU = "cloud_gpu"
    CLOUD_CPU = "cloud_cpu"
    AUTO = "auto"


class RoutingStrategy(str, Enum):
    """Job routing strategies."""
    AUTO = "auto"              # Smart routing based on load/latency
    LOCAL_FIRST = "local_first"  # Prefer local, fallback to cloud
    CLOUD_FIRST = "cloud_first"  # Prefer cloud, fallback to local
    ROUND_ROBIN = "round_robin"  # Distribute evenly
    LEAST_LOADED = "least_loaded"  # Route to least loaded worker


class OCROptions(BaseModel):
    """OCR processing options."""
    language: str = Field(default="en", description="OCR language code")
    detect_orientation: bool = Field(default=True)
    extract_tables: bool = Field(default=False)
    preprocessing: dict[str, Any] = Field(default_factory=dict)
    min_confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class JobPayload(BaseModel):
    """Job input payload."""
    image_base64: Optional[str] = Field(default=None, description="Base64 encoded image")
    image_url: Optional[str] = Field(default=None, description="GCS or HTTP URL to image")
    options: OCROptions = Field(default_factory=OCROptions)


class JobMetadata(BaseModel):
    """Job metadata for tracking and billing."""
    tenant_id: str = Field(..., description="Tenant/organization ID")
    api_key_id: Optional[str] = Field(default=None)
    user_id: Optional[str] = Field(default=None)
    callback_url: Optional[str] = Field(default=None, description="Webhook URL for completion")
    tags: dict[str, str] = Field(default_factory=dict)
    trace_id: Optional[str] = Field(default=None, description="Distributed tracing ID")


class Job(BaseModel):
    """Complete job representation."""
    job_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Job configuration
    priority: JobPriority = Field(default=JobPriority.NORMAL)
    routing: WorkerType = Field(default=WorkerType.AUTO)

    # Job state
    status: JobStatus = Field(default=JobStatus.CREATED)
    assigned_worker: Optional[str] = Field(default=None)
    worker_type: Optional[WorkerType] = Field(default=None)

    # Payload and metadata
    payload: JobPayload
    metadata: JobMetadata

    # Retry tracking
    attempts: int = Field(default=0)
    max_attempts: int = Field(default=3)
    last_error: Optional[str] = Field(default=None)

    # Timing
    queued_at: Optional[datetime] = Field(default=None)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)

    # Result reference
    result_id: Optional[str] = Field(default=None)

    def is_retriable(self) -> bool:
        """Check if job can be retried."""
        return (
            self.status in [JobStatus.FAILED, JobStatus.TIMEOUT]
            and self.attempts < self.max_attempts
        )

    def get_queue_time_ms(self) -> Optional[int]:
        """Get time spent in queue."""
        if self.queued_at and self.started_at:
            return int((self.started_at - self.queued_at).total_seconds() * 1000)
        return None

    def get_processing_time_ms(self) -> Optional[int]:
        """Get processing time."""
        if self.started_at and self.completed_at:
            return int((self.completed_at - self.started_at).total_seconds() * 1000)
        return None


class WorkerStatus(BaseModel):
    """Worker health status."""
    worker_id: str
    worker_type: WorkerType

    # Health
    is_healthy: bool = True
    last_heartbeat: datetime = Field(default_factory=datetime.utcnow)

    # Capacity
    current_load: int = Field(default=0, description="Current active jobs")
    max_capacity: int = Field(default=4, description="Max concurrent jobs")
    queue_depth: int = Field(default=0, description="Jobs waiting in local queue")

    # Performance metrics
    avg_latency_ms: float = Field(default=0.0)
    error_rate: float = Field(default=0.0)
    throughput_per_min: float = Field(default=0.0)

    # GPU specific (if applicable)
    gpu_memory_used_mb: Optional[int] = Field(default=None)
    gpu_memory_total_mb: Optional[int] = Field(default=None)
    gpu_utilization_percent: Optional[float] = Field(default=None)

    @property
    def available_capacity(self) -> int:
        """Get available processing slots."""
        return max(0, self.max_capacity - self.current_load)

    @property
    def load_factor(self) -> float:
        """Get load factor (0.0 - 1.0)."""
        if self.max_capacity == 0:
            return 1.0
        return self.current_load / self.max_capacity


class QueueStats(BaseModel):
    """Queue statistics."""
    queue_name: str
    depth: int = 0
    oldest_job_age_seconds: Optional[float] = None
    processing_rate_per_min: float = 0.0
    avg_wait_time_ms: float = 0.0


class SystemMetrics(BaseModel):
    """Overall system metrics."""
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Job counts
    total_jobs_today: int = 0
    completed_jobs_today: int = 0
    failed_jobs_today: int = 0

    # Queue status
    total_queue_depth: int = 0
    queues: list[QueueStats] = Field(default_factory=list)

    # Worker status
    total_workers: int = 0
    healthy_workers: int = 0
    workers: list[WorkerStatus] = Field(default_factory=list)

    # Performance
    avg_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    error_rate_percent: float = 0.0
    throughput_per_min: float = 0.0
