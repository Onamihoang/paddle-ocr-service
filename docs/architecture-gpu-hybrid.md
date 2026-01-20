# Kiến Trúc Hệ Thống PaddleOCR - Hybrid GPU (Local + GCP Cloud Run)

## 1. Tổng Quan Kiến Trúc

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                        │
│   ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐              │
│   │ Web App │  │ Mobile  │  │ Desktop │  │  CLI    │  │3rd Party│              │
│   │  (React)│  │  App    │  │  App    │  │ Client  │  │   API   │              │
│   └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘              │
└────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┘
         │            │            │            │            │
         └────────────┴────────────┼────────────┴────────────┘
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           API GATEWAY LAYER                                      │
│  ┌───────────────────────────────────────────────────────────────────────────┐  │
│  │                    Google Cloud Load Balancer                              │  │
│  │                    (HTTPS, SSL Termination, WAF)                           │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
│                                   │                                              │
│  ┌───────────────────────────────────────────────────────────────────────────┐  │
│  │                    Cloud Armor / Rate Limiting                             │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────┬──────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         ★ JOB HUB GATEWAY ★                                     │
│  ┌───────────────────────────────────────────────────────────────────────────┐  │
│  │                     FastAPI Job Orchestrator                               │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │  │
│  │  │ Job Router  │  │ Priority    │  │ Load        │  │ Health      │      │  │
│  │  │ & Scheduler │  │ Queue Mgr   │  │ Balancer    │  │ Monitor     │      │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘      │  │
│  │                                                                            │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │  │
│  │  │ Rate        │  │ Auth &      │  │ Result      │  │ Metrics     │      │  │
│  │  │ Limiter     │  │ API Keys    │  │ Aggregator  │  │ Collector   │      │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘      │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
│                    │                                    │                        │
│         ┌─────────┴─────────┐                ┌─────────┴─────────┐              │
│         ▼                   ▼                ▼                   ▼              │
│  ┌─────────────┐     ┌─────────────┐  ┌─────────────┐     ┌─────────────┐      │
│  │ Redis Queue │     │ Pub/Sub     │  │ Cloud SQL   │     │ Firestore   │      │
│  │ (Jobs)      │     │ (Events)    │  │ (Metadata)  │     │ (Results)   │      │
│  └─────────────┘     └─────────────┘  └─────────────┘     └─────────────┘      │
└──────────────────────────────────────────────────────────────────────────────────┘
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         │                         │                         │
         ▼                         ▼                         ▼
┌─────────────────┐    ┌─────────────────────┐    ┌─────────────────────┐
│  LOCAL WORKERS  │    │  GCP CLOUD RUN GPU  │    │  GCP CLOUD RUN CPU  │
│  (On-Premise)   │    │  (Auto-scaling)     │    │  (Fallback)         │
└─────────────────┘    └─────────────────────┘    └─────────────────────┘
```

---

## 2. Job Hub Gateway - Chi Tiết

### 2.1 Vai Trò Chính

Job Hub Gateway là **trung tâm điều phối** của toàn hệ thống, đảm nhiệm:

| Chức Năng | Mô Tả |
|-----------|-------|
| **Job Routing** | Định tuyến job tới worker phù hợp (Local GPU, Cloud GPU, Cloud CPU) |
| **Load Balancing** | Phân tải thông minh dựa trên capacity và latency |
| **Priority Queue** | Quản lý hàng đợi ưu tiên (urgent, normal, batch) |
| **Health Monitoring** | Giám sát sức khỏe của tất cả workers |
| **Result Aggregation** | Tổng hợp kết quả từ nhiều workers |
| **Rate Limiting** | Kiểm soát lưu lượng theo tenant/API key |
| **Metrics Collection** | Thu thập metrics cho observability |

### 2.2 Kiến Trúc Chi Tiết Job Hub

```
┌────────────────────────────────────────────────────────────────────────┐
│                          JOB HUB GATEWAY                                │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      API Entry Points                            │   │
│  │  POST /api/v1/ocr/submit          - Submit single job            │   │
│  │  POST /api/v1/ocr/batch           - Submit batch jobs            │   │
│  │  GET  /api/v1/ocr/status/{id}     - Get job status               │   │
│  │  GET  /api/v1/ocr/result/{id}     - Get job result               │   │
│  │  POST /api/v1/ocr/cancel/{id}     - Cancel job                   │   │
│  │  GET  /api/v1/workers/status      - Get all workers status       │   │
│  │  GET  /api/v1/metrics             - Get system metrics           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│                                    ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                     Job Classifier                               │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │   │
│  │  │ Size Analyzer│  │ Priority     │  │ Complexity   │           │   │
│  │  │ (image size, │  │ Determiner   │  │ Estimator    │           │   │
│  │  │  batch count)│  │ (SLA, tier)  │  │ (doc type)   │           │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│                                    ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                   Routing Decision Engine                        │   │
│  │                                                                   │   │
│  │  IF (job.priority == URGENT && local_gpu.available):             │   │
│  │      route_to(LOCAL_GPU)                                         │   │
│  │  ELIF (job.size > THRESHOLD || batch_count > 10):                │   │
│  │      route_to(CLOUD_GPU)                                         │   │
│  │  ELIF (cloud_gpu.queue_length < local.queue_length):             │   │
│  │      route_to(CLOUD_GPU)                                         │   │
│  │  ELSE:                                                           │   │
│  │      route_to(best_available_worker())                           │   │
│  │                                                                   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│         ┌──────────────────────────┼──────────────────────────┐        │
│         ▼                          ▼                          ▼        │
│  ┌─────────────┐           ┌─────────────┐           ┌─────────────┐  │
│  │ Local Queue │           │ Cloud GPU   │           │ Cloud CPU   │  │
│  │ (Redis)     │           │ Queue       │           │ Queue       │  │
│  │ Priority: 1 │           │ (Pub/Sub)   │           │ (Pub/Sub)   │  │
│  └─────────────┘           └─────────────┘           └─────────────┘  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.3 Job States & Lifecycle

