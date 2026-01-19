# Architecture Document
## PaddleOCR Document Processing System

### 1. System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Input Layer                               │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐            │
│  │ Images  │  │  PDFs   │  │  API    │  │  Web UI │            │
│  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘            │
└───────┼────────────┼────────────┼────────────┼──────────────────┘
        │            │            │            │
        ▼            ▼            ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Processing Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Preprocessor │──│  PaddleOCR   │──│ Postprocessor│          │
│  │ (OpenCV)     │  │  Engine      │  │ (Format)     │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Output Layer                                │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐            │
│  │  JSON   │  │   TXT   │  │ Annotated│  │  API    │            │
│  │ Output  │  │ Output  │  │  Images  │  │Response │            │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

### 2. Component Details

#### 2.1 Input Layer
| Component | Technology | Purpose |
|-----------|-----------|---------|
| File Scanner | Python os.walk | Recursive directory scanning |
| Image Loader | OpenCV/PIL | Load various image formats |
| API Gateway | FastAPI (future) | REST API endpoint |
| Web Interface | Streamlit (future) | User upload interface |

#### 2.2 Processing Layer

**Preprocessor:**
```python
# Image preprocessing pipeline
1. Load image (cv2.imread)
2. Color conversion (BGR to RGB)
3. Resize if needed
4. Noise reduction (optional)
5. Contrast enhancement (optional)
```

**PaddleOCR Engine:**
```python
# OCR Pipeline (PP-OCRv5)
1. Text Detection (PP-OCRv5_server_det)
2. Text Line Orientation (PP-LCNet_x1_0_textline_ori)
3. Text Recognition (en_PP-OCRv5_mobile_rec)
```

**Postprocessor:**
```python
# Output formatting
1. Extract rec_texts, rec_scores, dt_polys
2. Filter by confidence threshold
3. Format to JSON/TXT
4. Generate annotated images
```

#### 2.3 Output Layer
| Format | Contents | Use Case |
|--------|----------|----------|
| TXT | text\tscore per line | Simple integration |
| JSON | Structured with boxes | API responses |
| Annotated Image | Boxes + text overlay | Visual verification |

### 3. Data Flow

```
Image File
    │
    ▼
┌─────────────────┐
│ cv2.imread()    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ocr.predict()   │
│ - detection     │
│ - recognition   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Extract Results │
│ - rec_texts     │
│ - rec_scores    │
│ - dt_polys      │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌───────┐ ┌───────┐
│  TXT  │ │ Image │
│ File  │ │Annotate│
└───────┘ └───────┘
```

### 4. Directory Structure

```
24_PaddleOCR/
├── test/
│   ├── run_ocr.py           # Main entry point
│   ├── input/
│   │   ├── invoices/        # Invoice images
│   │   └── id_cards/        # ID card images
│   └── output/
│       └── YYYYMMDD_HHMMSS/ # Timestamped results
│           ├── invoices/
│           │   ├── ocr_*.jpg
│           │   └── *.txt
│           └── id_cards/
│               ├── ocr_*.jpg
│               └── *.txt
├── src/                     # Future: modular code
│   ├── __init__.py
│   ├── ocr_engine.py
│   ├── preprocessor.py
│   └── postprocessor.py
├── api/                     # Future: REST API
│   ├── main.py
│   └── routes/
└── tests/                   # Unit tests
    └── test_ocr.py
```

### 5. API Design (Future)

```python
# POST /api/v1/ocr
Request:
{
    "image": "base64_encoded_string",
    "language": "en",
    "output_format": "json"
}

Response:
{
    "status": "success",
    "results": [
        {
            "text": "extracted text",
            "confidence": 0.95,
            "bbox": [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        }
    ],
    "processing_time_ms": 1234
}
```

### 6. Technology Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| OCR Engine | PaddleOCR | Best accuracy for Asian languages |
| API Framework | FastAPI | Async, fast, auto-docs |
| Image Processing | OpenCV | Industry standard, fast |
| Config Management | YAML | Human readable |

### 7. Scalability Considerations

**Current (MVP):**
- Single-threaded processing
- Local file system storage
- CPU inference

**Future:**
- Multiprocessing for batch jobs
- S3/MinIO for cloud storage
- GPU inference with CUDA
- Kubernetes for horizontal scaling

### 8. Security

- No external API calls during inference
- Models cached locally
- Input validation for file types
- Sanitize filenames
