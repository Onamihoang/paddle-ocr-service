# Format Detection Feature

The Format Detection feature provides document classification, field extraction, and validation capabilities for the PaddleOCR project.

## Overview

This MVP implementation includes:
- Document type classification using heuristics and keyword matching
- Structured field extraction for common document types
- Field validation with configurable rules
- Support for Vietnamese documents (invoices, receipts, ID cards)

## Supported Document Types

1. **Invoice** - Commercial invoices with line items
2. **Receipt** - Store receipts and transaction records
3. **ID Card** - Vietnamese ID cards (CCCD/CMND)
4. **Contract** - Legal contracts and agreements
5. **Form** - Application forms and questionnaires
6. **Table** - Tabular data and spreadsheets

## Architecture

### 1. Classification Module (`src/classification/`)

#### DocumentClassifier
Classifies documents using keyword matching and structural analysis.

```python
from src.classification import DocumentClassifier

classifier = DocumentClassifier()
doc_type, confidence = classifier.classify_from_ocr_results(ocr_results)
```

**Features:**
- Multi-language keyword matching (English, Vietnamese)
- Structural analysis (table detection, alignment checks)
- Confidence scoring
- Batch processing support

**Keywords:**
- Invoice: "invoice", "hóa đơn", "tax", "thuế", "total amount"
- Receipt: "receipt", "biên lai", "thank you", "cảm ơn"
- ID Card: "cccd", "cmnd", "identity card", "ngày sinh"
- Contract: "contract", "hợp đồng", "agreement", "signature"
- Form: "application", "đơn", "please fill", "section"
- Table: "quantity", "số lượng", "price", "đơn giá"

### 2. Extraction Module (`src/extraction/`)

#### FieldExtractor
Extracts structured fields from OCR results based on document type.

```python
from src.extraction import FieldExtractor
from src.models.document import DocumentType

extractor = FieldExtractor(DocumentType.INVOICE)
fields = extractor.extract_invoice(ocr_results)
```

**Supported Templates:**

#### Invoice Fields
```python
class InvoiceFields:
    invoice_number: Optional[str]
    date: Optional[datetime]
    vendor_name: Optional[str]
    customer_name: Optional[str]
    line_items: List[LineItem]
    subtotal: Optional[Decimal]
    tax_amount: Optional[Decimal]
    total_amount: Optional[Decimal]
```

#### ID Card Fields
```python
class IDCardFields:
    full_name: Optional[str]
    id_number: Optional[str]  # 9 or 12 digits
    date_of_birth: Optional[date]
    gender: Optional[str]
    nationality: Optional[str]
    address: Optional[str]
    issue_date: Optional[date]
    expiry_date: Optional[date]
```

#### Receipt Fields
```python
class ReceiptFields:
    store_name: Optional[str]
    receipt_number: Optional[str]
    date: Optional[datetime]
    items: List[ReceiptItem]
    total_amount: Optional[Decimal]
    payment_method: Optional[str]
```

### 3. Validation Module (`src/validation/`)

#### RulesEngine
Validates extracted fields against configurable rules.

```python
from src.validation import RulesEngine, ValidationRule

rules = [
    ValidationRule(
        field="invoice_number",
        rule_type="required",
        required=True
    ),
    ValidationRule(
        field="total_amount",
        rule_type="range",
        min_value=0
    )
]

engine = RulesEngine()
result = engine.validate(fields, rules)
```

**Validation Types:**

1. **Required** - Field must be present
2. **Regex** - Pattern matching
3. **Range** - Numeric range validation
4. **Format** - Specific format validation (date, email, phone)
5. **Checksum** - Checksum validation (ID numbers)

#### Validators

**DateValidator** - Validates date formats and ranges
```python
from src.validation.validators import DateValidator

validator = DateValidator()
is_valid, message = validator.validate_date_of_birth(dob)
```

**IDValidator** - Validates Vietnamese ID numbers (CCCD/CMND)
```python
from src.validation.validators import IDValidator

validator = IDValidator()
is_valid, message = validator.validate(id_number)

# Extract information
info = validator.extract_info(id_number)
# Returns: {
#   'id_type': 'CCCD',
#   'province_code': '001',
#   'is_valid': True
# }
```

## Configuration

Validation rules are defined in `config/validation_rules.yaml`:

```yaml
invoice:
  rules:
    - field: invoice_number
      rule_type: required
      required: true

    - field: total_amount
      rule_type: range
      min_value: 0
```

Load rules using RulesLoader:
```python
from src.validation import RulesLoader

loader = RulesLoader()
rules = loader.get_rules(DocumentType.INVOICE)
```

## Usage Examples

### Complete Workflow

```python
from src.classification import DocumentClassifier
from src.extraction import FieldExtractor
from src.validation import RulesEngine, RulesLoader
from src.models.ocr_result import OCRResult

# 1. Classify document
classifier = DocumentClassifier()
doc_type, confidence = classifier.classify_from_ocr_results(ocr_results)

# 2. Extract fields
extractor = FieldExtractor(doc_type)
fields = extractor.extract(ocr_results)

# 3. Validate fields
loader = RulesLoader()
rules = loader.get_rules(doc_type)
engine = RulesEngine()
validation_result = engine.validate(fields, rules)

if validation_result.is_valid:
    print("All validations passed!")
else:
    for error in validation_result.errors:
        print(f"Error in {error.field}: {error.message}")
```