```
                    ┌─────────────┐
                    │   CREATED   │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
              ┌─────│   QUEUED    │─────┐
              │     └──────┬──────┘     │
              │            │            │
              ▼            ▼            ▼
       ┌───────────┐ ┌───────────┐ ┌───────────┐
       │ LOCAL_GPU │ │ CLOUD_GPU │ │ CLOUD_CPU │
       └─────┬─────┘ └─────┬─────┘ └─────┬─────┘
             │             │             │
             └──────┬──────┴──────┬──────┘
                    │             │
                    ▼             ▼
             ┌─────────────┐ ┌─────────────┐
             │ PROCESSING  │ │  CANCELLED  │
             └──────┬──────┘ └─────────────┘
                    │
         ┌──────────┼──────────┐
         │          │          │
         ▼          ▼          ▼
  ┌───────────┐ ┌───────────┐ ┌───────────┐
  │ COMPLETED │ │  FAILED   │ │  TIMEOUT  │
  └───────────┘ └───────────┘ └───────────┘
                    │
                    ▼
             ┌───────────┐
             │  RETRYING │ (max 3 attempts)
             └───────────┘
```

---

## 3. Worker Architecture

### 3.1 Local GPU Workers (On-Premise)

```
┌─────────────────────────────────────────────────────────────────────┐
│                      LOCAL GPU WORKER POOL                           │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                    Worker Manager Service                       │ │
│  │  - Worker registration & heartbeat                              │ │
│  │  - GPU memory monitoring                                        │ │
│  │  - Auto-restart on failure                                      │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                │                                     │
│         ┌──────────────────────┼──────────────────────┐             │
│         ▼                      ▼                      ▼             │
│  ┌─────────────┐        ┌─────────────┐        ┌─────────────┐     │
│  │ GPU Worker 1│        │ GPU Worker 2│        │ GPU Worker N│     │
│  │ (NVIDIA T4) │        │ (NVIDIA T4) │        │ (NVIDIA A10)│     │
│  │             │        │             │        │             │     │
│  │ ┌─────────┐ │        │ ┌─────────┐ │        │ ┌─────────┐ │     │
│  │ │PaddleOCR│ │        │ │PaddleOCR│ │        │ │PaddleOCR│ │     │
│  │ │ Engine  │ │        │ │ Engine  │ │        │ │ Engine  │ │     │
│  │ │(GPU Mode)│ │        │ │(GPU Mode)│ │        │ │(GPU Mode)│ │     │
│  │ └─────────┘ │        │ └─────────┘ │        │ └─────────┘ │     │
│  │             │        │             │        │             │     │
│  │ VRAM: 16GB  │        │ VRAM: 16GB  │        │ VRAM: 24GB  │     │
│  │ Concurrent:4│        │ Concurrent:4│        │ Concurrent:6│     │
│  └─────────────┘        └─────────────┘        └─────────────┘     │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                    Shared Components                            │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │ │
│  │  │ Redis Client │  │ Result Cache │  │ Model Cache  │         │ │
│  │  │ (Job Queue)  │  │ (Local SSD)  │  │ (Shared Mem) │         │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘         │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  Network: 10Gbps internal | Storage: NVMe SSD RAID                  │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 GCP Cloud Run GPU Workers

```
┌─────────────────────────────────────────────────────────────────────┐
│                    GCP CLOUD RUN GPU SERVICE                         │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                    Cloud Run Configuration                      │ │
│  │                                                                  │ │
│  │  Service: paddle-ocr-gpu-worker                                 │ │
│  │  Region: asia-southeast1 (Singapore)                            │ │
│  │  GPU: NVIDIA L4 (24GB VRAM)                                     │ │
│  │  CPU: 8 vCPU                                                    │ │
│  │  Memory: 32GB                                                   │ │
│  │  Min Instances: 1 (always warm)                                 │ │
│  │  Max Instances: 10 (auto-scale)                                 │ │
│  │  Concurrency: 4 requests/instance                               │ │
│  │  Timeout: 300s                                                  │ │
│  │  Startup CPU Boost: Enabled                                     │ │
│  │                                                                  │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                    Container Architecture                       │ │
│  │                                                                  │ │
│  │  ┌──────────────────────────────────────────────────────────┐  │ │
│  │  │              Docker Container (GPU-enabled)               │  │ │
│  │  │                                                           │  │ │
│  │  │  Base: nvidia/cuda:12.2-runtime-ubuntu22.04              │  │ │
│  │  │  Python: 3.10                                             │  │ │
│  │  │  PaddlePaddle: 3.3.0-gpu-cuda12.2                        │  │ │
│  │  │  PaddleOCR: 3.3.2                                         │  │ │
│  │  │                                                           │  │ │
│  │  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │  │ │
│  │  │  │  FastAPI    │  │ OCR Engine  │  │Preprocessing│       │  │ │
│  │  │  │  Worker     │  │ (GPU Mode)  │  │  Pipeline   │       │  │ │
│  │  │  └─────────────┘  └─────────────┘  └─────────────┘       │  │ │
│  │  │                                                           │  │ │
│  │  │  Models pre-loaded in container image (2GB)              │  │ │
│  │  │  Startup time: ~5s (warm) / ~30s (cold)                  │  │ │
│  │  │                                                           │  │ │
│  │  └──────────────────────────────────────────────────────────┘  │ │
│  │                                                                  │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                    Auto-Scaling Policy                          │ │
│  │                                                                  │ │
│  │  Metric: CPU Utilization + Request Count + GPU Memory          │ │
│  │                                                                  │ │
│  │  Scale Up:                                                      │ │
│  │    - CPU > 70% for 60s                                         │ │
│  │    - Queue depth > 10 jobs                                     │ │
│  │    - GPU Memory > 80%                                          │ │
│  │                                                                  │ │
│  │  Scale Down:                                                    │ │
│  │    - CPU < 30% for 300s                                        │ │
│  │    - Queue depth < 2 jobs                                      │ │
│  │    - Min instances: 1 (avoid cold start)                       │ │
│  │                                                                  │ │
│  └────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 4. Message Queue & Event System

