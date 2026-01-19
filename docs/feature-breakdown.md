# OCR Service - Feature Breakdown

## Tổng quan Vision

Xây dựng một OCR Service hoàn chỉnh với các tính năng nâng cao:
1. **Core OCR** - Nhận dạng văn bản cơ bản
2. **Result Editor** - Chỉnh sửa kết quả OCR
3. **Format Detection** - Phát hiện và chuẩn hóa format đầu ra
4. **Layout Preservation** - Giữ nguyên bố cục tài liệu
5. **OCR + Translation** - OCR kết hợp dịch thuật

---

## 🎯 Epic 1: Core OCR Service

### STORY-101: OCR Engine Wrapper
**Mô tả:** Tạo wrapper class cho PaddleOCR engine
**Story Points:** 3

**Scope:**
- Class `OCREngine` với các method: `predict()`, `batch_predict()`
- Support multiple languages (en, vi, ch, ja, ko)
- Configurable confidence threshold
- Async processing support

**Files:**
- `src/ocr/engine.py`
- `src/ocr/__init__.py`
- `tests/test_engine.py`

---

### STORY-102: Image Preprocessor
**Mô tả:** Pipeline tiền xử lý ảnh trước OCR
**Story Points:** 5

**Scope:**
- Deskew (chỉnh nghiêng)
- Denoise (khử nhiễu)
- Contrast enhancement
- Binarization
- Auto-rotate

**Files:**
- `src/preprocessing/image_processor.py`
- `src/preprocessing/filters.py`
- `tests/test_preprocessing.py`

---

### STORY-103: REST API Endpoints
**Mô tả:** FastAPI endpoints cho OCR service
**Story Points:** 5

**Scope:**
- `POST /api/v1/ocr` - Single image OCR
- `POST /api/v1/ocr/batch` - Batch processing
- `GET /api/v1/ocr/status/{job_id}` - Job status
- `GET /api/v1/ocr/result/{job_id}` - Get result
- Authentication với API key

**Files:**
- `src/api/main.py`
- `src/api/routes/ocr.py`
- `src/api/models/request.py`
- `src/api/models/response.py`

---

## 🎯 Epic 2: Result Editor (Chỉnh sửa kết quả)

### STORY-201: OCR Result Data Model
**Mô tả:** Data model cho kết quả OCR có thể edit
**Story Points:** 3

**Scope:**
```python
class OCRResult:
    id: str
    original_text: str
    edited_text: str | None
    confidence: float
    bbox: List[Point]
    is_verified: bool
    edited_by: str | None
    edited_at: datetime | None
```

**Files:**
- `src/models/ocr_result.py`
- `src/models/document.py`

---

### STORY-202: Edit API Endpoints
**Mô tả:** API để chỉnh sửa kết quả OCR
**Story Points:** 5

**Scope:**
- `PUT /api/v1/result/{id}/text` - Sửa text
- `PUT /api/v1/result/{id}/bbox` - Sửa bounding box
- `POST /api/v1/result/{id}/verify` - Đánh dấu đã xác nhận
- `GET /api/v1/result/{id}/history` - Lịch sử chỉnh sửa
- `POST /api/v1/result/{id}/revert` - Hoàn tác

**Files:**
- `src/api/routes/editor.py`
- `src/services/edit_service.py`
- `src/models/edit_history.py`

---

### STORY-203: Web Editor UI
**Mô tả:** Giao diện web để chỉnh sửa kết quả OCR
**Story Points:** 8

**Scope:**
- Hiển thị ảnh gốc với bounding boxes
- Click vào box để edit text
- Drag để điều chỉnh bbox
- Keyboard shortcuts (Tab, Enter, Esc)
- Zoom in/out
- Side-by-side view (ảnh | text)

**Files:**
- `web/src/components/Editor/`
- `web/src/components/BoundingBox/`
- `web/src/hooks/useEditor.ts`

---

### STORY-204: Suggestion & Auto-correct
**Mô tả:** Gợi ý sửa lỗi tự động
**Story Points:** 5

**Scope:**
- Spell check integration
- Common OCR error patterns (0↔O, 1↔l)
- Domain-specific dictionary
- Learn from user corrections

**Files:**
- `src/services/suggestion_service.py`
- `src/nlp/spell_checker.py`
- `data/dictionaries/`

---

## 🎯 Epic 3: Format Detection & Standardization

### STORY-301: Document Type Classifier
**Mô tả:** Phân loại loại tài liệu
**Story Points:** 5

**Scope:**
- Classify: Invoice, Receipt, ID Card, Contract, Form, Table, Free-text
- Confidence score cho classification
- Custom training support

**Files:**
- `src/classification/document_classifier.py`
- `src/classification/models/`
- `data/training/document_types/`

---

### STORY-302: Field Extractor
**Mô tả:** Trích xuất các trường theo loại tài liệu
**Story Points:** 8

**Scope:**
```python
# Invoice fields
class InvoiceFields:
    invoice_number: str
    date: datetime
    vendor_name: str
    total_amount: Decimal
    tax_amount: Decimal
    line_items: List[LineItem]

# ID Card fields
class IDCardFields:
    full_name: str
    id_number: str
    date_of_birth: date
    address: str
    issue_date: date
```

**Files:**
- `src/extraction/field_extractor.py`
- `src/extraction/templates/invoice.py`
- `src/extraction/templates/id_card.py`
- `src/extraction/templates/receipt.py`

---

### STORY-303: Output Format Standardizer
**Mô tả:** Chuẩn hóa output theo các format khác nhau
**Story Points:** 5

**Scope:**
- JSON structured output
- CSV export
- XML/ALTO format
- PDF searchable
- Excel export
- Custom template support

