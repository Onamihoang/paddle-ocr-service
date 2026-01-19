# Journey 07: API Integration

## Mô tả
Developer tích hợp OCR service vào ứng dụng của họ thông qua REST API.

## Persona
**Software Developer** - Cần tích hợp OCR vào hệ thống hiện có

## User Goal
> "Tôi muốn gọi API OCR từ ứng dụng của mình để tự động xử lý tài liệu"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│ SIGNUP  │────▶│ GET API │────▶│  READ   │────▶│  TEST   │
│         │     │   KEY   │     │  DOCS   │     │   API   │
└─────────┘     └─────────┘     └─────────┘     └─────────┘
                                                    │
                    ┌───────────────────────────────┤
                    │               │               │
                    ▼               ▼               ▼
               ┌─────────┐     ┌─────────┐     ┌─────────┐
               │IMPLEMENT│     │ MONITOR │     │  SCALE  │
               │  CODE   │     │  USAGE  │     │   UP    │
               └─────────┘     └─────────┘     └─────────┘
```

---

## Screens

### Screen 1: Developer Dashboard
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Welcome back, Developer!                                   │
│                                                             │
│  ┌────────────────────────┬────────────────────────────┐   │
│  │ API Key                │ Usage This Month           │   │
│  ├────────────────────────┼────────────────────────────┤   │
│  │                        │                            │   │
│  │ sk_live_abc123...      │ ┌────────────────────┐    │   │
│  │ [Copy] [Regenerate]    │ │ ████████░░░░░ 65% │    │   │
│  │                        │ │ 6,500 / 10,000    │    │   │
│  │ Created: 2024-01-01    │ │ requests          │    │   │
│  │ Last used: 2 min ago   │ └────────────────────┘    │   │
│  │                        │                            │   │
│  └────────────────────────┴────────────────────────────┘   │
│                                                             │
│  Quick Links:                                               │
│  ┌──────────────┬──────────────┬──────────────┐           │
│  │ 📖 API Docs  │ 🧪 Playground │ 💻 SDKs     │           │
│  │              │               │              │           │
│  │ Full API     │ Test API     │ Python, JS   │           │
│  │ reference    │ in browser   │ Node, Go     │           │
│  └──────────────┴──────────────┴──────────────┘           │
│                                                             │
│  Recent API Calls:                                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Time     │ Endpoint        │ Status │ Duration     │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 14:32:15 │ POST /ocr       │ 200 ✓  │ 2.3s        │   │
│  │ 14:31:48 │ GET /result/123 │ 200 ✓  │ 0.1s        │   │
│  │ 14:30:22 │ POST /ocr       │ 200 ✓  │ 3.1s        │   │
│  │ 14:28:55 │ POST /extract   │ 400 ✗  │ 0.05s       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Copy API key
- Regenerate API key
- Access documentation
- Use API playground
- Download SDKs
- View recent calls

---

### Screen 2: API Documentation
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┬───────────────────────────────────────┐   │
│  │ Navigation  │ OCR API Reference                     │   │
│  ├─────────────┼───────────────────────────────────────┤   │
│  │             │                                       │   │
│  │ Overview    │ # POST /api/v1/ocr                   │   │
│  │             │                                       │   │
│  │ ─────────── │ Process an image and extract text.   │   │
│  │             │                                       │   │
│  │ OCR         │ ## Request                           │   │
│  │  • Basic    │                                       │   │
│  │  • Status   │ ```bash                              │   │
│  │  • Result   │ curl -X POST \                       │   │
│  │             │   https://api.ocr.com/v1/ocr \       │   │
│  │ Extract     │   -H "Authorization: Bearer $KEY" \  │   │
│  │  • Detect   │   -F "file=@invoice.jpg" \           │   │
│  │  • Fields   │   -F "language=auto" \               │   │
│  │             │   -F "preprocessing=true"            │   │
│  │ Layout      │ ```                                  │   │
│  │  • Analyze  │                                       │   │
│  │  • Zones    │ ## Parameters                        │   │
│  │             │                                       │   │
│  │ Translate   │ | Name          | Type   | Required |│   │
│  │  • Single   │ |---------------|--------|----------|│   │
│  │  • Batch    │ | file          | binary | Yes      |│   │
│  │             │ | language      | string | No       |│   │
│  │ Batch       │ | preprocessing | bool   | No       |│   │
│  │  • Upload   │                                       │   │
│  │  • Status   │ ## Response                          │   │
│  │  • Results  │                                       │   │
│  │             │ ```json                              │   │
│  │ Webhooks    │ {                                    │   │
│  │             │   "job_id": "job_abc123",            │   │
│  │ Errors      │   "status": "processing"             │   │
│  │             │ }                                    │   │
│  │             │ ```                                  │   │
│  └─────────────┴───────────────────────────────────────┘   │
│                                                             │
│  [Python] [JavaScript] [cURL] [Go]     [Try in Playground] │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Navigate API sections
- View code examples in multiple languages
- Copy code snippets
- Try API in playground

---

### Screen 3: API Playground
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  API Playground                                             │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │ Request             │ Response                      │   │
│  ├─────────────────────┼───────────────────────────────┤   │
│  │                     │                               │   │
│  │ Endpoint:           │ Status: 200 OK               │   │
│  │ [POST ▼] /api/v1/ocr│ Time: 2.3s                   │   │
│  │                     │                               │   │
│  │ Headers:            │ ┌───────────────────────────┐│   │
│  │ Authorization:      │ │ {                         ││   │
│  │ [Bearer sk_live...] │ │   "job_id": "job_abc123", ││   │
│  │                     │ │   "status": "completed",  ││   │
│  │ Body:               │ │   "results": [            ││   │
│  │ ☑️ Form Data        │ │     {                     ││   │
│  │                     │ │       "text": "INVOICE",  ││   │
│  │ file: [Choose File] │ │       "confidence": 0.98, ││   │
│  │ 📎 invoice.jpg      │ │       "bbox": [[10,10],   ││   │
│  │                     │ │               [100,10],   ││   │
│  │ language: [auto___] │ │               [100,30],   ││   │
│  │                     │ │               [10,30]]    ││   │
│  │ preprocessing:      │ │     },                    ││   │
│  │ [x] true            │ │     ...                   ││   │
│  │                     │ │   ],                      ││   │
│  │                     │ │   "full_text": "INVOICE\n"││   │
│  │                     │ │ }                         ││   │
│  │                     │ └───────────────────────────┘│   │
│  │                     │                               │   │
│  │ [  Send Request  ]  │ [Copy Response] [Save Example]│   │
│  │                     │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  Generated Code: [cURL ▼]                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ curl -X POST https://api.ocr.com/v1/ocr \           │   │
│  │   -H "Authorization: Bearer sk_live_abc123" \       │   │
│  │   -F "file=@invoice.jpg" \                          │   │
│  │   -F "language=auto" -F "preprocessing=true"        │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Select HTTP method and endpoint
- Add headers
- Upload test files
- Set parameters
- Send request
- View response
- Copy generated code

---

### Screen 4: SDK Installation
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  SDK Installation                                           │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ [Python] [JavaScript] [Node.js] [Go] [Java] [PHP]  │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ## Python SDK                                              │
│                                                             │
│  ### Installation                                           │
│  ```bash                                                    │
│  pip install ocr-service-sdk                                │
│  ```                                                        │
│                                                             │
│  ### Quick Start                                            │
│  ```python                                                  │
│  from ocr_service import OCRClient                         │
│                                                             │
│  client = OCRClient(api_key="sk_live_abc123")              │
│                                                             │
│  # Basic OCR                                                │
│  result = client.ocr.process(                              │
│      file="invoice.jpg",                                   │
│      language="auto"                                        │
│  )                                                          │
│  print(result.full_text)                                   │
│                                                             │
│  # With field extraction                                    │
│  invoice = client.extract.invoice(file="invoice.jpg")      │
│  print(f"Total: {invoice.total_amount}")                   │
│                                                             │
│  # Async processing                                         │
│  job = client.ocr.process_async(file="large_doc.pdf")     │
│  result = job.wait_for_completion()                        │
│  ```                                                        │
│                                                             │
│  [View Full Documentation] [GitHub Repository]             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Select programming language
- Copy installation command
- Copy code examples
- Access full documentation
- Visit GitHub repo

---

### Screen 5: Usage & Billing
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Usage & Billing                                            │
│                                                             │
│  Current Plan: Professional                    [Upgrade]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ This Month (January 2024)                          │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │                                                     │   │
│  │ API Requests:                                       │   │
│  │ ┌────────────────────────────────────────────┐    │   │
│  │ │ ██████████████████████░░░░░░░ 6,500/10,000 │    │   │
│  │ └────────────────────────────────────────────┘    │   │
│  │                                                     │   │
│  │ Pages Processed:                                    │   │
│  │ ┌────────────────────────────────────────────┐    │   │
│  │ │ ████████████████░░░░░░░░░░░░░ 15,200/30,000│    │   │
│  │ └────────────────────────────────────────────┘    │   │
│  │                                                     │   │
│  │ Translation Characters:                             │   │
│  │ ┌────────────────────────────────────────────┐    │   │
│  │ │ ████████░░░░░░░░░░░░░░░░░░░░ 250K/1M       │    │   │
│  │ └────────────────────────────────────────────┘    │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Usage by Endpoint:                                         │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Endpoint       │ Requests │ Avg Latency │ Errors   │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ POST /ocr      │ 4,200    │ 2.1s        │ 12 (0.3%)│   │
│  │ POST /extract  │ 1,500    │ 3.2s        │ 5 (0.3%) │   │
│  │ POST /translate│ 800      │ 1.5s        │ 2 (0.2%) │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [Download Usage Report] [Set Usage Alerts]                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View current plan
- Monitor usage quotas
- See usage by endpoint
- Download usage report
- Set usage alerts
- Upgrade plan

---

### Screen 6: Webhook Configuration
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Webhook Configuration                                      │
│                                                             │
│  Receive real-time notifications when OCR jobs complete.   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Webhook URL:                                        │   │
│  │ [https://your-app.com/webhooks/ocr______________]  │   │
│  │                                                     │   │
│  │ Secret Key (for signature verification):            │   │
│  │ [whsec_abc123...] [Regenerate]                     │   │
│  │                                                     │   │
│  │ Events to receive:                                  │   │
│  │ ☑️ ocr.completed                                    │   │
│  │ ☑️ ocr.failed                                       │   │
│  │ ☑️ batch.completed                                  │   │
│  │ ☐ batch.progress (every 10%)                       │   │
│  │ ☑️ extract.completed                               │   │
│  │ ☐ translate.completed                              │   │
│  │                                                     │   │
│  │ [Test Webhook] [Save Configuration]                │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Recent Webhook Deliveries:                                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Time     │ Event          │ Status │ Response     │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 14:32:18 │ ocr.completed  │ 200 ✓  │ 0.2s        │   │
│  │ 14:31:55 │ ocr.completed  │ 200 ✓  │ 0.3s        │   │
│  │ 14:30:22 │ ocr.failed     │ 200 ✓  │ 0.1s        │   │
│  │ 14:28:10 │ ocr.completed  │ 500 ✗  │ Timeout     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Webhook Payload Example:                                   │
│  ```json                                                    │
│  {                                                          │
│    "event": "ocr.completed",                               │
│    "job_id": "job_abc123",                                 │
│    "timestamp": "2024-01-15T14:32:18Z",                    │
│    "data": { "status": "completed", "confidence": 0.96 }   │
│  }                                                          │
│  ```                                                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Configure webhook URL
- Manage secret key
- Select events to receive
- Test webhook
- View delivery history

---

### Screen 7: Error Handling Guide
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 API    📊 Usage    ⚙️ Settings          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Error Handling Guide                                       │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ HTTP Status Codes                                   │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ Code │ Meaning           │ Action                  │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 200  │ Success           │ Process response        │   │
│  │ 202  │ Accepted          │ Poll for result         │   │
│  │ 400  │ Bad Request       │ Check parameters        │   │
│  │ 401  │ Unauthorized      │ Check API key           │   │
│  │ 403  │ Forbidden         │ Check permissions       │   │
│  │ 404  │ Not Found         │ Check job_id            │   │
│  │ 413  │ File Too Large    │ Reduce file size        │   │
│  │ 429  │ Rate Limited      │ Wait and retry          │   │
│  │ 500  │ Server Error      │ Retry with backoff      │   │
│  │ 503  │ Service Unavail.  │ Retry later             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Error Response Format:                                     │
│  ```json                                                    │
│  {                                                          │
│    "error": {                                              │
│      "code": "INVALID_FILE_TYPE",                          │
│      "message": "File type not supported",                 │
│      "details": {                                          │
│        "received": "image/gif",                            │
│        "supported": ["image/jpeg", "image/png", "pdf"]     │
│      }                                                      │
│    }                                                        │
│  }                                                          │
│  ```                                                        │
│                                                             │
│  Rate Limiting:                                             │
│  • Free tier: 100 requests/minute                          │
│  • Professional: 500 requests/minute                       │
│  • Enterprise: Custom limits                               │
│                                                             │
│  Retry Strategy (recommended):                              │
│  ```python                                                  │
│  import time                                                │
│  from ocr_service import OCRClient, RateLimitError         │
│                                                             │
│  def process_with_retry(file, max_retries=3):              │
│      for attempt in range(max_retries):                    │
│          try:                                               │
│              return client.ocr.process(file=file)          │
│          except RateLimitError:                            │
│              wait = 2 ** attempt  # Exponential backoff    │
│              time.sleep(wait)                               │
│      raise Exception("Max retries exceeded")               │
│  ```                                                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Learn error codes
- Understand rate limiting
- Copy retry code examples

---

## API Reference Summary

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ocr` | POST | Basic OCR processing |
| `/api/v1/ocr/status/{job_id}` | GET | Check job status |
| `/api/v1/ocr/result/{job_id}` | GET | Get OCR result |
| `/api/v1/extract` | POST | OCR with field extraction |
| `/api/v1/layout` | POST | OCR with layout analysis |
| `/api/v1/translate` | POST | OCR with translation |
| `/api/v1/batch` | POST | Batch processing |

### Authentication
```
Authorization: Bearer sk_live_your_api_key
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| API availability | > 99.9% |
| Average latency | < 3 seconds |
| Documentation completeness | 100% endpoints |

## Edge Cases

1. **Invalid API key** → Return 401 with clear message
2. **Rate limit exceeded** → Return 429 with Retry-After header
3. **Large file upload** → Support chunked upload, progress callback
4. **Webhook delivery failure** → Retry with exponential backoff

## Related Journeys

- [01-basic-ocr.md](./01-basic-ocr.md) - UI-based OCR
- [06-batch-processing.md](./06-batch-processing.md) - Batch via API