### 4.1 Redis Queue Architecture (Local Priority)

```
┌─────────────────────────────────────────────────────────────────────┐
│                     REDIS QUEUE SYSTEM                               │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   Queue Structure                            │    │
│  │                                                               │    │
│  │  ocr:queue:urgent     - Priority 1 (SLA < 5s)               │    │
│  │  ocr:queue:high       - Priority 2 (SLA < 30s)              │    │
│  │  ocr:queue:normal     - Priority 3 (SLA < 120s)             │    │
│  │  ocr:queue:batch      - Priority 4 (SLA < 600s)             │    │
│  │  ocr:queue:local      - Local GPU only jobs                  │    │
│  │                                                               │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   Job Data Structure                         │    │
│  │                                                               │    │
│  │  {                                                            │    │
│  │    "job_id": "uuid-v4",                                      │    │
│  │    "created_at": "2024-01-20T10:30:00Z",                     │    │
│  │    "priority": "normal",                                      │    │
│  │    "status": "queued",                                        │    │
│  │    "routing": "auto",  // auto | local | cloud               │    │
│  │    "payload": {                                               │    │
│  │      "image_url": "gs://bucket/image.jpg",                   │    │
│  │      "language": "vi",                                        │    │
│  │      "options": {...}                                         │    │
│  │    },                                                         │    │
│  │    "metadata": {                                              │    │
│  │      "tenant_id": "tenant-123",                              │    │
│  │      "api_key": "key-xxx",                                   │    │
│  │      "callback_url": "https://..."                           │    │
│  │    },                                                         │    │
│  │    "attempts": 0,                                             │    │
│  │    "max_attempts": 3                                          │    │
│  │  }                                                            │    │
│  │                                                               │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   Result Storage                             │    │
│  │                                                               │    │
│  │  ocr:result:{job_id}   - TTL: 24h                           │    │
│  │  ocr:status:{job_id}   - TTL: 24h                           │    │
│  │  ocr:metrics:daily     - Aggregated metrics                  │    │
│  │                                                               │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 4.2 Google Cloud Pub/Sub (Cloud Events)

```
┌─────────────────────────────────────────────────────────────────────┐
│                   CLOUD PUB/SUB TOPOLOGY                             │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   Topics                                     │    │
│  │                                                               │    │
│  │  ocr-jobs-gpu          - GPU processing jobs                 │    │
│  │  ocr-jobs-cpu          - CPU fallback jobs                   │    │
│  │  ocr-results           - Processing results                  │    │
│  │  ocr-events            - System events (dead letter, etc)    │    │
│  │  ocr-webhooks          - Callback notifications              │    │
│  │                                                               │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                │                                     │
│                                ▼                                     │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   Subscriptions                              │    │
│  │                                                               │    │
│  │  ocr-jobs-gpu-sub      → Cloud Run GPU Service               │    │
│  │                          (Push, ack deadline: 300s)          │    │
│  │                                                               │    │
│  │  ocr-jobs-cpu-sub      → Cloud Run CPU Service               │    │
│  │                          (Push, ack deadline: 120s)          │    │
│  │                                                               │    │
│  │  ocr-results-sub       → Job Hub (Result aggregation)        │    │
│  │                          (Pull, batch: 100)                  │    │
│  │                                                               │    │
│  │  ocr-webhooks-sub      → Cloud Functions (Webhook sender)    │    │
│  │                          (Push, retry: exponential)          │    │
│  │                                                               │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                   Message Schema                             │    │
│  │                                                               │    │
│  │  {                                                            │    │
│  │    "messageId": "123456",                                    │    │
│  │    "publishTime": "2024-01-20T10:30:00Z",                    │    │
│  │    "attributes": {                                            │    │
│  │      "job_id": "uuid",                                       │    │
│  │      "priority": "normal",                                    │    │
│  │      "source": "job-hub"                                     │    │
│  │    },                                                         │    │
│  │    "data": "<base64-encoded job payload>"                    │    │
│  │  }                                                            │    │
│  │                                                               │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 5. Data Flow & Processing Pipeline

