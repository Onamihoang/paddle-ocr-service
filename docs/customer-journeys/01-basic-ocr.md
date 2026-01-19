# Journey 01: Basic OCR

## Mô tả
Hành trình cơ bản nhất - người dùng upload ảnh và nhận kết quả OCR.

## Persona
**Nhân viên văn phòng** - Cần số hóa tài liệu giấy nhanh chóng

## User Goal
> "Tôi muốn chuyển ảnh chụp tài liệu thành văn bản có thể copy/paste"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│  START  │────▶│ UPLOAD  │────▶│PROCESSING────▶│ RESULTS │
└─────────┘     └─────────┘     └─────────┘     └─────────┘
                    │                               │
                    │                               ▼
                    │                          ┌─────────┐
                    │                          │  COPY   │
                    │                          │  TEXT   │
                    │                          └─────────┘
                    │                               │
                    ▼                               ▼
               ┌─────────┐                    ┌─────────┐
               │  DROP   │                    │   END   │
               │  MORE   │                    └─────────┘
               └─────────┘
```

---

## Screens

### Screen 1: Upload Screen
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
│                    │   or click to       │                  │
│                    │   browse            │                  │
│                    │                     │                  │
│                    └─────────────────────┘                  │
│                                                             │
│  Supported: PNG, JPG, PDF, TIFF, BMP                       │
│  Max size: 10MB per file                                   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Language: [English ▼]  Quality: [Auto ▼]            │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│                    [  START OCR  ]                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Drag & drop files
- Click to browse
- Select language
- Select quality preset
- Click "Start OCR"

**API Call:**
```
POST /api/v1/ocr
Content-Type: multipart/form-data

{
  "file": <binary>,
  "language": "en",
  "preprocessing": ["auto"]
}
```

---

### Screen 2: Processing Screen
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                    Processing...                            │
│                                                             │
│           ┌────────────────────────────────┐               │
│           │ ████████████░░░░░░░░░░ 60%    │               │
│           └────────────────────────────────┘               │
│                                                             │
│           📄 invoice_001.jpg                                │
│                                                             │
│           Steps:                                            │
│           ✅ Uploading file                                 │
│           ✅ Preprocessing image                            │
│           🔄 Running OCR...                                 │
│           ⏳ Extracting text                                │
│           ⏳ Generating output                              │
│                                                             │
│           Estimated time: ~5 seconds                        │
│                                                             │
│                    [  CANCEL  ]                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View progress
- Cancel processing

**API Call:**
```
GET /api/v1/ocr/status/{job_id}

Response:
{
  "status": "processing",
  "progress": 60,
  "current_step": "Running OCR"
}
```

---

### Screen 3: Results Screen
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  📄 invoice_001.jpg                    [Edit] [Export] [📋]│
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │                     │                               │   │
│  │    ┌───────────┐    │  Extracted Text:              │   │
│  │    │ INVOICE   │    │                               │   │
│  │    ├───────────┤    │  INVOICE                      │   │
│  │    │ No: 12345 │    │  No: 12345                    │   │
│  │    │ Date: ... │    │  Date: 2024-01-15             │   │
│  │    │           │    │                               │   │
│  │    │ Item  Qty │    │  Item        Qty    Price     │   │
│  │    │ ...   ... │    │  Widget A    10     $100      │   │
│  │    │           │    │  Widget B    5      $50       │   │
│  │    │ Total:    │    │                               │   │
│  │    │ $150      │    │  Total: $150                  │   │
│  │    └───────────┘    │                               │   │
│  │                     │  Confidence: 95%              │   │
│  │   [Zoom +] [Zoom -] │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ [Copy All] [Copy Selected] [Download TXT]           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View image with bounding boxes
- Zoom in/out
- Copy text (all or selected)
- Download as TXT
- Navigate to Edit screen
- Navigate to Export screen

**API Call:**
```
GET /api/v1/ocr/result/{job_id}

Response:
{
  "status": "completed",
  "results": [
    {
      "text": "INVOICE",
      "confidence": 0.98,
      "bbox": [[10,10], [100,10], [100,30], [10,30]]
    },
    ...
  ],
  "full_text": "INVOICE\nNo: 12345\n..."
}
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Upload to Result time | < 10 seconds |
| OCR Accuracy | > 95% |
| User satisfaction | > 4.5/5 |

## Edge Cases

1. **File quá lớn** → Show error, suggest resize
2. **File không hỗ trợ** → Show supported formats
3. **OCR thất bại** → Show retry option
4. **Timeout** → Show partial results + retry

## Related Journeys

- [02-edit-result.md](./02-edit-result.md) - Chỉnh sửa kết quả
- [05-translation.md](./05-translation.md) - Dịch kết quả
- [06-batch-processing.md](./06-batch-processing.md) - Xử lý nhiều file
