# Journey 06: Batch Processing

## Mô tả
Xử lý nhiều tài liệu cùng lúc với cùng cấu hình.

## Persona
**Operations Manager** - Cần xử lý hàng trăm tài liệu mỗi ngày

## User Goal
> "Tôi muốn upload 100 hóa đơn và OCR tất cả với cùng cấu hình"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│ UPLOAD  │────▶│ CONFIG  │────▶│ QUEUE   │────▶│ PROCESS │
│ BATCH   │     │ BATCH   │     │ JOBS    │     │  ALL    │
└─────────┘     └─────────┘     └─────────┘     └─────────┘
                                                    │
                    ┌───────────────────────────────┤
                    │               │               │
                    ▼               ▼               ▼
               ┌─────────┐     ┌─────────┐     ┌─────────┐
               │ MONITOR │     │ REVIEW  │     │ EXPORT  │
               │PROGRESS │     │ RESULTS │     │  ALL    │
               └─────────┘     └─────────┘     └─────────┘
```

---

## Screens

### Screen 1: Batch Upload
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Batch Upload                                               │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                                                     │   │
│  │           📁 Drop multiple files here               │   │
│  │              or click to browse                     │   │
│  │                                                     │   │
│  │           Supported: PNG, JPG, PDF, TIFF           │   │
│  │           Max 100 files per batch                   │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Or upload from:                                            │
│  [📁 Folder] [☁️ Cloud Storage] [📧 Email Attachment]      │
│                                                             │
│  ─────────────────────────────────────────────────────────  │
│                                                             │
│  Files selected: 47                                        │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ # │ Filename              │ Size    │ Status │ [x] │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 1 │ invoice_001.jpg       │ 1.2 MB  │ Ready  │ [x] │   │
│  │ 2 │ invoice_002.jpg       │ 890 KB  │ Ready  │ [x] │   │
│  │ 3 │ invoice_003.pdf       │ 2.1 MB  │ Ready  │ [x] │   │
│  │ 4 │ invoice_004.png       │ 1.5 MB  │ Ready  │ [x] │   │
│  │...│ ...                   │ ...     │ ...    │ ... │   │
│  │47 │ invoice_047.jpg       │ 980 KB  │ Ready  │ [x] │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Total size: 52.3 MB                                       │
│                                                             │
│  [Clear All] [Remove Selected]      [Continue to Config →] │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Drag and drop multiple files
- Upload from folder
- Connect to cloud storage
- Remove individual files
- Clear all files
- Continue to configuration

**API Call:**
```
POST /api/v1/batch/upload
Content-Type: multipart/form-data

{
  "files": [<binary>, <binary>, ...],
  "total_files": 47
}

Response:
{
  "batch_id": "batch_abc123",
  "files_uploaded": 47,
  "total_size_bytes": 54857728
}
```

---

### Screen 2: Batch Configuration
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Batch Configuration                    Files: 47          │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Processing Type:                                    │   │
│  │ ◉ Basic OCR (text extraction only)                 │   │
│  │ ○ OCR + Format Detection                           │   │
│  │ ○ OCR + Translation                                │   │
│  │ ○ OCR + Layout Preservation                        │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ OCR Settings:                                       │   │
│  │ Language: [Auto-detect ▼]                          │   │
│  │ Quality:  [Balanced ▼]                             │   │
│  │ ☑️ Enable preprocessing                             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Output Settings:                                    │   │
│  │ Format: [JSON ▼]  [TXT ▼]  [CSV ▼]                 │   │
│  │ ☑️ Create summary report                            │   │
│  │ ☐ Combine all results into single file             │   │
│  │ Output folder: [results/batch_001/______]          │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Processing Options:                                 │   │
│  │ Parallel jobs: [4 ▼]                               │   │
│  │ ☑️ Continue on error (skip failed files)           │   │
│  │ ☐ Stop on first error                              │   │
│  │ ☑️ Send email notification when complete           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Estimated time: ~5 minutes                                │
│                                                             │
│  [← Back] [Save as Template]          [Start Processing →] │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Select processing type
- Configure OCR settings
- Set output format and location
- Adjust parallel processing
- Save configuration as template
- Start batch processing

**API Call:**
```
POST /api/v1/batch/{batch_id}/configure
Content-Type: application/json