### 5.1 Complete Request Flow

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           COMPLETE DATA FLOW                                     │
│                                                                                  │
│  1. CLIENT REQUEST                                                               │
│     ──────────────                                                               │
│     POST /api/v1/ocr/submit                                                      │
│     {                                                                            │
│       "image": "base64...",                                                      │
│       "language": "vi",                                                          │
│       "priority": "normal",                                                      │
│       "routing": "auto"                                                          │
│     }                                                                            │
│                          │                                                       │
│                          ▼                                                       │
│  2. JOB HUB GATEWAY                                                              │
│     ─────────────────                                                            │
│     ┌─────────────────────────────────────────────────────────────────┐         │
│     │ a) Validate request                                              │         │
│     │ b) Generate job_id                                               │         │
│     │ c) Upload image to Cloud Storage (gs://ocr-images/{job_id})     │         │
│     │ d) Classify job (size, priority, complexity)                     │         │
│     │ e) Route to appropriate queue                                    │         │
│     │ f) Return job_id to client (async mode)                          │         │
│     └─────────────────────────────────────────────────────────────────┘         │
│                          │                                                       │
│          ┌───────────────┼───────────────┐                                      │
│          ▼               ▼               ▼                                      │
│  3. QUEUE DISPATCH                                                               │
│     ──────────────                                                               │
│     ┌─────────┐    ┌─────────────┐    ┌─────────────┐                          │
│     │ Redis   │    │ Pub/Sub GPU │    │ Pub/Sub CPU │                          │
│     │ (Local) │    │ (Cloud)     │    │ (Fallback)  │                          │
│     └────┬────┘    └──────┬──────┘    └──────┬──────┘                          │
│          │                │                  │                                   │
│          ▼                ▼                  ▼                                   │
│  4. WORKER PROCESSING                                                            │
│     ─────────────────                                                            │
│     ┌───────────────────────────────────────────────────────────────────┐       │
│     │ a) Receive job from queue                                          │       │
│     │ b) Download image from Cloud Storage                               │       │
│     │ c) Preprocess image (denoise, deskew, enhance)                    │       │
│     │ d) Run PaddleOCR prediction (GPU accelerated)                      │       │
│     │ e) Post-process results (confidence filtering, formatting)         │       │
│     │ f) Upload result to Firestore                                      │       │
│     │ g) Publish completion event                                         │       │
│     └───────────────────────────────────────────────────────────────────┘       │
│                          │                                                       │
│                          ▼                                                       │
│  5. RESULT AGGREGATION                                                           │
│     ──────────────────                                                           │
│     ┌─────────────────────────────────────────────────────────────────┐         │
│     │ a) Job Hub receives completion event                             │         │
│     │ b) Update job status in Cloud SQL                                │         │
│     │ c) If callback_url exists, trigger webhook                       │         │
│     │ d) Cache result in Redis (TTL: 24h)                              │         │
│     └─────────────────────────────────────────────────────────────────┘         │
│                          │                                                       │
│                          ▼                                                       │
│  6. CLIENT RETRIEVAL                                                             │
│     ────────────────                                                             │
│     GET /api/v1/ocr/result/{job_id}                                              │
│     {                                                                            │
│       "job_id": "uuid",                                                          │
│       "status": "completed",                                                     │
│       "result": {                                                                │
│         "text_blocks": [...],                                                    │
│         "full_text": "...",                                                      │
│         "confidence": 0.95                                                       │
│       },                                                                         │
│       "processing_time_ms": 1234,                                                │
│       "worker": "cloud-gpu-instance-1"                                           │
│     }                                                                            │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Deployment Architecture

