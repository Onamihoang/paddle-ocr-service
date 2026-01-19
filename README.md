# PaddleOCR Service

A comprehensive OCR service built with PaddleOCR 3.3+, FastAPI, and modern Python async patterns. This service provides document processing capabilities including OCR, layout analysis, document classification, translation, and export to multiple formats.

## Features

- **Core OCR**: Text extraction using PaddleOCR 3.3+ with support for multiple languages
- **Document Classification**: Automatic detection of document types (invoice, receipt, ID card, contract, form, table)
- **Layout Analysis**: Zone detection, reading order, column detection, and table structure recognition
- **Text Editing**: Edit OCR results with full history tracking and undo/redo support
- **Translation**: Multi-provider translation with caching (Google, DeepL, local models)
- **Batch Processing**: Async batch processing with progress tracking
- **Export**: JSON, CSV, PDF, Word, HTML, and bilingual export formats
- **REST API**: Full-featured FastAPI backend with OpenAPI documentation

## Project Structure

```
24_PaddleOCR/
├── src/
│   ├── api/                    # FastAPI application
│   │   ├── main.py            # App entry point
│   │   ├── routes/            # API endpoints
│   │   │   ├── ocr.py         # OCR & batch processing
│   │   │   └── editor.py      # Edit & verification
│   │   └── models/            # Pydantic request/response models
│   │
│   ├── ocr/                    # Core OCR engine
│   │   └── engine.py          # PaddleOCR wrapper
│   │
│   ├── preprocessing/          # Image preprocessing
│   │   └── image_processor.py # Deskew, denoise, enhance
│   │
│   ├── classification/         # Document classification
│   │   └── document_classifier.py
│   │
│   ├── layout/                 # Layout analysis
│   │   ├── analyzer.py        # Main layout analyzer
│   │   ├── zone_classifier.py # Zone type detection
│   │   ├── reading_order.py   # Reading order detection
│   │   └── table_detector.py  # Table structure detection
│   │
│   ├── translation/            # Translation service
│   │   ├── translator.py      # Main translator with caching
│   │   ├── language_detector.py
│   │   └── providers/         # Google, DeepL, local
│   │
│   ├── services/               # Business logic services
│   │   ├── edit_service.py    # Edit history management
│   │   └── suggestion_service.py # Auto-correction suggestions
│   │
│   ├── export/                 # Export formats
│   │   ├── json_exporter.py
│   │   ├── csv_exporter.py
│   │   ├── pdf_exporter.py
│   │   ├── word_exporter.py
│   │   ├── html_exporter.py
│   │   ├── table_exporter.py
│   │   └── bilingual_exporter.py
│   │
│   └── models/                 # Data models
│       ├── ocr_result.py      # OCRResult, BoundingBox
│       ├── document.py        # Document, Page, DocumentType
│       ├── edit_history.py    # EditHistory, EditAction
│       ├── layout.py          # LayoutElement, LayoutType
│       └── table.py           # TableStructure, TableCell
│
├── tests/                      # Test suite (282 tests)
│   ├── test_engine.py         # OCR engine tests
│   ├── test_api.py            # API endpoint tests
│   ├── test_preprocessing.py  # Preprocessing tests
│   ├── test_models_services.py
│   ├── test_edit_service.py   # Edit service tests
│   ├── test_layout.py         # Layout analysis tests
│   ├── test_classification.py # Document classification tests
│   ├── test_translation.py    # Translation tests
│   ├── test_batch_processing.py
│   ├── test_suggestion_service.py
│   └── test_exporters.py      # Export tests
│
└── test/input/invoices/        # Sample test images
```

## Installation

### Prerequisites

- Python 3.10+
- Conda (recommended for PaddlePaddle)

### Setup

```bash
# Create conda environment
conda create -n paddle_env python=3.10
conda activate paddle_env

# Install PaddlePaddle (CPU version)
pip install paddlepaddle==3.3.0

# Install PaddleOCR
pip install paddleocr==3.3.2

# Install other dependencies
pip install fastapi uvicorn python-multipart httpx
pip install reportlab python-docx openpyxl  # For exports
pip install langdetect  # For language detection
pip install pytest pytest-asyncio  # For testing
```

## Usage

### Start the API Server

