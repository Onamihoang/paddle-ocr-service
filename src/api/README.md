# PaddleOCR FastAPI Backend

High-performance, async-first OCR API built with FastAPI, featuring batch processing, result editing, and comprehensive monitoring.

## Features

- **Async/Await Architecture**: Built on FastAPI with full async support for high concurrency
- **Single & Batch OCR**: Process single images or batches with background task support
- **Result Editing**: Edit OCR results with full version history and rollback capability
- **Verification System**: Mark results as verified with audit trail
- **Auto-generated Documentation**: Interactive Swagger UI and ReDoc
- **Type Safety**: Full Pydantic validation for requests and responses
- **Error Handling**: Comprehensive error handling with detailed error messages
- **CORS Support**: Configurable CORS for web applications
- **Monitoring Ready**: Structured logging and health check endpoints

## Project Structure

```
src/api/
├── __init__.py              # Package initialization
├── main.py                  # FastAPI application and middleware
├── config.py                # Settings and configuration
├── models/
│   ├── __init__.py
│   ├── request.py          # Pydantic request models
│   └── response.py         # Pydantic response models
└── routes/
    ├── __init__.py
    ├── ocr.py              # OCR endpoints
    └── editor.py           # Editor endpoints
```

## Quick Start

### 1. Install Dependencies

```bash
# Using pip
pip install -r requirements-api.txt

# Or using conda (if in paddle_env)
conda activate paddle_env
pip install -r requirements-api.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
nano .env
```

### 3. Run Development Server

```bash
# From project root
cd /Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR

# Run with uvicorn
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Or with Python module
python -m uvicorn src.api.main:app --reload
```

### 4. Access API Documentation

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc
- **OpenAPI JSON**: http://localhost:8000/api/openapi.json

## API Endpoints

### OCR Endpoints

#### POST /api/v1/ocr - Single Image OCR

Process a single image with OCR.

**Request:**
```json
{
  "image": "https://example.com/invoice.jpg",
  "language": "en",
  "preprocessing": ["denoise", "deskew"],
  "output_format": "json",
  "detect_orientation": true,
  "extract_tables": true,
  "min_confidence": 0.7
}
```

**Response:**
```json
{
  "status": "success",
  "job_id": "job_abc123xyz",
  "results": [
    {
      "text": "Invoice Number: INV-2024-001",
      "confidence": 0.95,
      "bbox": [[100, 200], [400, 200], [400, 230], [100, 230]],
      "block_id": "blk_123abc",
      "language": "en",
      "is_vertical": false
    }
  ],
  "processing_time_ms": 234,
  "image_size": [1920, 1080]
}
```

#### POST /api/v1/ocr/batch - Batch OCR

Process multiple images asynchronously.

**Request:**
```json
{
  "images": [
    "https://example.com/page1.jpg",
    "https://example.com/page2.jpg"
  ],
  "language": "en",
  "async_processing": true,
  "priority": 5
}
```

**Response:**
```json
{
  "status": "pending",
  "job_id": "batch_job_xyz789",
  "total_images": 2,
  "estimated_completion_time": 10,
  "results_url": "/api/v1/ocr/result/batch_job_xyz789"
}
```

#### GET /api/v1/ocr/status/{job_id} - Check Job Status

Get the current status of an OCR job.

**Response:**
```json
{
  "job_id": "batch_job_xyz789",
  "status": "processing",
  "progress": 50,
  "created_at": "2024-01-18T10:00:00Z",
  "started_at": "2024-01-18T10:00:05Z",
  "results_available": false
}
```

#### GET /api/v1/ocr/result/{job_id} - Get Job Results

Retrieve results of a completed job.

**Query Parameters:**
- `page` (int): Page number (default: 1)
- `page_size` (int): Results per page (default: 50, max: 100)

#### DELETE /api/v1/ocr/job/{job_id} - Cancel/Delete Job

Cancel a running job or delete job data.

### Editor Endpoints

#### PUT /api/v1/result/{result_id}/text - Update Text