### 6.1 GCP Infrastructure Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           GCP PROJECT: paddle-ocr-prod                           │
│                           Region: asia-southeast1                                │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                         VPC Network                                      │    │
│  │  ┌───────────────────────────────────────────────────────────────────┐  │    │
│  │  │                    Cloud NAT (Egress)                              │  │    │
│  │  └───────────────────────────────────────────────────────────────────┘  │    │
│  │                                                                          │    │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐      │    │
│  │  │ Public Subnet    │  │ Private Subnet   │  │ Private Subnet   │      │    │
│  │  │ (Load Balancer)  │  │ (Cloud Run)      │  │ (Cloud SQL)      │      │    │
│  │  └──────────────────┘  └──────────────────┘  └──────────────────┘      │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                    Compute Resources                                     │    │
│  │                                                                          │    │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐         │    │
│  │  │ Cloud Run       │  │ Cloud Run       │  │ Cloud Run       │         │    │
│  │  │ Job Hub Gateway │  │ GPU Workers     │  │ CPU Workers     │         │    │
│  │  │                 │  │                 │  │ (Fallback)      │         │    │
│  │  │ vCPU: 4         │  │ GPU: L4 (24GB)  │  │ vCPU: 4         │         │    │
│  │  │ Memory: 8GB     │  │ vCPU: 8         │  │ Memory: 8GB     │         │    │
│  │  │ Min: 2          │  │ Memory: 32GB    │  │ Min: 0          │         │    │
│  │  │ Max: 10         │  │ Min: 1          │  │ Max: 20         │         │    │
│  │  │                 │  │ Max: 10         │  │                 │         │    │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘         │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                    Storage & Database                                    │    │
│  │                                                                          │    │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐         │    │
│  │  │ Cloud Storage   │  │ Cloud SQL       │  │ Firestore       │         │    │
│  │  │ (Images)        │  │ (PostgreSQL)    │  │ (Results)       │         │    │
│  │  │                 │  │                 │  │                 │         │    │
│  │  │ Bucket:         │  │ Instance: db-1  │  │ Mode: Native    │         │    │
│  │  │ ocr-images      │  │ vCPU: 2         │  │ Multi-region    │         │    │
│  │  │ ocr-results     │  │ Memory: 8GB     │  │                 │         │    │
│  │  │ ocr-models      │  │ Storage: 100GB  │  │                 │         │    │
│  │  │                 │  │ HA: Enabled     │  │                 │         │    │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘         │    │
│  │                                                                          │    │
│  │  ┌─────────────────┐  ┌─────────────────┐                               │    │
│  │  │ Memorystore     │  │ Cloud Pub/Sub   │                               │    │
│  │  │ (Redis)         │  │                 │                               │    │
│  │  │                 │  │ Topics: 5       │                               │    │
│  │  │ Tier: Standard  │  │ Subscriptions:8 │                               │    │
│  │  │ Memory: 5GB     │  │                 │                               │    │
│  │  │ HA: Enabled     │  │                 │                               │    │
│  │  └─────────────────┘  └─────────────────┘                               │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                    Observability                                         │    │
│  │                                                                          │    │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐         │    │
│  │  │ Cloud Logging   │  │ Cloud Monitoring│  │ Cloud Trace     │         │    │
│  │  │                 │  │                 │  │                 │         │    │
│  │  │ Retention: 30d  │  │ Dashboards: 5   │  │ Sampling: 10%   │         │    │
│  │  │ Export: BigQuery│  │ Alerts: 15      │  │                 │         │    │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘         │    │
│  │                                                                          │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Hybrid Connectivity (Local ↔ Cloud)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                      HYBRID CONNECTIVITY                                         │
│                                                                                  │
│  ┌─────────────────────────────────────┐    ┌─────────────────────────────────┐ │
│  │          ON-PREMISE                  │    │           GCP CLOUD             │ │
│  │                                      │    │                                 │ │
│  │  ┌──────────────────────────────┐   │    │   ┌──────────────────────────┐  │ │
│  │  │      Local GPU Cluster       │   │    │   │     Cloud Run Services    │  │ │
│  │  │                              │   │    │   │                          │  │ │
│  │  │  ┌────────┐  ┌────────┐     │   │    │   │  ┌─────┐  ┌─────┐       │  │ │
│  │  │  │Worker 1│  │Worker 2│     │   │    │   │  │ GPU │  │ CPU │       │  │ │
│  │  │  └────────┘  └────────┘     │   │    │   │  └─────┘  └─────┘       │  │ │
│  │  │                              │   │    │   │                          │  │ │
│  │  └──────────────┬───────────────┘   │    │   └────────────┬─────────────┘  │ │
│  │                 │                    │    │                │               │ │
│  │  ┌──────────────▼───────────────┐   │    │   ┌────────────▼─────────────┐  │ │
│  │  │      Redis (Local Queue)     │   │    │   │      Pub/Sub Topics      │  │ │
│  │  │                              │   │    │   │                          │  │ │
│  │  └──────────────┬───────────────┘   │    │   └────────────┬─────────────┘  │ │
│  │                 │                    │    │                │               │ │
│  │  ┌──────────────▼───────────────┐   │    │   ┌────────────▼─────────────┐  │ │
│  │  │    Local Job Hub Agent       │   │    │   │    Cloud Job Hub         │  │ │
│  │  │    (Lightweight)             │◄──┼────┼──►│    (Primary)             │  │ │
│  │  │                              │   │    │   │                          │  │ │
│  │  └──────────────────────────────┘   │    │   └──────────────────────────┘  │ │
│  │                                      │    │                                 │ │
│  └──────────────────────────────────────┘    └─────────────────────────────────┘ │
│                         │                                    │                   │
│                         │          VPN / Cloud               │                   │
│                         │◄───────Interconnect────────────────►│                   │
│                         │       (Dedicated/IPsec)            │                   │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                    SYNC MECHANISMS                                           │ │
│  │                                                                              │ │
│  │  1. Job Sync: Local Agent polls Cloud Hub for overflow jobs                 │ │
│  │  2. Status Sync: Bi-directional status updates via Pub/Sub                  │ │
│  │  3. Result Sync: Results uploaded to Cloud Storage, indexed in Firestore   │ │
│  │  4. Health Sync: Local workers report health to Cloud Monitoring            │ │
│  │                                                                              │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Performance Benchmarks & Sizing