{
  "processing_type": "basic_ocr",
  "ocr_settings": {
    "language": "auto",
    "quality": "balanced",
    "preprocessing": true
  },
  "output_settings": {
    "formats": ["json", "txt"],
    "create_summary": true,
    "combine_results": false,
    "output_folder": "results/batch_001"
  },
  "processing_options": {
    "parallel_jobs": 4,
    "continue_on_error": true,
    "email_notification": true
  }
}
```

---

### Screen 3: Processing Dashboard
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Batch Processing: batch_001                                │
│                                                             │
│  Overall Progress:                                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ██████████████████████████░░░░░░░░░░░░░░ 62%       │   │
│  │ 29 of 47 files complete                             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Status Summary:                                            │
│  ┌───────────┬───────────┬───────────┬───────────┐        │
│  │ ✅ Done   │ 🔄 Active │ ⏳ Queue  │ ❌ Failed │        │
│  │    29     │     4     │    12     │     2     │        │
│  └───────────┴───────────┴───────────┴───────────┘        │
│                                                             │
│  Active Jobs:                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 🔄 invoice_030.jpg   OCR processing...    [Cancel] │   │
│  │ 🔄 invoice_031.jpg   Preprocessing...     [Cancel] │   │
│  │ 🔄 invoice_032.jpg   OCR processing...    [Cancel] │   │
│  │ 🔄 invoice_033.jpg   Uploading...         [Cancel] │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Recent Completions:                                        │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ✅ invoice_029.jpg   Confidence: 96%    [View]     │   │
│  │ ✅ invoice_028.jpg   Confidence: 94%    [View]     │   │
│  │ ❌ invoice_027.jpg   Error: corrupted   [Retry]    │   │
│  │ ✅ invoice_026.jpg   Confidence: 98%    [View]     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Elapsed: 3m 12s    Remaining: ~2m 00s                     │
│                                                             │
│  [Pause All] [Cancel All]              [View All Results]  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Monitor overall progress
- View active jobs
- Cancel individual jobs
- Retry failed jobs
- Pause/resume batch
- View completed results

**API Call:**
```
GET /api/v1/batch/{batch_id}/status

Response:
{
  "batch_id": "batch_001",
  "status": "processing",
  "progress": {
    "total": 47,
    "completed": 29,
    "active": 4,
    "queued": 12,
    "failed": 2
  },
  "elapsed_seconds": 192,
  "estimated_remaining_seconds": 120,
  "active_jobs": [
    {"file": "invoice_030.jpg", "status": "ocr_processing"},
    {"file": "invoice_031.jpg", "status": "preprocessing"}
  ],
  "recent_completions": [
    {"file": "invoice_029.jpg", "status": "completed", "confidence": 0.96}
  ]
}
```

---

### Screen 4: Batch Results Overview
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Batch Results: batch_001                    [Export All]   │
│                                                             │
│  Summary:                                                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Total Files: 47    │ Success: 45   │ Failed: 2     │   │
│  │ Avg Confidence: 94% │ Total Time: 5m 12s           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Filter: [All ▼] [Success ▼] [Failed ▼]    Search: [____] │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ # │ Filename          │ Status │ Conf │ Actions    │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 1 │ invoice_001.jpg   │ ✅     │ 96%  │ [View][📥] │   │
│  │ 2 │ invoice_002.jpg   │ ✅     │ 94%  │ [View][📥] │   │
│  │ 3 │ invoice_003.pdf   │ ✅     │ 98%  │ [View][📥] │   │
│  │ 4 │ invoice_004.png   │ ✅     │ 92%  │ [View][📥] │   │
│  │...│ ...               │ ...    │ ...  │ ...        │   │
│  │27 │ invoice_027.jpg   │ ❌     │ -    │ [Err][🔄]  │   │
│  │...│ ...               │ ...    │ ...  │ ...        │   │
│  │45 │ invoice_045.jpg   │ ❌     │ -    │ [Err][🔄]  │   │
│  │46 │ invoice_046.jpg   │ ✅     │ 97%  │ [View][📥] │   │
│  │47 │ invoice_047.jpg   │ ✅     │ 95%  │ [View][📥] │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Page: [1] [2] [3] ... [5]                                 │
│                                                             │
│  [Download Summary Report] [Retry Failed] [Delete Batch]   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View all results
- Filter by status
- Search files
- View individual results
- Download individual files
- Retry failed files
- Export all results

**API Call:**
```
GET /api/v1/batch/{batch_id}/results?page=1&status=all

