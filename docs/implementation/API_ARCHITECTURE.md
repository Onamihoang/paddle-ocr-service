# FastAPI Architecture Diagram

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│  (Web Browser, Mobile App, Command Line, Third-party Services)  │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               │ HTTP/HTTPS
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Application                         │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                    Middleware Stack                         │ │
│  │  • CORS Middleware                                          │ │
│  │  • GZip Compression                                         │ │
│  │  • Request ID & Timing                                      │ │
│  │  • Exception Handlers                                       │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                     API Routes                              │ │
│  │                                                              │ │
│  │  ┌─────────────────┐      ┌──────────────────┐            │ │
│  │  │  OCR Routes     │      │  Editor Routes   │            │ │
│  │  │                 │      │                  │            │ │
│  │  │ • /ocr          │      │ • /result/:id    │            │ │
│  │  │ • /ocr/batch    │      │   /text          │            │ │
│  │  │ • /ocr/status   │      │   /bbox          │            │ │
│  │  │ • /ocr/result   │      │   /verify        │            │ │
│  │  │ • /ocr/job      │      │   /history       │            │ │
│  │  │                 │      │   /rollback      │            │ │
│  │  └─────────────────┘      └──────────────────┘            │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │              Pydantic Models (Validation)                   │ │
│  │  • Request Models   • Response Models   • Enums            │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                   │
└──────────┬──────────────────────┬────────────────────┬──────────┘
           │                      │                    │
           ▼                      ▼                    ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  OCR Engine      │  │  Storage Layer   │  │  Job Queue       │
│                  │  │                  │  │                  │
│ • PaddleOCR      │  │ • PostgreSQL     │  │ • Redis          │
│ • Preprocessing  │  │ • Redis Cache    │  │ • Celery         │
│ • Table Extract  │  │ • File Storage   │  │ • Background     │
│ • GPU/CPU        │  │ • S3/MinIO       │  │   Tasks          │
└──────────────────┘  └──────────────────┘  └──────────────────┘
```

## Request Flow

### Single OCR Request Flow

```
Client
  │
  │ POST /api/v1/ocr
  │ { image, language, preprocessing... }
  ▼
FastAPI
  │
  ├─► Pydantic Validation (OCRRequest)
  │
  ├─► Extract & Validate Image (URL or Base64)
  │
  ├─► Process Image
  │   │
  │   ├─► Download Image (if URL)
  │   │
  │   ├─► Apply Preprocessing
  │   │   ├─► Denoise
  │   │   ├─► Deskew
  │   │   └─► Binarize
  │   │
  │   ├─► Run PaddleOCR Engine
  │   │
  │   └─► Extract Results
  │
  ├─► Build Response (OCRResponse)
  │   ├─► Job ID
  │   ├─► Text Blocks with BBox
  │   ├─► Confidence Scores
  │   └─► Processing Time
  │
  ▼
Client receives JSON Response
```

### Batch OCR Request Flow

```
Client
  │
  │ POST /api/v1/ocr/batch
  │ { images: [...], async_processing: true }
  ▼
FastAPI
  │
  ├─► Pydantic Validation (BatchOCRRequest)
  │
  ├─► Create Job Entry
  │   └─► Store in JOBS_DB (Redis in production)
  │
  ├─► Queue Background Task
  │   │
  │   └─► Background Worker
  │       │
  │       ├─► Process Each Image
  │       │   ├─► Download
  │       │   ├─► Preprocess
  │       │   ├─► OCR
  │       │   └─► Store Result
  │       │
  │       ├─► Update Progress
  │       │
  │       └─► Store Final Results
  │
  ├─► Return Immediately
  │   └─► { job_id, status: "pending", results_url }
  │
  ▼
Client
  │
  │ (Poll or Webhook)
  │
  │ GET /api/v1/ocr/status/{job_id}
  ▼
Status Response
  │
  │ { status, progress, results_available }
  │
  ▼
Client
  │
  │ GET /api/v1/ocr/result/{job_id}
  ▼
Results Response
```

### Edit & History Flow

```
Client
  │
  │ PUT /api/v1/result/{id}/text
  │ { text: "corrected", confidence: 0.95 }
  ▼