### 7.1 Expected Performance

| Metric | Local GPU (T4) | Cloud Run GPU (L4) | Cloud Run CPU |
|--------|---------------|--------------------|--------------|
| Cold Start | N/A (always warm) | ~30s | ~10s |
| Warm Start | <1s | ~5s | ~3s |
| Single Image (A4) | ~0.8s | ~0.5s | ~8s |
| Batch (10 images) | ~5s | ~4s | ~60s |
| Throughput | 75 img/min | 120 img/min | 7.5 img/min |
| Concurrent Jobs | 4/worker | 4/instance | 4/instance |

### 7.2 Cost Estimation (Monthly)

| Component | Configuration | Estimated Cost (USD) |
|-----------|--------------|---------------------|
| Cloud Run Job Hub | 2 instances, 4vCPU, 8GB | ~$150 |
| Cloud Run GPU | 1-10 instances, L4 GPU | ~$500-2,000 |
| Cloud Run CPU | 0-20 instances (fallback) | ~$0-200 |
| Memorystore Redis | 5GB, Standard | ~$200 |
| Cloud SQL | 2vCPU, 8GB, 100GB | ~$150 |
| Cloud Storage | 100GB + egress | ~$50 |
| Pub/Sub | 1M messages/month | ~$40 |
| Cloud Logging | 50GB/month | ~$25 |
| **Total** | | **~$1,100-2,800/month** |