Update text content of a recognized block.

**Request:**
```json
{
  "text": "Corrected text value",
  "confidence": 0.95,
  "metadata": {
    "editor": "user123",
    "reason": "OCR error"
  }
}
```

**Query Parameters:**
- `user_id` (required): User making the change

#### PUT /api/v1/result/{result_id}/bbox - Update Bounding Box

Update bounding box coordinates.

**Request:**
```json
{
  "bbox": [[100, 200], [300, 200], [300, 250], [100, 250]],
  "confidence": 0.98
}
```

#### POST /api/v1/result/{result_id}/verify - Verify Result

Mark a result as verified.

**Request:**
```json
{
  "verified": true,
  "corrections": ["Fixed typo in line 3"],
  "verifier": "user123",
  "notes": "All information verified"
}
```

#### GET /api/v1/result/{result_id}/history - Get Edit History

Retrieve complete edit history.

**Query Parameters:**
- `limit` (int): Max entries (default: 50, max: 500)
- `offset` (int): Pagination offset (default: 0)

#### POST /api/v1/result/{result_id}/rollback/{history_id} - Rollback

Rollback to a previous version.

**Query Parameters:**
- `user_id` (required): User performing rollback

#### POST /api/v1/result/demo - Create Demo Result

Create a demo result for testing (development only).

## Configuration

### Environment Variables

All settings can be configured via environment variables with the `APP_` prefix:

```bash
APP_DEBUG=true
APP_PORT=8000
APP_REDIS_HOST=localhost
APP_DATABASE_URL=postgresql+asyncpg://user:pass@localhost/db
```

See `.env.example` for complete configuration options.

### Settings Class

Access settings in your code:

```python
from src.api.config import settings

print(settings.debug)
print(settings.redis_url)
```

## Production Deployment

### Using Uvicorn

```bash
uvicorn src.api.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --proxy-headers \
  --forwarded-allow-ips='*'
```

### Using Gunicorn + Uvicorn Workers

```bash
gunicorn src.api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

### Docker

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY src/ ./src/

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - APP_REDIS_HOST=redis
      - APP_DATABASE_URL=postgresql+asyncpg://user:pass@postgres/paddleocr
    depends_on:
      - redis
      - postgres

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: paddleocr
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

## Testing

### Run Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov httpx

# Run tests
pytest tests/

# With coverage
pytest --cov=src/api tests/

# Specific test file
pytest tests/test_ocr.py -v
```

### Example Test

```python
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_single_ocr():
    response = client.post("/api/v1/ocr", json={
        "image": "https://example.com/test.jpg",
        "language": "en"
    })
    assert response.status_code == 200
    assert "job_id" in response.json()
```

## Monitoring

### Health Check

```bash
curl http://localhost:8000/health
```

### Metrics

If Prometheus metrics are enabled:

```bash
curl http://localhost:8000/metrics
```

### Request Tracing

Every response includes:
- `X-Request-ID`: Unique request identifier
- `X-Processing-Time`: Processing time in milliseconds

## Development

### Code Formatting

```bash
# Format with black
black src/api/

# Sort imports
isort src/api/

# Lint with flake8
flake8 src/api/
```

### Type Checking

```bash
mypy src/api/
```

## Next Steps

1. **Integrate PaddleOCR Engine**: Replace mock OCR processing with actual PaddleOCR
2. **Add Redis/Database**: Implement persistent storage for jobs and results
3. **Background Workers**: Set up Celery workers for async processing
4. **Authentication**: Add JWT authentication and API key support
5. **Rate Limiting**: Implement rate limiting middleware
6. **File Uploads**: Support direct file uploads in addition to URLs
7. **Webhooks**: Implement callback notifications for async jobs
8. **Caching**: Add Redis caching for frequently accessed results
9. **Monitoring**: Integrate Prometheus, Grafana, and Sentry
10. **Tests**: Write comprehensive unit and integration tests

## License

[Your License Here]

## Support

For issues and questions, please open an issue on the project repository.