```bash
cd 24_PaddleOCR
PYTHONPATH=. uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### API Documentation

Once running, access the interactive API docs at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Example API Calls

#### Single Image OCR
```bash
curl -X POST "http://localhost:8000/api/v1/ocr" \
  -H "Content-Type: application/json" \
  -d '{
    "image": "data:image/png;base64,iVBORw0KGgo...",
    "language": "en",
    "preprocessing": ["deskew", "denoise"]
  }'
```

#### Batch OCR (Async)
```bash
curl -X POST "http://localhost:8000/api/v1/ocr/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["image1_base64...", "image2_base64..."],
    "language": "en",
    "async_processing": true
  }'
```

#### Check Job Status
```bash
curl "http://localhost:8000/api/v1/ocr/status/{job_id}"
```

### Python SDK Usage

```python
from src.ocr.engine import OCREngine
from src.classification.document_classifier import DocumentClassifier
from src.layout.analyzer import LayoutAnalyzer

# Initialize OCR engine
engine = OCREngine(lang='en')

# Process image
result = engine.predict('document.jpg')
print(f"Detected text: {result.texts}")
print(f"Confidence: {result.avg_confidence:.2%}")

# Classify document
classifier = DocumentClassifier()
doc_type, confidence = classifier.classify_from_text(result.full_text)
print(f"Document type: {doc_type.value} ({confidence:.2%})")

# Analyze layout
analyzer = LayoutAnalyzer()
layout = analyzer.analyze(image, result.items)
print(f"Detected {len(layout.zones)} zones, {layout.num_columns} columns")
```

## Running Tests

```bash
# Run all tests
PYTHONPATH=. pytest tests/ -v

# Run specific test file
PYTHONPATH=. pytest tests/test_engine.py -v

# Run with coverage
PYTHONPATH=. pytest tests/ --cov=src --cov-report=html
```

### Test Summary

| Module | Tests | Description |
|--------|-------|-------------|
| test_engine.py | 34 | OCR engine and PaddleOCR integration |
| test_api.py | 12 | FastAPI endpoints |
| test_preprocessing.py | 11 | Image preprocessing |
| test_models_services.py | 52 | Data models and services |
| test_edit_service.py | 24 | Edit history and versioning |
| test_layout.py | 37 | Layout analysis |
| test_classification.py | 22 | Document classification |
| test_translation.py | 41 | Translation and language detection |
| test_batch_processing.py | 17 | Batch processing API |
| test_suggestion_service.py | 24 | Auto-correction suggestions |
| test_exporters.py | 17 | Export formats |
| **Total** | **282** | |

## Supported Languages

| Code | Language |
|------|----------|
| en | English |
| ch | Chinese |
| ja | Japanese |
| ko | Korean |
| de | German |
| fr | French |
| es | Spanish |
| pt | Portuguese |
| ru | Russian |
| ar | Arabic |
| hi | Hindi |

## Document Types

- `invoice` - Invoices and bills
- `receipt` - Receipts and purchase records
- `id_card` - Identity documents
- `contract` - Contracts and agreements
- `form` - Forms and applications
- `table` - Tables and spreadsheets
- `free_text` - General text documents
- `unknown` - Unclassified documents

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Application                      │
├─────────────────────────────────────────────────────────────┤
│  /api/v1/ocr          │  /api/v1/ocr/batch  │  /api/v1/result │
│  Single OCR           │  Batch Processing   │  Edit & Verify  │
└───────────┬───────────┴─────────┬───────────┴────────┬───────┘
            │                     │                    │
┌───────────▼─────────────────────▼────────────────────▼───────┐
│                        Service Layer                          │
├─────────────┬─────────────┬─────────────┬───────────────────┤
│ OCREngine   │ Classifier  │ Translator  │ EditService       │
│ (PaddleOCR) │             │ (Cached)    │ (History)         │
└─────────────┴─────────────┴─────────────┴───────────────────┘
            │                     │
┌───────────▼─────────────────────▼───────────────────────────┐
│                      Data Models (Pydantic)                   │
├─────────────┬─────────────┬─────────────┬───────────────────┤
│ OCRResult   │ Document    │ LayoutZone  │ EditHistory       │
│ BoundingBox │ Page        │ TableRegion │ Suggestion        │
└─────────────┴─────────────┴─────────────┴───────────────────┘
```

## Configuration

Environment variables:
- `PADDLE_OCR_LANG`: Default OCR language (default: `en`)
- `REDIS_URL`: Redis URL for translation caching (optional)
- `LOG_LEVEL`: Logging level (default: `INFO`)

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Run tests: `PYTHONPATH=. pytest tests/ -v`
4. Submit a pull request