FastAPI
  │
  ├─► Validate Update (TextBlockUpdate)
  │
  ├─► Get Current Result
  │
  ├─► Store Previous Value
  │
  ├─► Update Result
  │   └─► Update text, confidence, metadata
  │
  ├─► Create History Entry
  │   └─► { timestamp, changed_by, previous, new }
  │
  ├─► Return Response
  │   └─► { status, updated_at, history_id }
  │
  ▼
Client
  │
  │ GET /api/v1/result/{id}/history
  ▼
History Response
  │
  │ { history: [entry1, entry2, ...] }
  │
  ▼
Client
  │
  │ (Optional) Rollback
  │ POST /api/v1/result/{id}/rollback/{history_id}
  ▼
Rollback to Previous State
```

## Data Models Hierarchy

```
Request Models                Response Models
═══════════════              ═══════════════

OCRRequest                   OCRResponse
├─ image                     ├─ status
├─ language                  ├─ job_id
├─ preprocessing             ├─ results: [TextBlock]
├─ output_format             │  ├─ text
├─ detect_orientation        │  ├─ confidence
├─ extract_tables            │  ├─ bbox
├─ return_confidence         │  ├─ block_id
└─ min_confidence            │  ├─ language
                             │  ├─ is_vertical
BatchOCRRequest              │  ├─ font_size
├─ images: [str]             │  └─ line_number
├─ language                  ├─ processing_time_ms
├─ preprocessing             ├─ image_size
├─ output_format             ├─ page_count
├─ async_processing          └─ metadata
├─ callback_url
└─ priority                  BatchOCRResponse
                             ├─ status
TextBlockUpdate              ├─ job_id
├─ text                      ├─ total_images
├─ confidence                ├─ processed_images
└─ metadata                  ├─ failed_images
                             ├─ estimated_completion_time
BBoxUpdate                   └─ results_url
├─ bbox: [[x,y], ...]
└─ confidence                JobStatusResponse
                             ├─ job_id
VerificationRequest          ├─ status
├─ verified                  ├─ progress
├─ corrections               ├─ created_at
├─ verifier                  ├─ started_at
└─ notes                     ├─ completed_at
                             ├─ error_message
                             └─ results_available

                             EditResponse
                             ├─ status
                             ├─ result_id
                             ├─ updated_at
                             ├─ previous_value
                             ├─ new_value
                             └─ history_id

                             HistoryResponse
                             ├─ status
                             ├─ result_id
                             ├─ total_changes
                             └─ history: [HistoryEntry]
                                ├─ history_id
                                ├─ timestamp
                                ├─ change_type
                                ├─ changed_by
                                ├─ previous_value
                                ├─ new_value
                                └─ metadata
```

## Middleware Stack

```
Incoming Request
      │
      ▼
┌──────────────────────┐
│  CORS Middleware     │ ◄─── Allow cross-origin requests
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│  GZip Middleware     │ ◄─── Compress responses > 1KB
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│  Request ID &        │ ◄─── Add X-Request-ID
│  Timing Middleware   │      Track processing time
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│  Route Handler       │ ◄─── Process request
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│  Exception Handlers  │ ◄─── Catch & format errors
│  • Validation        │      • RequestValidationError
│  • ValueError        │      • ValueError
│  • General           │      • Exception
└──────────────────────┘
      │
      ▼
Outgoing Response
```

## Storage Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Application Layer                      │
└─────────┬───────────────────────┬───────────────────────┘
          │                       │
          ▼                       ▼
┌─────────────────┐     ┌─────────────────┐
│   Hot Storage   │     │   Cold Storage  │
│   (Redis)       │     │   (PostgreSQL)  │
│                 │     │                 │
│ • Job Queue     │     │ • OCR Results   │
│ • Job Status    │     │ • Edit History  │
│ • Session Cache │     │ • Verification  │
│ • Rate Limits   │     │ • User Data     │
│                 │     │ • Analytics     │
│ TTL: Minutes    │     │ Persistent      │
└─────────────────┘     └─────────────────┘
          │                       │
          └───────────┬───────────┘
                      ▼
            ┌─────────────────┐
            │  File Storage   │
            │  (S3/MinIO)     │
            │                 │
            │ • Images        │
            │ • PDF Exports   │
            │ • Backups       │
            └─────────────────┘
```

## Background Task Processing

