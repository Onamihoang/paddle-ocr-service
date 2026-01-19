# Quick Reference Guide - Models and Services

## Import Statements

```python
# Models
from src.models import (
    Point, BoundingBox, OCRResult,
    DocumentType, Page, Document,
    EditAction, EditHistory, TextEdit, BoundingBoxEdit
)

# Services
from src.services import EditService, SuggestionService
```

## Common Operations

### 1. Create OCR Result

```python
bbox = BoundingBox(points=[
    Point(x=100, y=200),
    Point(x=400, y=200),
    Point(x=400, y=250),
    Point(x=100, y=250),
])

result = OCRResult(
    original_text="Invoice Total: $1,234.56",
    confidence=0.95,
    bbox=bbox
)
```

### 2. Create Document

```python
page = Page(
    page_number=1,
    width=1200,
    height=1600,
    ocr_results=[result]
)

document = Document(
    filename="invoice.pdf",
    document_type=DocumentType.INVOICE,
    pages=[page]
)
```

### 3. Edit Text

```python
service = EditService()
service.register_result(result)

updated = service.update_text(
    result_id=result.id,
    new_text="Invoice Total: $1,234.50",
    user="john.doe"
)
```

### 4. Get Suggestions

```python
suggestion_service = SuggestionService()
suggestions = suggestion_service.get_suggestions(result)

for sugg in suggestions:
    print(f"{sugg.suggested_text} ({sugg.confidence:.2%})")
```

### 5. Verify Result

```python
verified = service.verify(
    result_id=result.id,
    user="jane.smith"
)
```

### 6. Get Edit History

```python
history = service.get_history(result.id)
for entry in history:
    print(entry.get_change_summary())
```

### 7. Revert to Previous Version

```python
reverted = service.revert(
    result_id=result.id,
    version=0,
    user="admin"
)
```

## Model Properties

### OCRResult
- `current_text` - Current text (edited or original)
- `is_edited` - Whether result has been edited
- `needs_review` - True if low confidence and unverified

### Document
- `total_pages` - Number of pages
- `all_ocr_results` - Flattened list of all results
- `is_processed` - Whether processing is complete
- `average_confidence` - Document-wide average confidence

### Page
- `aspect_ratio` - Width/height ratio
- `total_text_length` - Sum of all text lengths
- `average_confidence` - Page-wide average confidence

## Validation Rules

### OCRResult
- Confidence: 0.0 to 1.0
- Language: Min 2 characters
- Edit fields: Must be consistent (edited_by and edited_at required with edited_text)

### BoundingBox
- Must have exactly 4 points
- Points cannot all be identical

### Page
- Page number: >= 1
- Dimensions: > 0
- DPI: 72 to 600
- Rotation: 0, 90, 180, or 270

### Document
- Filename: Min 1 character
- Processing status: pending, processing, completed, or failed

## Suggestion Rules

| Rule Name | Description | Auto-Apply | Confidence |
|-----------|-------------|------------|------------|
| whitespace_trim | Remove leading/trailing spaces | Yes | 95% |
| whitespace_normalization | Remove multiple spaces | Yes | 90% |
| currency_spacing | Fix space after currency symbol | Yes | 90% |
| letter_to_number | Fix letters in numbers (O→0, I→1) | No | 85% |
| currency_decimal | Fix missing decimal point | No | 80% |
| date_normalization | Normalize date separators | No | 85% |
| decimal_punctuation | Fix comma in decimals (→period) | No | 85% |
| number_letter_substitution | Fix numbers in words | No | 70% |
| case_normalization | Fix all-caps text | No | 70% |
| common_word_correction | Spell-check common words | No | 60% |

## File Paths

```
Project: /Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR

Models:
├── src/models/__init__.py
├── src/models/ocr_result.py
├── src/models/document.py
└── src/models/edit_history.py

Services:
├── src/services/__init__.py
├── src/services/edit_service.py
└── src/services/suggestion_service.py

Testing:
└── test_models_services.py
```

## Running Tests

```bash
cd /Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR
python test_models_services.py
```

## Common Patterns

### Pattern 1: Process OCR Results with Suggestions

```python
service = EditService()
suggestion_service = SuggestionService()

for result in ocr_results:
    # Register result
    service.register_result(result)

    # Get suggestions
    suggestions = suggestion_service.get_suggestions(result)

    # Auto-apply high-confidence suggestions
    corrected = suggestion_service.auto_correct(result, confidence_threshold=0.9)
    if corrected:
        service.update_text(result.id, corrected, "auto_correct")
```

### Pattern 2: Batch Processing with History

```python
service = EditService()

# Process multiple results
for result in results:
    service.register_result(result)

    # Make edits...
    service.update_text(result.id, new_text, user)

# Get statistics for all results
for result in results:
    stats = service.get_edit_statistics(result.id)
    print(f"Result {result.id}: {stats['total_edits']} edits")
```

### Pattern 3: Document Processing Pipeline

```python
# 1. Create document
document = Document(
    filename="invoice.pdf",
    document_type=DocumentType.INVOICE,
    pages=[]
)

# 2. Process each page
for page_num, image in enumerate(images, 1):
    # Run OCR (not shown)
    ocr_results = run_ocr(image)

    # Create page
    page = Page(
        page_number=page_num,
        width=image.width,
        height=image.height,
        ocr_results=ocr_results
    )
    document.pages.append(page)

# 3. Get low-confidence results
low_confidence = document.get_low_confidence_results(threshold=0.7)

# 4. Get suggestions for all
suggestion_service = SuggestionService()
suggestions = suggestion_service.get_suggestions_batch(
    low_confidence,
    min_confidence=0.6
)
```

## Troubleshooting

### Issue: "edited_by must be set when edited_text is provided"
**Solution**: When setting `edited_text`, you must also set `edited_by` and `edited_at`:

```python
result.edited_text = "New text"
result.edited_by = "user123"
result.edited_at = datetime.now()
```

Or use the EditService:

```python
service.update_text(result.id, "New text", "user123")
```

### Issue: "BoundingBox must have exactly 4 points"
**Solution**: Ensure you provide exactly 4 Point objects:

```python
bbox = BoundingBox(points=[
    Point(x=0, y=0),
    Point(x=100, y=0),
    Point(x=100, y=50),
    Point(x=0, y=50),
])
```

### Issue: "Rotation must be 0, 90, 180, or 270 degrees"
**Solution**: Only these rotation values are allowed:

```python
page = Page(
    page_number=1,
    width=1200,
    height=1600,
    rotation=90  # Must be 0, 90, 180, or 270
)
```