---

## 8. Security Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         SECURITY LAYERS                                          │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  Layer 1: Network Security                                               │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │    │
│  │  │ Cloud Armor │  │ Cloud NAT   │  │ VPC Firewall│  │ Private     │    │    │
│  │  │ (WAF/DDoS)  │  │ (Egress)    │  │ Rules       │  │ Google      │    │    │
│  │  │             │  │             │  │             │  │ Access      │    │    │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  Layer 2: Authentication & Authorization                                 │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │    │
│  │  │ API Keys    │  │ OAuth 2.0   │  │ IAM Roles   │  │ Service     │    │    │
│  │  │ (X-API-Key) │  │ (JWT)       │  │ (RBAC)      │  │ Accounts    │    │    │
│  │  │             │  │             │  │             │  │             │    │    │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  Layer 3: Data Security                                                  │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │    │
│  │  │ TLS 1.3     │  │ Encryption  │  │ Data        │  │ Secret      │    │    │
│  │  │ (In-Transit)│  │ at Rest     │  │ Masking     │  │ Manager     │    │    │
│  │  │             │  │ (CMEK)      │  │ (PII)       │  │             │    │    │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  Layer 4: Audit & Compliance                                             │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │    │
│  │  │ Audit Logs  │  │ Access Logs │  │ Data        │  │ Retention   │    │    │
│  │  │ (Cloud      │  │ (Request    │  │ Lineage     │  │ Policies    │    │    │
│  │  │  Audit)     │  │  Logging)   │  │             │  │ (30/90/365) │    │    │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 9. Monitoring & Observability