```
Main Thread                    Background Worker
═══════════                    ═════════════════

POST /ocr/batch
    │
    ├─► Create Job
    │   └─► JOBS_DB[job_id]
    │
    ├─► Queue Task ───────────►  process_batch_images()
    │                                 │
    │                                 ├─► Update status: PROCESSING
    │                                 │
    │                                 ├─► For each image:
    │                                 │   ├─► Download
    │                                 │   ├─► Preprocess
    │                                 │   ├─► OCR
    │                                 │   ├─► Store result
    │                                 │   └─► Update progress
    │                                 │
    │                                 ├─► Store final results
    │                                 │
    │                                 └─► Update status: COMPLETED
    │
    └─► Return immediately
        { job_id, status: "pending" }


GET /ocr/status/{job_id}
    │
    └─► Read JOBS_DB[job_id]
        { status, progress, ... }


GET /ocr/result/{job_id}
    │
    └─► Read RESULTS_DB[job_id]
        { results: [...] }
```

## Error Handling Flow

```
Request
  │
  ▼
┌─────────────────────────────┐
│  Request Validation Error   │
│  (Pydantic)                 │
└─────────────────────────────┘
  │
  ├─► 422 UNPROCESSABLE_ENTITY
  │   {
  │     "status": "error",
  │     "error": {
  │       "code": "VALIDATION_ERROR",
  │       "message": "Request validation failed",
  │       "details": [...]
  │     }
  │   }
  │
┌─────────────────────────────┐
│  ValueError                 │
│  (Business Logic)           │
└─────────────────────────────┘
  │
  ├─► 400 BAD_REQUEST
  │   {
  │     "status": "error",
  │     "error": {
  │       "code": "VALUE_ERROR",
  │       "message": "..."
  │     }
  │   }
  │
┌─────────────────────────────┐
│  HTTPException              │
│  (Raised by endpoints)      │
└─────────────────────────────┘
  │
  ├─► Custom Status Code
  │   {
  │     "detail": {
  │       "code": "...",
  │       "message": "..."
  │     }
  │   }
  │
┌─────────────────────────────┐
│  Unexpected Error           │
│  (Exception)                │
└─────────────────────────────┘
  │
  └─► 500 INTERNAL_SERVER_ERROR
      {
        "status": "error",
        "error": {
          "code": "INTERNAL_SERVER_ERROR",
          "message": "An unexpected error occurred"
        }
      }
```

## Deployment Architecture

```
                    ┌─────────────────┐
                    │  Load Balancer  │
                    │   (Nginx/ALB)   │
                    └────────┬────────┘
                             │
           ┌─────────────────┼─────────────────┐
           │                 │                 │
           ▼                 ▼                 ▼
    ┌───────────┐     ┌───────────┐    ┌───────────┐
    │  FastAPI  │     │  FastAPI  │    │  FastAPI  │
    │  Worker 1 │     │  Worker 2 │    │  Worker N │
    └─────┬─────┘     └─────┬─────┘    └─────┬─────┘
          │                 │                 │
          └─────────────────┼─────────────────┘
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
          ▼                 ▼                 ▼
    ┌─────────┐      ┌──────────┐     ┌──────────┐
    │  Redis  │      │ PostgreSQL│     │  Celery  │
    │  Cache  │      │ Database  │     │ Workers  │
    └─────────┘      └──────────┘     └──────────┘
```

## Configuration Management

```
Environment Variables (.env)
           │
           ▼
┌──────────────────────────┐
│  Pydantic Settings       │
│                          │
│  • Validation            │
│  • Type Conversion       │
│  • Default Values        │
│  • Computed Fields       │
└──────────────────────────┘
           │
           ▼
┌──────────────────────────┐
│  Global settings object  │
│                          │
│  settings.redis_url      │
│  settings.database_url   │
│  settings.debug          │
│  settings.workers        │
└──────────────────────────┘
           │
           ▼
    Used throughout app
```

## Summary

This architecture provides:

✅ **Scalability**: Async operations, background tasks, horizontal scaling
✅ **Reliability**: Error handling, job tracking, retry mechanisms
✅ **Maintainability**: Modular design, type safety, clear separation of concerns
✅ **Observability**: Request tracing, logging, metrics, health checks
✅ **Flexibility**: Configuration management, plugin architecture
✅ **Performance**: Caching, compression, connection pooling