Response:
{
  "batch_id": "batch_001",
  "summary": {
    "total": 47,
    "success": 45,
    "failed": 2,
    "avg_confidence": 0.94,
    "total_time_seconds": 312
  },
  "results": [
    {
      "file": "invoice_001.jpg",
      "status": "completed",
      "confidence": 0.96,
      "result_url": "/api/v1/ocr/result/job_001"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total_pages": 3
  }
}
```

---

### Screen 5: Batch Export Options
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Export Batch Results                            [Close]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Export Selection:                                   │   │
│  │ ◉ All successful results (45 files)                │   │
│  │ ○ Selected files only (12 files)                   │   │
│  │ ○ Failed files list only                           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Export Format:                                      │   │
│  │ ☑️ JSON (individual files)                          │   │
│  │ ☑️ CSV (combined spreadsheet)                       │   │
│  │ ☐ TXT (plain text files)                           │   │
│  │ ☐ PDF (searchable PDF)                             │   │
│  │ ☐ Excel (combined workbook)                        │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Package Options:                                    │   │
│  │ ◉ ZIP archive (recommended)                        │   │
│  │ ○ Individual files (slower download)               │   │
│  │                                                     │   │
│  │ ☑️ Include summary report                           │   │
│  │ ☑️ Include original images                          │   │
│  │ ☐ Include processing logs                          │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Estimated download size: 15.2 MB                          │
│                                                             │
│  [Cancel] [Generate Export]                                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Select files to export
- Choose export formats
- Configure package options
- Generate and download export

**API Call:**
```
POST /api/v1/batch/{batch_id}/export
Content-Type: application/json

{
  "selection": "all_success",
  "formats": ["json", "csv"],
  "package": "zip",
  "include_summary": true,
  "include_originals": true,
  "include_logs": false
}

Response:
{
  "export_id": "export_xyz789",
  "status": "generating",
  "estimated_size_bytes": 15938355
}
```

---

### Screen 6: Batch Templates
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Batch Templates                                 [Close]    │
│                                                             │
│  Saved templates for quick batch processing:                │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Template Name       │ Type       │ Created    │ Use │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ Invoice Processing  │ OCR+Extract│ 2024-01-10 │ [→] │   │
│  │ Receipt Scanner     │ Basic OCR  │ 2024-01-08 │ [→] │   │
│  │ Contract Digitize   │ OCR+Layout │ 2024-01-05 │ [→] │   │
│  │ Chinese Translation │ OCR+Trans  │ 2024-01-03 │ [→] │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [+ Create New Template]                                   │
│                                                             │
│  ─────────────────────────────────────────────────────────  │
│                                                             │
│  Template Details: Invoice Processing                       │
│                                                             │
│  • Type: OCR + Field Extraction                            │
│  • Document type: Invoice                                   │
│  • Output: JSON, CSV                                       │
│  • Parallel jobs: 4                                        │
│  • Continue on error: Yes                                  │
│                                                             │
│  [Edit] [Duplicate] [Delete]                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View saved templates
- Apply template to new batch
- Create new template
- Edit existing template
- Duplicate template
- Delete template

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Batch processing throughput | > 10 files/minute |
| Error recovery rate | > 95% |
| Export generation time | < 30 seconds |

## Edge Cases

1. **Very large batch (1000+ files)** → Chunk upload, show warning, increase timeout
2. **Mixed file types** → Process each type appropriately
3. **Network interruption** → Resume from last checkpoint
4. **Disk space full** → Alert before processing, cleanup options

## Related Journeys

- [01-basic-ocr.md](./01-basic-ocr.md) - OCR cơ bản cho từng file
- [03-format-detection.md](./03-format-detection.md) - Format detection cho batch
- [05-translation.md](./05-translation.md) - Translation cho batch
