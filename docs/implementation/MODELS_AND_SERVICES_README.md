# Data Models and Services Documentation

This document provides an overview of the data models and services implemented for the PaddleOCR project.

## Table of Contents

1. [Data Models](#data-models)
2. [Services](#services)
3. [Usage Examples](#usage-examples)
4. [Testing](#testing)

## Data Models

### 1. OCR Result Models (`src/models/ocr_result.py`)

#### Point
- Represents a 2D point with x and y coordinates
- Includes validation for non-negative coordinates
- Provides distance calculation between points

#### BoundingBox
- Defined by 4 points forming a polygon
- Supports arbitrary quadrilaterals (not just rectangles)
- Features:
  - Get axis-aligned bounding rectangle
  - Calculate center point
  - Calculate area using Shoelace formula
  - Point-in-polygon detection using ray casting

#### OCRResult
- Complete OCR result for a single text region
- **Key Fields:**
  - `id`: Unique identifier (auto-generated UUID)
  - `original_text`: Text as detected by OCR
  - `edited_text`: User-edited version (optional)
  - `confidence`: OCR confidence score (0.0 to 1.0)
  - `bbox`: Bounding box containing the text
  - `is_verified`: Verification status
  - `edited_by`: User who made edits
  - `edited_at`: Timestamp of last edit
  - `language`: Language code (ISO 639-1)

- **Validators:**
  - Confidence must be between 0.0 and 1.0
  - Edit fields must be consistent (edited_by and edited_at required if edited_text is set)
  - Language code validation

- **Properties:**
  - `current_text`: Returns edited text if available, otherwise original
  - `is_edited`: Check if result has been edited
  - `needs_review`: True if confidence < 0.7 and not verified

- **Methods:**
  - `calculate_edit_distance()`: Levenshtein distance between original and edited text

### 2. Document Models (`src/models/document.py`)

#### DocumentType (Enum)
- INVOICE
- RECEIPT
- ID_CARD
- CONTRACT
- FORM
- TABLE
- FREE_TEXT

#### Page
- Represents a single page in a document
- **Fields:**
  - Page number (1-indexed)
  - Image path
  - Dimensions (width, height)
  - OCR results list
  - DPI (72-600)
  - Rotation angle (0, 90, 180, 270)

- **Properties:**
  - `aspect_ratio`: Width/height ratio
  - `total_text_length`: Sum of all text lengths
  - `average_confidence`: Average OCR confidence

- **Methods:**
  - `get_verified_results()`: Get only verified results
  - `get_low_confidence_results(threshold)`: Get results below threshold

#### Document
- Container for one or more pages
- **Fields:**
  - Unique ID
  - Filename
  - Document type
  - Pages list
  - OCR results (flattened from all pages)
  - Extracted fields (structured data)
  - Classification confidence
  - Processing status
  - Metadata

- **Properties:**
  - `total_pages`: Number of pages
  - `all_ocr_results`: Flattened list from all pages
  - `is_processed`: Check if processing is complete
  - `average_confidence`: Document-wide average

- **Methods:**
  - `get_page(page_number)`: Get specific page
  - `get_verified_results()`: All verified results
  - `get_unverified_results()`: All unverified results
  - `get_low_confidence_results(threshold)`: Low confidence results
  - `get_edited_results()`: All edited results
  - `get_full_text(separator)`: Combined text from all results

### 3. Edit History Models (`src/models/edit_history.py`)

#### EditAction (Enum)
- TEXT_UPDATE: Update text content
- BBOX_UPDATE: Update bounding box
- VERIFY: Mark as verified
- UNVERIFY: Unverify result
- MERGE: Merge multiple results
- SPLIT: Split result
- DELETE: Delete result
- CREATE: Create new result
- REVERT: Revert to previous version

#### EditHistory
- Record of an edit action
- **Fields:**
  - Unique ID
  - Result ID being edited
  - Action type
  - Timestamp
  - Field name
  - Old and new values
  - User ID and username
  - Notes
  - Metadata
  - Version number
  - Revert status

- **Properties:**
  - `is_text_edit`: Check if text edit
  - `is_bbox_edit`: Check if bbox edit
  - `is_verification_action`: Check if verification action
  - `age_in_seconds`: Time since edit

- **Methods:**
  - `get_change_summary()`: Human-readable summary

#### TextEdit
- Specific model for text edits
- Includes edit distance and character changes
- Calculates change percentage

#### BoundingBoxEdit
- Specific model for bbox edits
- Includes movement distance
- Calculates area change and percentage

## Services

### 1. EditService (`src/services/edit_service.py`)

Manages OCR result edits with full history tracking and undo/redo functionality.

#### Key Methods:

**`register_result(result: OCRResult)`**
- Register an OCR result for tracking

**`update_text(result_id, new_text, user, notes=None) -> OCRResult`**
- Update text content
- Creates edit history entry
- Validates that new text is different
- Calculates edit distance

**`update_bbox(result_id, new_bbox, user, notes=None) -> OCRResult`**
- Update bounding box coordinates
- Tracks movement distance and area changes
- Creates edit history entry

**`verify(result_id, user, notes=None) -> OCRResult`**
- Mark result as verified
- Creates verification history entry
- Prevents duplicate verification

**`unverify(result_id, user, notes=None) -> OCRResult`**
- Mark result as unverified
- Creates history entry

**`revert(result_id, version, user, notes=None) -> OCRResult`**
- Revert to a previous version
- Supports reverting text, bbox, or verification status
- Creates revert history entry

**`get_history(result_id, limit=None, action_filter=None) -> List[EditHistory]`**
- Get edit history for a result
- Supports filtering by action type
- Returns sorted by timestamp (most recent first)

**`get_edit_statistics(result_id) -> Dict`**
- Get statistics about edits
- Returns:
  - Total edits
  - Breakdown by action type
  - Unique editors count
  - Last edited timestamp

### 2. SuggestionService (`src/services/suggestion_service.py`)

Provides intelligent auto-correction suggestions for OCR errors.

#### Features:

**Whitespace Fixes**
- Remove multiple spaces
- Trim leading/trailing whitespace

**Number/Letter Confusion**
- Detect and fix O/0, I/1, S/5, B/8 confusion
- Context-aware (letters in numbers vs numbers in words)

**Currency Fixes**
- Fix spacing after currency symbols
- Detect missing decimal points
- Handle malformed amounts

**Date Fixes**
- Normalize date separators
- Detect common date patterns

**Case Fixes**
- Detect all-caps text
- Suggest title case for labels

**Punctuation Fixes**
- Fix comma vs period in decimals
- Correct common punctuation errors

**Common Word Fixes**
- Dictionary-based spell checking
- Levenshtein distance matching

#### Key Methods:

**`get_suggestions(result, min_confidence=0.5) -> List[Suggestion]`**
- Get all suggestions for a result
- Filters by minimum confidence
- Returns sorted by confidence (highest first)

**`auto_correct(result, confidence_threshold=0.9) -> Optional[str]`**
- Automatically apply high-confidence corrections
- Only applies suggestions marked as auto_apply
- Returns corrected text or None

**`get_suggestions_batch(results, min_confidence=0.5) -> Dict`**
- Get suggestions for multiple results
- Returns dictionary mapping result IDs to suggestions

**`get_statistics(results) -> Dict`**
- Get statistics about suggestions
- Returns:
  - Total suggestions
  - Auto-applicable count
  - Average confidence
  - Breakdown by rule

## Usage Examples

### Creating OCR Results

```python
from src.models.ocr_result import Point, BoundingBox, OCRResult

# Create bounding box
bbox = BoundingBox(points=[
    Point(x=100, y=200),
    Point(x=400, y=200),
    Point(x=400, y=250),
    Point(x=100, y=250),
])

# Create OCR result
result = OCRResult(
    original_text="Invoice Total: $1,234.56",
    confidence=0.95,
    bbox=bbox,
    language="en"
)

print(f"Current text: {result.current_text}")
print(f"Needs review: {result.needs_review}")
```

### Creating Documents

```python
from src.models.document import Document, DocumentType, Page

# Create page with results
page = Page(
    page_number=1,
    width=1200,
    height=1600,
    ocr_results=[result]
)

# Create document
document = Document(
    filename="invoice_2024_001.pdf",
    document_type=DocumentType.INVOICE,
    pages=[page],
    extracted_fields={
        "invoice_number": "INV-2024-001",
        "total_amount": "1234.56"
    }
)

print(f"Total pages: {document.total_pages}")
print(f"Full text: {document.get_full_text()}")
```

### Using Edit Service

```python
from src.services.edit_service import EditService

service = EditService()

# Register result
service.register_result(result)

# Update text
updated = service.update_text(
    result_id=result.id,
    new_text="Invoice Total: $1,234.50",
    user="john.doe",
    notes="Corrected decimal value"
)

# Verify result
verified = service.verify(
    result_id=result.id,
    user="jane.smith"
)

# Get history
history = service.get_history(result.id)
for entry in history:
    print(f"{entry.action.value}: {entry.get_change_summary()}")

# Get statistics
stats = service.get_edit_statistics(result.id)
print(f"Total edits: {stats['total_edits']}")
```

### Using Suggestion Service

```python
from src.services.suggestion_service import SuggestionService

service = SuggestionService()

# Get suggestions
suggestions = service.get_suggestions(result, min_confidence=0.7)

for suggestion in suggestions:
    print(f"Original: {suggestion.original_text}")
    print(f"Suggested: {suggestion.suggested_text}")
    print(f"Confidence: {suggestion.confidence:.2%}")
    print(f"Reason: {suggestion.reason}")

# Auto-correct high-confidence issues
corrected = service.auto_correct(result, confidence_threshold=0.9)
if corrected:
    print(f"Auto-corrected to: {corrected}")
```

## Testing

Run the test script to verify all functionality:

```bash
cd /Users/hoangnguyen/Library/CloudStorage/OneDrive-Personal/002.Run_project/24_PaddleOCR
python test_models_services.py
```

The test script demonstrates:
1. OCR result creation and validation
2. Document and page management
3. Edit service operations (update, verify, revert)
4. Edit history tracking
5. Suggestion service with various OCR error types

## File Structure

```
src/
├── models/
│   ├── __init__.py              # Model exports
│   ├── ocr_result.py            # Point, BoundingBox, OCRResult
│   ├── document.py              # DocumentType, Page, Document
│   └── edit_history.py          # EditAction, EditHistory, TextEdit, BoundingBoxEdit
│
└── services/
    ├── __init__.py              # Service exports
    ├── edit_service.py          # EditService
    └── suggestion_service.py    # SuggestionService, Suggestion

test_models_services.py          # Comprehensive test script
```

## Key Features

1. **Type Safety**: Full type hints with Pydantic v2 validation
2. **Immutability**: Edit history tracks all changes
3. **Validation**: Comprehensive validators for all fields
4. **Extensibility**: Easy to add new document types, edit actions, and suggestion rules
5. **Performance**: Efficient algorithms (Levenshtein distance, ray casting, etc.)
6. **Production Ready**: Error handling, logging support, and comprehensive documentation

## Next Steps

1. Add database persistence layer
2. Implement API endpoints for edit operations
3. Add more sophisticated spell-checking
4. Implement machine learning-based suggestions
5. Add support for multi-language OCR results
6. Implement collaborative editing features
