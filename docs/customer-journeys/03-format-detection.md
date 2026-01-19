# Journey 03: Format Detection & Field Extraction

## Mô tả
Hệ thống tự động nhận dạng loại tài liệu và trích xuất các trường thông tin chuẩn hóa.

## Persona
**Data Entry Specialist** - Cần nhập dữ liệu từ nhiều loại tài liệu vào hệ thống

## User Goal
> "Tôi muốn hệ thống tự nhận dạng loại hóa đơn và trích xuất các trường quan trọng"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│ UPLOAD  │────▶│ DETECT  │────▶│ EXTRACT │────▶│ REVIEW  │
└─────────┘     │  TYPE   │     │ FIELDS  │     │ FIELDS  │
                └─────────┘     └─────────┘     └─────────┘
                    │               │               │
                    ▼               ▼               ▼
               ┌─────────┐     ┌─────────┐     ┌─────────┐
               │ MANUAL  │     │ CUSTOM  │     │ EXPORT  │
               │ SELECT  │     │ MAPPING │     │  JSON   │
               └─────────┘     └─────────┘     └─────────┘
```

---

## Screens

### Screen 1: Upload with Auto-Detection
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                    ┌─────────────────────┐                  │
│                    │                     │                  │
│                    │    📁 Drop files    │                  │
│                    │       here          │                  │
│                    │                     │                  │
│                    └─────────────────────┘                  │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Detection Mode:                                      │   │
│  │ ◉ Auto-detect document type                         │   │
│  │ ○ Manual: [Select type ▼]                           │   │
│  │                                                      │   │
│  │ Supported types:                                     │   │
│  │ • Invoice (Hóa đơn)                                 │   │
│  │ • Receipt (Biên lai)                                │   │
│  │ • ID Card (CMND/CCCD)                               │   │
│  │ • Business Card (Danh thiếp)                        │   │
│  │ • Contract (Hợp đồng)                               │   │
│  │ • Bank Statement (Sao kê ngân hàng)                 │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│                    [  START PROCESSING  ]                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Upload document
- Select auto-detect or manual type
- Start processing

**API Call:**
```
POST /api/v1/extract
Content-Type: multipart/form-data

{
  "file": <binary>,
  "auto_detect": true,
  "document_type": null
}
```

---

### Screen 2: Detection Result
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Document Analysis Complete                                 │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │                     │  Detected Type:               │   │
│  │    ┌───────────┐    │  ┌─────────────────────────┐ │   │
│  │    │ INVOICE   │    │  │ 📄 INVOICE              │ │   │
│  │    │ VAT       │    │  │    Confidence: 96%      │ │   │
│  │    │           │    │  └─────────────────────────┘ │   │
│  │    │ Seller:   │    │                               │   │
│  │    │ ABC Corp  │    │  Other possibilities:         │   │
│  │    │           │    │  • Receipt (12%)              │   │
│  │    │ Buyer:    │    │  • Contract (3%)              │   │
│  │    │ XYZ Ltd   │    │                               │   │
│  │    │           │    │  ─────────────────────────── │   │
│  │    │ Total:    │    │                               │   │
│  │    │ 5,000,000 │    │  [✓ Correct] [Change Type ▼] │   │
│  │    └───────────┘    │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│                    [  EXTRACT FIELDS  ]                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Confirm detected type
- Change to different type
- Proceed to field extraction

**API Call:**
```
GET /api/v1/extract/{job_id}/detection

Response:
{
  "document_type": "invoice",
  "confidence": 0.96,
  "alternatives": [
    {"type": "receipt", "confidence": 0.12},
    {"type": "contract", "confidence": 0.03}
  ]
}
```

---

### Screen 3: Field Extraction View
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  📄 invoice_001.jpg                    Type: INVOICE        │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │                     │  Extracted Fields:            │   │
│  │    ┌───────────┐    │                               │   │
│  │    │[INVOICE]  │    │  Invoice Number:              │   │
│  │    │ VAT       │    │  [0012345___________] ✓ 98%  │   │
│  │    │           │    │                               │   │
│  │    │[Seller:]  │    │  Invoice Date:                │   │
│  │    │ ABC Corp  │    │  [2024-01-15________] ✓ 95%  │   │
│  │    │ 123 St    │    │                               │   │
│  │    │           │    │  Seller Name:                 │   │
│  │    │[Buyer:]   │    │  [ABC Corporation___] ✓ 97%  │   │
│  │    │ XYZ Ltd   │    │                               │   │
│  │    │           │    │  Seller Tax ID:               │   │
│  │    │ Items:    │    │  [0123456789_______] ✓ 94%   │   │
│  │    │ ...       │    │                               │   │
│  │    │           │    │  Buyer Name:                  │   │
│  │    │[Total:]   │    │  [XYZ Limited______] ✓ 96%   │   │
│  │    │ 5,000,000 │    │                               │   │
│  │    └───────────┘    │  Total Amount:                │   │
│  │                     │  [5,000,000 VND____] ✓ 99%   │   │
│  │   [Highlights ON]   │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Line Items (Table):                    [Edit Table] │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ # │ Description      │ Qty  │ Unit Price │ Amount  │   │
│  │ 1 │ Product A        │ 10   │ 200,000    │ 2M      │   │
│  │ 2 │ Service B        │ 1    │ 3,000,000  │ 3M      │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [Validate Fields] [Export JSON] [Export to System]        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View extracted fields with confidence scores
- Edit field values inline
- Toggle field highlights on image
- Edit table data
- Validate fields
- Export to JSON

**API Call:**
```
GET /api/v1/extract/{job_id}/fields

