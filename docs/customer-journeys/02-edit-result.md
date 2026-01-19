# Journey 02: Edit OCR Result

## Mô tả
Người dùng chỉnh sửa kết quả OCR để sửa lỗi nhận dạng.

## Persona
**Quality Reviewer** - Cần đảm bảo độ chính xác 100% của văn bản

## User Goal
> "Tôi muốn sửa những chỗ OCR nhận dạng sai trước khi xuất file"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│ RESULTS │────▶│ EDITOR  │────▶│ REVIEW  │────▶│  SAVE   │
└─────────┘     └─────────┘     └─────────┘     └─────────┘
                    │               │
                    ▼               │
               ┌─────────┐         │
               │  FIND   │         │
               │ REPLACE │         │
               └─────────┘         │
                    │               │
                    ▼               ▼
               ┌─────────┐     ┌─────────┐
               │  UNDO   │     │ EXPORT  │
               │  REDO   │     └─────────┘
               └─────────┘
```

---

## Screens

### Screen 1: Editor View
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  📄 invoice_001.jpg                        [Save] [Export]  │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │                     │                               │   │
│  │    ┌───────────┐    │  ┌─────────────────────────┐ │   │
│  │    │ INVOICE   │    │  │ INVOICE              ✏️ │ │   │
│  │    ├───────────┤    │  ├─────────────────────────┤ │   │
│  │    │ No: 12345 │    │  │ No: [12345________]  ✏️ │ │   │
│  │    │ Date: ... │    │  │ Date: [2024-01-15__] ✏️ │ │   │
│  │    │           │    │  │                         │ │   │
│  │    │ Item  Qty │    │  │ ┌─────────────────────┐ │ │   │
│  │    │ ...   ... │    │  │ │ Item    Qty  Price │ │ │   │
│  │    │           │    │  │ │ Widget A 10  $100  │ │ │   │
│  │    │ Total:    │    │  │ │ Widget B 5   $50   │ │ │   │
│  │    │ $150      │    │  │ └─────────────────────┘ │ │   │
│  │    └───────────┘    │  │                         │ │   │
│  │                     │  │ Total: [$150_______] ✏️ │ │   │
│  │   [Click to focus]  │  └─────────────────────────┘ │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ [↩️ Undo] [↪️ Redo] [🔍 Find/Replace] [✓ Validate]  │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Low Confidence Areas: 3 items                    [Review] │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Click text to edit inline
- Click image area to focus corresponding text
- Undo/Redo changes
- Find and replace text
- Validate changes
- Review low confidence areas

**API Call:**
```
PUT /api/v1/ocr/result/{job_id}
Content-Type: application/json

{
  "edits": [
    {
      "text_id": "text_001",
      "original": "Widqet A",
      "corrected": "Widget A"
    }
  ]
}
```

---

### Screen 2: Find & Replace Dialog
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│          ┌─────────────────────────────────────┐           │
│          │     Find and Replace                │           │
│          ├─────────────────────────────────────┤           │
│          │                                     │           │
│          │  Find:    [________________]        │           │
│          │                                     │           │
│          │  Replace: [________________]        │           │
│          │                                     │           │
│          │  ☐ Match case                       │           │
│          │  ☐ Whole word                       │           │
│          │  ☐ Regular expression               │           │
│          │                                     │           │
│          │  Found: 5 matches                   │           │
│          │                                     │           │
│          │  [Find Next] [Replace] [Replace All]│           │
│          │                                     │           │
│          │                          [Close]    │           │
│          └─────────────────────────────────────┘           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Find text
- Replace single occurrence
- Replace all occurrences
- Use regex patterns

**API Call:**
```
POST /api/v1/ocr/result/{job_id}/find-replace
Content-Type: application/json

{
  "find": "Widqet",
  "replace": "Widget",
  "options": {
    "match_case": false,
    "whole_word": true,
    "regex": false
  }
}
```

---

### Screen 3: Low Confidence Review
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Review Low Confidence Items (3 items)                      │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Item 1 of 3                          [Skip] [Next]  │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │                                                     │   │
│  │  Original Image:                                    │   │
│  │  ┌─────────────────┐                               │   │
│  │  │  Amt: $1S0.00   │  ← Zoomed crop                │   │
│  │  └─────────────────┘                               │   │
│  │                                                     │   │
│  │  OCR Result: "Amt: $1S0.00"                        │   │
│  │  Confidence: 72%                                    │   │
│  │                                                     │   │
│  │  Correction: [Amt: $150.00_______]                 │   │
│  │                                                     │   │
│  │  Suggestions:                                       │   │
│  │  • $150.00 (likely)                                │   │
│  │  • $180.00                                         │   │
│  │  • $130.00                                         │   │
│  │                                                     │   │
│  │  [Accept OCR] [Accept Suggestion] [Save & Next]    │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Progress: ████████░░░░░░░░░░░░ 1/3                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View zoomed image crop
- See AI suggestions
- Accept original OCR result
- Accept suggestion
- Enter manual correction
- Skip to next item

**API Call:**
```
GET /api/v1/ocr/result/{job_id}/low-confidence

Response:
{
  "items": [
    {
      "text_id": "text_015",
      "original_text": "$1S0.00",
      "confidence": 0.72,
      "bbox": [[100,200], [180,200], [180,220], [100,220]],
      "suggestions": ["$150.00", "$180.00", "$130.00"]
    }
  ]
}
```

---

### Screen 4: Change History
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Edit History                                    [Close]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Time         Original         Corrected     Action  │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 14:32:15     Widqet A         Widget A       [↩️]   │   │
│  │ 14:32:28     $1S0.00          $150.00        [↩️]   │   │
│  │ 14:33:01     2024-O1-15       2024-01-15     [↩️]   │   │
│  │ 14:33:45     lnvoice          Invoice        [↩️]   │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Total changes: 4                                          │
│                                                             │
│  [Revert All Changes] [Export Change Log]                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View all changes
- Revert individual changes
- Revert all changes
- Export change log

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Time to correct per item | < 5 seconds |
| Find/Replace accuracy | 100% |
| Undo/Redo reliability | 100% |

## Edge Cases

1. **Conflict between edits** → Show conflict resolution dialog
2. **Large document** → Paginate editor, lazy load
3. **Complex table** → Provide table-specific editor
4. **Network error during save** → Auto-save locally, sync later

## Related Journeys

- [01-basic-ocr.md](./01-basic-ocr.md) - Xử lý OCR ban đầu
- [03-format-detection.md](./03-format-detection.md) - Detect và extract fields
- [04-layout-preservation.md](./04-layout-preservation.md) - Giữ nguyên layout