### Invoice Processing

```python
# Create OCR results
ocr_results = [...]  # From OCR engine

# Classify
classifier = DocumentClassifier()
doc_type, conf = classifier.classify_from_ocr_results(ocr_results)

if doc_type == DocumentType.INVOICE:
    # Extract invoice fields
    extractor = FieldExtractor(DocumentType.INVOICE)
    invoice = extractor.extract_invoice(ocr_results)

    print(f"Invoice: {invoice.invoice_number}")
    print(f"Total: {invoice.total_amount} {invoice.currency}")
    print(f"Line Items: {len(invoice.line_items)}")
```

### ID Card Processing

```python
# Extract ID card fields
extractor = FieldExtractor(DocumentType.ID_CARD)
id_card = extractor.extract_id_card(ocr_results)

# Validate ID number
from src.validation.validators import IDValidator

validator = IDValidator()
is_valid, message = validator.validate(id_card.id_number)

if is_valid:
    # Get additional info
    info = validator.extract_info(id_card.id_number)
    print(f"Card Type: {info['id_type']}")
    print(f"Province: {info['province_code']}")
```

## Vietnamese ID Card (CCCD/CMND) Details

### CCCD Format (12 digits)
- Digit 1: Century code (0=1900s, 1=2000s)
- Digits 2-4: Province/city code
- Digits 5-6: Gender code
- Digits 7-11: Sequential number
- Digit 12: Checksum

### CMND Format (9 digits)
- Digits 1-3: Province code
- Digits 4-9: Sequential number

### Validation
The IDValidator includes checksum validation for CCCD numbers and format validation for both types.

## Performance Considerations

### Classification
- O(n) keyword matching where n = number of text blocks
- Structural analysis adds minimal overhead
- Typical processing time: <100ms for standard documents

### Extraction
- Pattern matching using compiled regex
- Date parsing with fallback strategies
- Typical processing time: <200ms

### Validation
- Rule evaluation is O(r*f) where r = rules, f = fields
- Checksum validation adds ~10ms
- Typical processing time: <50ms

## Error Handling

All components return structured results with error information:

```python
# Classification returns confidence score
doc_type, confidence = classifier.classify(...)
if confidence < 0.5:
    # Low confidence, manual review needed
    pass

# Extraction returns optional fields
invoice = extractor.extract_invoice(...)
if not invoice.is_valid():
    # Required fields missing
    pass

# Validation returns detailed errors
result = engine.validate(...)
for error in result.errors:
    print(f"{error.field}: {error.message}")
```

## Extending the System

### Adding New Document Types

1. Add to DocumentType enum:
```python
class DocumentType(str, Enum):
    NEW_TYPE = "new_type"
```

2. Create template in `src/extraction/templates/`:
```python
class NewTypeFields(BaseModel):
    field1: Optional[str]
    field2: Optional[int]
```

3. Add keywords to DocumentClassifier:
```python
NEW_TYPE_KEYWORDS = {'keyword1', 'keyword2'}
```

4. Implement extraction in FieldExtractor:
```python
def extract_new_type(self, results) -> NewTypeFields:
    # Extraction logic
    pass
```

5. Add validation rules to `config/validation_rules.yaml`

### Adding Custom Validators

```python
class CustomValidator:
    def validate(self, value: Any) -> Tuple[bool, str]:
        # Validation logic
        return is_valid, error_message
```

Register in RulesEngine:
```python
# In _validate_format or _validate_checksum
if rule.format_type == 'custom':
    validator = CustomValidator()
    is_valid, message = validator.validate(value)
```

## Testing

Run the example file:
```bash
python examples/format_detection_example.py
```

Expected output shows:
- Document classification results
- Extracted fields
- Validation results
- End-to-end workflow

## Future Enhancements

1. **ML-based Classification**
   - Replace heuristics with trained models
   - Use BERT or similar for better accuracy

2. **Advanced Table Extraction**
   - Better table structure detection
   - Column/row recognition
   - Multi-cell extraction

3. **Multi-page Support**
   - Handle documents spanning multiple pages
   - Maintain context across pages

4. **Custom Template Builder**
   - UI for creating custom templates
   - Template versioning
   - Template marketplace

5. **Confidence Thresholds**
   - Configurable confidence thresholds
   - Auto-routing to manual review

## File Structure

```
src/
├── classification/
│   ├── __init__.py
│   └── document_classifier.py
├── extraction/
│   ├── __init__.py
│   ├── field_extractor.py
│   └── templates/
│       ├── __init__.py
│       ├── invoice.py
│       ├── id_card.py
│       └── receipt.py
└── validation/
    ├── __init__.py
    ├── rules_engine.py
    ├── rules_loader.py
    └── validators/
        ├── __init__.py
        ├── date_validator.py
        └── id_validator.py

config/
└── validation_rules.yaml

examples/
└── format_detection_example.py
```

## Dependencies

```python
# Core
pydantic >= 2.0
python-dateutil >= 2.8

# Optional
numpy >= 1.24  # For structural analysis
pillow >= 10.0  # For image handling
pyyaml >= 6.0  # For config loading
```

## License

Part of the PaddleOCR project.