Response:
{
  "document_type": "invoice",
  "fields": {
    "invoice_number": {"value": "0012345", "confidence": 0.98},
    "invoice_date": {"value": "2024-01-15", "confidence": 0.95},
    "seller_name": {"value": "ABC Corporation", "confidence": 0.97},
    "seller_tax_id": {"value": "0123456789", "confidence": 0.94},
    "buyer_name": {"value": "XYZ Limited", "confidence": 0.96},
    "total_amount": {"value": 5000000, "currency": "VND", "confidence": 0.99}
  },
  "line_items": [
    {"description": "Product A", "quantity": 10, "unit_price": 200000, "amount": 2000000},
    {"description": "Service B", "quantity": 1, "unit_price": 3000000, "amount": 3000000}
  ]
}
```

---

### Screen 4: Custom Field Mapping
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Custom Field Mapping                            [Close]    │
│                                                             │
│  Map extracted fields to your system fields:                │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ OCR Field           →    System Field              │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ invoice_number      →    [inv_no ▼]                │   │
│  │ invoice_date        →    [created_date ▼]          │   │
│  │ seller_name         →    [vendor_name ▼]           │   │
│  │ seller_tax_id       →    [vendor_tax_code ▼]       │   │
│  │ buyer_name          →    [customer_name ▼]         │   │
│  │ total_amount        →    [grand_total ▼]           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ☐ Save as template: [_______________]                     │
│                                                             │
│  [Cancel] [Apply Mapping]                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Map OCR fields to system fields
- Save mapping as template
- Apply mapping

**API Call:**
```
POST /api/v1/extract/{job_id}/mapping
Content-Type: application/json

{
  "mapping": {
    "invoice_number": "inv_no",
    "invoice_date": "created_date",
    "seller_name": "vendor_name"
  },
  "save_template": "invoice_mapping_v1"
}
```

---

### Screen 5: Validation Results
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Validation Results                              [Close]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ✅ Passed (4)                                       │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ ✓ Invoice number format valid                       │   │
│  │ ✓ Date format valid (ISO 8601)                      │   │
│  │ ✓ Tax ID checksum valid                             │   │
│  │ ✓ Line items total matches grand total              │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ⚠️ Warnings (1)                                     │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ ! Buyer tax ID not found - optional field           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ❌ Errors (0)                                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Overall Status: ✅ Ready for Export                       │
│                                                             │
│  [Fix Issues] [Export Anyway] [Export]                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Review validation results
- Fix issues
- Export with or without warnings

**API Call:**
```
POST /api/v1/extract/{job_id}/validate

Response:
{
  "status": "valid",
  "passed": ["invoice_format", "date_format", "tax_checksum", "total_match"],
  "warnings": ["buyer_tax_id_missing"],
  "errors": []
}
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Document type accuracy | > 95% |
| Field extraction accuracy | > 90% |
| Processing time | < 15 seconds |

## Edge Cases

1. **Unknown document type** → Allow manual selection + feedback for training
2. **Missing required fields** → Highlight missing, suggest similar fields
3. **Multiple tables** → Show table selector, extract each separately
4. **Poor image quality** → Suggest re-scan, show confidence warning

## Related Journeys

- [01-basic-ocr.md](./01-basic-ocr.md) - Xử lý OCR cơ bản
- [02-edit-result.md](./02-edit-result.md) - Chỉnh sửa kết quả
- [06-batch-processing.md](./06-batch-processing.md) - Xử lý hàng loạt