### 9.1 Key Metrics Dashboard

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    OCR SYSTEM DASHBOARD                                          │
│                                                                                  │
│  ┌─────────────────────────┐  ┌─────────────────────────┐                       │
│  │  Jobs Processed Today   │  │  Current Queue Depth    │                       │
│  │  ┌───────────────────┐  │  │  ┌───────────────────┐  │                       │
│  │  │     12,456        │  │  │  │      23           │  │                       │
│  │  │   ▲ 15% vs yday   │  │  │  │   Local: 5        │  │                       │
│  │  └───────────────────┘  │  │  │   Cloud: 18       │  │                       │
│  └─────────────────────────┘  │  └───────────────────┘  │                       │
│                               └─────────────────────────┘                       │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  Processing Latency (P50 / P95 / P99)                                    │    │
│  │  ┌─────────────────────────────────────────────────────────────────┐    │    │
│  │  │  Local GPU:  0.8s / 1.2s / 2.1s  ████████░░░░░░░░░░░░          │    │    │
│  │  │  Cloud GPU:  0.5s / 0.9s / 1.5s  ██████░░░░░░░░░░░░░░          │    │    │
│  │  │  Cloud CPU:  7.5s / 12s / 18s    ████████████████████████████  │    │    │
│  │  └─────────────────────────────────────────────────────────────────┘    │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
│  ┌──────────────────────────────┐  ┌──────────────────────────────┐            │
│  │  Worker Status               │  │  Error Rate                   │            │
│  │  ┌────────────────────────┐  │  │  ┌────────────────────────┐  │            │
│  │  │  Local GPU:  3/3 ✓     │  │  │  │  Overall: 0.12%        │  │            │
│  │  │  Cloud GPU:  4/10      │  │  │  │  ┌──────────────────┐  │  │            │
│  │  │  Cloud CPU:  2/20      │  │  │  │  │▁▁▂▁▁▁▃▁▁▁▁▁▁▁▁▁│  │  │            │
│  │  │                        │  │  │  │  └──────────────────┘  │  │            │
│  │  └────────────────────────┘  │  │  └────────────────────────┘  │            │
│  └──────────────────────────────┘  └──────────────────────────────┘            │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  GPU Memory Utilization                                                  │    │
│  │  ┌─────────────────────────────────────────────────────────────────┐    │    │
│  │  │  Local T4-1:  ████████████░░░░░░░░  58%                         │    │    │
│  │  │  Local T4-2:  █████████████████░░░  72%                         │    │    │
│  │  │  Cloud L4-1:  ██████████░░░░░░░░░░  45%                         │    │    │
│  │  │  Cloud L4-2:  ████████████████░░░░  68%                         │    │    │
│  │  └─────────────────────────────────────────────────────────────────┘    │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 9.2 Alerting Rules

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| High Queue Depth | queue_depth > 100 for 5m | Warning | Scale up Cloud Run |
| Worker Down | health_check_failed for 2m | Critical | PagerDuty + Auto-restart |
| High Error Rate | error_rate > 5% for 5m | Critical | PagerDuty |
| High Latency | p95_latency > 10s for 5m | Warning | Investigate |
| GPU OOM | gpu_memory > 90% for 1m | Warning | Redistribute load |
| Low Throughput | throughput < 10 img/min | Warning | Check workers |

---

## 10. Implementation Roadmap

### Phase 1: Foundation (2-3 weeks)
- [ ] Set up GCP project và VPC
- [ ] Deploy Job Hub Gateway (Cloud Run)
- [ ] Set up Redis (Memorystore)
- [ ] Set up Pub/Sub topics/subscriptions
- [ ] Implement basic job routing

### Phase 2: GPU Workers (2-3 weeks)
- [ ] Build GPU-enabled Docker image
- [ ] Deploy Cloud Run GPU service
- [ ] Implement worker health checks
- [ ] Set up auto-scaling policies

### Phase 3: Local Integration (2 weeks)
- [ ] Set up VPN/Interconnect
- [ ] Deploy Local Job Hub Agent
- [ ] Implement job sync mechanism
- [ ] Test hybrid routing

### Phase 4: Production Readiness (2 weeks)
- [ ] Security hardening
- [ ] Monitoring dashboards
- [ ] Alerting setup
- [ ] Load testing
- [ ] Documentation

---

## 11. Appendix

### A. API Specifications

```yaml
openapi: 3.0.0
info:
  title: PaddleOCR Job Hub API
  version: 2.0.0

paths:
  /api/v2/ocr/submit:
    post:
      summary: Submit OCR job
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                image:
                  type: string
                  format: base64
                image_url:
                  type: string
                  format: uri
                language:
                  type: string
                  enum: [en, vi, ch, ja, ko]
                priority:
                  type: string
                  enum: [urgent, high, normal, batch]
                routing:
                  type: string
                  enum: [auto, local, cloud]
                callback_url:
                  type: string
                  format: uri
      responses:
        202:
          description: Job accepted
          content:
            application/json:
              schema:
                type: object
                properties:
                  job_id:
                    type: string
                  status:
                    type: string
                  estimated_time_ms:
                    type: integer
```

### B. Environment Variables

```bash
# Job Hub Gateway
JOB_HUB_PORT=8080
REDIS_URL=redis://10.0.0.1:6379
PUBSUB_PROJECT=paddle-ocr-prod
CLOUD_SQL_CONNECTION=paddle-ocr-prod:asia-southeast1:ocr-db

# GPU Worker
OCR_USE_GPU=true
OCR_GPU_ID=0
OCR_MODEL_DIR=/models
OCR_BATCH_SIZE=4
WORKER_CONCURRENCY=4

# Security
API_KEY_HEADER=X-API-Key
JWT_SECRET=<from-secret-manager>
ALLOWED_ORIGINS=https://app.example.com
```