**Files:**
- `src/export/json_exporter.py`
- `src/export/csv_exporter.py`
- `src/export/pdf_exporter.py`
- `src/export/template_engine.py`

---

### STORY-304: Validation Rules Engine
**Mô tả:** Validate dữ liệu trích xuất
**Story Points:** 5

**Scope:**
- Date format validation
- Number/currency format
- ID number checksum (CCCD, CMND)
- Email/phone validation
- Custom regex rules

**Files:**
- `src/validation/rules_engine.py`
- `src/validation/validators/`
- `config/validation_rules.yaml`

---

## 🎯 Epic 4: Layout Preservation OCR

### STORY-401: Layout Analysis
**Mô tả:** Phân tích bố cục tài liệu
**Story Points:** 8

**Scope:**
- Detect: paragraphs, columns, tables, headers, footers
- Reading order detection
- Zone classification
- Hierarchical structure

**Files:**
- `src/layout/analyzer.py`
- `src/layout/zone_classifier.py`
- `src/layout/reading_order.py`

---

### STORY-402: Table Structure Recognition
**Mô tả:** Nhận dạng cấu trúc bảng
**Story Points:** 8

**Scope:**
- Detect table boundaries
- Row/column detection
- Cell merging detection
- Header row identification
- Export to DataFrame/Excel

**Files:**
- `src/layout/table_detector.py`
- `src/layout/table_structure.py`
- `src/export/table_exporter.py`

---

### STORY-403: Document Reconstruction
**Mô tả:** Tái tạo tài liệu với layout gốc
**Story Points:** 8

**Scope:**
- Preserve spacing and alignment
- Font size approximation
- Generate editable Word/PDF
- HTML output with CSS positioning

**Files:**
- `src/reconstruction/document_builder.py`
- `src/reconstruction/word_exporter.py`
- `src/reconstruction/html_exporter.py`

---

### STORY-404: Multi-column Handler
**Mô tả:** Xử lý tài liệu nhiều cột
**Story Points:** 5

**Scope:**
- Detect number of columns
- Correct reading order
- Handle mixed layouts (1-col + 2-col)

**Files:**
- `src/layout/column_detector.py`
- `src/layout/multi_column_merger.py`

---

## 🎯 Epic 5: OCR + Translation

### STORY-501: Language Detection
**Mô tả:** Tự động phát hiện ngôn ngữ
**Story Points:** 3

**Scope:**
- Detect language from OCR result
- Support mixed language documents
- Confidence score

**Files:**
- `src/translation/language_detector.py`

---

### STORY-502: Translation Integration
**Mô tả:** Tích hợp dịch thuật
**Story Points:** 5

**Scope:**
- Google Translate API integration
- DeepL API integration
- Local model option (NLLB, mBART)
- Batch translation
- Cache translated results

**Files:**
- `src/translation/translator.py`
- `src/translation/providers/google.py`
- `src/translation/providers/deepl.py`
- `src/translation/providers/local.py`

---

### STORY-503: Bilingual Output
**Mô tả:** Output song ngữ
**Story Points:** 5

**Scope:**
- Side-by-side original + translated
- Inline translation (hover/tooltip)
- Preserve layout with translation
- Export bilingual PDF/Word

**Files:**
- `src/export/bilingual_exporter.py`
- `web/src/components/BilingualView/`

---

### STORY-504: Translation Memory
**Mô tả:** Bộ nhớ dịch thuật
**Story Points:** 5

**Scope:**
- Store translated segments
- Fuzzy matching for similar text
- Domain-specific glossary
- Export/import TM (TMX format)

**Files:**
- `src/translation/translation_memory.py`
- `src/translation/glossary.py`
- `data/translation_memory/`

---

## 📊 Summary by Epic

| Epic | Stories | Total Points |
|------|---------|--------------|
| Epic 1: Core OCR | 3 | 13 |
| Epic 2: Result Editor | 4 | 21 |
| Epic 3: Format Detection | 4 | 23 |
| Epic 4: Layout Preservation | 4 | 29 |
| Epic 5: OCR + Translation | 4 | 18 |
| **Total** | **19 stories** | **104 points** |

---

## 🚀 Recommended Implementation Order

### Phase 1: Foundation (Sprint 1-2)
1. STORY-101: OCR Engine Wrapper
2. STORY-102: Image Preprocessor
3. STORY-103: REST API Endpoints
4. STORY-201: OCR Result Data Model

### Phase 2: Editor MVP (Sprint 3-4)
5. STORY-202: Edit API Endpoints
6. STORY-203: Web Editor UI
7. STORY-204: Suggestion & Auto-correct

### Phase 3: Format Detection (Sprint 5-6)
8. STORY-301: Document Type Classifier
9. STORY-302: Field Extractor
10. STORY-303: Output Format Standardizer
11. STORY-304: Validation Rules Engine

### Phase 4: Layout (Sprint 7-8)
12. STORY-401: Layout Analysis
13. STORY-402: Table Structure Recognition
14. STORY-403: Document Reconstruction
15. STORY-404: Multi-column Handler

### Phase 5: Translation (Sprint 9-10)
16. STORY-501: Language Detection
17. STORY-502: Translation Integration
18. STORY-503: Bilingual Output
19. STORY-504: Translation Memory

---

## 🏗️ Proposed Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Web UI (React)                          │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐              │
│  │ Upload  │ │ Editor  │ │ Viewer  │ │ Export  │              │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │ OCR API  │ │ Edit API │ │Export API│ │Trans API │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Service Layer                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │OCR Engine│ │LayoutAna│ │FieldExtr │ │Translator│          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Storage Layer                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │PostgreSQL│ │  Redis   │ │  MinIO   │ │  Elastic │          │
│  │(metadata)│ │ (cache)  │ │ (files)  │ │ (search) │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
```
