# Journey 04: Layout Preservation OCR

## Mô tả
OCR giữ nguyên bố cục tài liệu gốc: columns, tables, headers, footers.

## Persona
**Document Archivist** - Cần số hóa tài liệu mà vẫn giữ được bố cục gốc

## User Goal
> "Tôi muốn OCR báo giấy 2 cột mà văn bản vẫn đọc đúng thứ tự từng cột"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│ UPLOAD  │────▶│ LAYOUT  │────▶│ ZONE    │────▶│ READING │
└─────────┘     │ DETECT  │     │ EDIT    │     │ ORDER   │
                └─────────┘     └─────────┘     └─────────┘
                    │                               │
                    ▼                               ▼
               ┌─────────┐                    ┌─────────┐
               │ TABLE   │                    │ EXPORT  │
               │ DETECT  │                    │ FORMAT  │
               └─────────┘                    └─────────┘
```

---

## Screens

### Screen 1: Layout Analysis View
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  📄 newspaper_page.jpg                   [Export] [Edit]    │
│                                                             │
│  Layout Analysis: 2 columns, 1 table, 3 images detected     │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                                                     │   │
│  │  ╔═══════════════════════════════════════════════╗ │   │
│  │  ║  HEADER ZONE                          [1]     ║ │   │
│  │  ║  "Daily News - January 15, 2024"              ║ │   │
│  │  ╚═══════════════════════════════════════════════╝ │   │
│  │                                                     │   │
│  │  ┌─────────────────┐   ┌─────────────────────────┐ │   │
│  │  │ COLUMN 1   [2]  │   │ COLUMN 2           [3]  │ │   │
│  │  │                 │   │                         │ │   │
│  │  │ Lorem ipsum     │   │ Sed do eiusmod tempor   │ │   │
│  │  │ dolor sit amet  │   │ incididunt ut labore    │ │   │
│  │  │ consectetur     │   │ et dolore magna aliqua  │ │   │
│  │  │ adipiscing elit │   │                         │ │   │
│  │  │                 │   │ ┌───────────────────┐   │ │   │
│  │  │ ┌─────────────┐ │   │ │ IMAGE        [4]│   │ │   │
│  │  │ │ TABLE  [5]  │ │   │ │ [Photo]          │   │ │   │
│  │  │ │ A  │ B │ C  │ │   │ └───────────────────┘   │ │   │
│  │  │ │ 1  │ 2 │ 3  │ │   │                         │ │   │
│  │  │ └─────────────┘ │   │ Ut enim ad minim        │ │   │
│  │  │                 │   │ veniam quis nostrud     │ │   │
│  │  └─────────────────┘   └─────────────────────────┘ │   │
│  │                                                     │   │
│  │  ╔═══════════════════════════════════════════════╗ │   │
│  │  ║  FOOTER ZONE                          [6]     ║ │   │
│  │  ║  "Page 1 of 4"                                ║ │   │
│  │  ╚═══════════════════════════════════════════════╝ │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Legend: [#] = Reading Order                                │
│                                                             │
│  [Edit Zones] [Edit Reading Order] [Extract Text]          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View detected layout zones
- See reading order numbers
- Edit zone boundaries
- Edit reading order
- Extract text maintaining layout

**API Call:**
```
GET /api/v1/layout/{job_id}/analysis

Response:
{
  "zones": [
    {"type": "header", "bbox": [[0,0], [800,50]], "reading_order": 1},
    {"type": "column", "bbox": [[0,60], [400,500]], "reading_order": 2},
    {"type": "column", "bbox": [[400,60], [800,500]], "reading_order": 3},
    {"type": "image", "bbox": [[420,200], [780,350]], "reading_order": 4},
    {"type": "table", "bbox": [[20,300], [380,400]], "reading_order": 5},
    {"type": "footer", "bbox": [[0,510], [800,550]], "reading_order": 6}
  ],
  "columns_detected": 2,
  "tables_detected": 1,
  "images_detected": 1
}
```

---

### Screen 2: Zone Editor
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Zone Editor                                     [Close]    │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │                     │  Zone Properties:             │   │
│  │    Document with    │                               │   │
│  │    draggable zone   │  Selected: Zone 2 (Column)    │   │
│  │    boundaries       │                               │   │
│  │                     │  Type: [Column ▼]             │   │
│  │  ┌───────────────┐  │                               │   │
│  │  │ ○─────────────│  │  Reading Order: [2]           │   │
│  │  │ │  Zone 2   │ │  │                               │   │
│  │  │ │           │ │  │  Position:                    │   │
│  │  │ │  [Resize] │ │  │  X: [0]     Y: [60]           │   │
│  │  │ │           │ │  │  W: [400]   H: [440]          │   │
│  │  │ ○─────────────│  │                               │   │
│  │  └───────────────┘  │  ☑️ Include in export         │   │
│  │                     │  ☐ Merge with adjacent        │   │
│  │   Tools:            │                               │   │
│  │   [+Add] [Split]    │  [Delete Zone]                │   │
│  │   [Merge] [Auto]    │                               │   │
│  │                     │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  [Reset to Auto] [Apply Changes]                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Drag to resize zones
- Add new zones
- Split zones
- Merge zones
- Change zone type
- Adjust reading order
- Delete zones

**API Call:**
```
PUT /api/v1/layout/{job_id}/zones
Content-Type: application/json

{
  "zones": [
    {"id": "zone_2", "type": "column", "bbox": [[0,60], [400,500]], "reading_order": 2}
  ]
}
```

---

### Screen 3: Table Structure Editor
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Table Structure Editor                          [Close]    │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │                     │                               │   │
│  │  Original Image:    │  Detected Structure:          │   │
│  │  ┌───────────────┐  │  ┌─────────────────────────┐ │   │
│  │  │ A  │ B  │ C   │  │  │ Col 1 │ Col 2 │ Col 3  │ │   │
│  │  │────┼────┼─────│  │  │───────┼───────┼────────│ │   │
│  │  │ 1  │ 2  │ 3   │  │  │ A     │ B     │ C      │ │   │
│  │  │ 4  │ 5  │ 6   │  │  │ 1     │ 2     │ 3      │ │   │
│  │  └───────────────┘  │  │ 4     │ 5     │ 6      │ │   │
│  │                     │  └─────────────────────────┘ │   │
│  │  Tools:             │                               │   │
│  │  [Add Row]          │  Table Properties:            │   │
│  │  [Add Column]       │  Rows: 3    Columns: 3        │   │
│  │  [Merge Cells]      │  Has Header: ☑️               │   │
│  │  [Split Cell]       │                               │   │
│  │                     │  Cell Borders:                │   │
│  │  [Auto-detect]      │  [Detect Borders]             │   │
│  │                     │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  Export as: [CSV] [Excel] [HTML Table] [Markdown]          │
│                                                             │
│  [Cancel] [Apply]                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View detected table structure
- Add/remove rows and columns
- Merge cells
- Split cells
- Mark header row
- Export table separately

**API Call:**
```
GET /api/v1/layout/{job_id}/tables/{table_id}

Response:
{
  "table_id": "table_1",
  "rows": 3,
  "columns": 3,
  "has_header": true,
  "cells": [
    {"row": 0, "col": 0, "text": "A", "is_header": true},
    {"row": 0, "col": 1, "text": "B", "is_header": true},
    {"row": 0, "col": 2, "text": "C", "is_header": true},
    {"row": 1, "col": 0, "text": "1"},
    {"row": 1, "col": 1, "text": "2"},
    {"row": 1, "col": 2, "text": "3"}
  ]
}
```

---

### Screen 4: Reading Order Editor
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Reading Order Editor                            [Close]    │
│                                                             │
│  Drag zones to reorder, or click numbers to set sequence:   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                                                     │   │
│  │  Current Order:                                     │   │
│  │                                                     │   │
│  │  ┌───────────┐                                     │   │
│  │  │ 1. Header │ ↕                                   │   │
│  │  └───────────┘                                     │   │
│  │  ┌───────────┐  ┌───────────┐                      │   │
│  │  │ 2. Col 1  │  │ 3. Col 2  │                      │   │
│  │  └───────────┘  └───────────┘                      │   │
│  │  ┌───────────┐  ┌───────────┐                      │   │
│  │  │ 5. Table  │  │ 4. Image  │                      │   │
│  │  └───────────┘  └───────────┘                      │   │
│  │  ┌───────────┐                                     │   │
│  │  │ 6. Footer │ ↕                                   │   │
│  │  └───────────┘                                     │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Presets:                                                   │
│  [Column-First] [Row-First] [Custom]                       │
│                                                             │
│  [Reset] [Preview Text] [Apply]                            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Drag to reorder zones
- Click numbers to set sequence
- Use preset ordering strategies
- Preview final text order

**API Call:**
```
PUT /api/v1/layout/{job_id}/reading-order
Content-Type: application/json

{
  "order": ["header", "column_1", "column_2", "image_caption", "table_1", "footer"],
  "strategy": "column_first"
}
```

---

### Screen 5: Layout-Preserved Export
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Export with Layout                              [Close]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Export Format:                                      │   │
│  │                                                     │   │
│  │ ◉ Plain Text (with spacing)                        │   │
│  │   Preserves spacing using whitespace               │   │
│  │                                                     │   │
│  │ ○ HTML                                              │   │
│  │   CSS positioning matches original layout          │   │
│  │                                                     │   │
│  │ ○ Word Document (.docx)                            │   │
│  │   Multi-column layout, embedded tables             │   │
│  │                                                     │   │
│  │ ○ PDF                                               │   │
│  │   Recreated layout with selectable text            │   │
│  │                                                     │   │
│  │ ○ Markdown                                          │   │
│  │   Structured with headers, lists, tables           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Options:                                                   │
│  ☑️ Include images                                          │
│  ☑️ Preserve tables                                         │
│  ☐ Include page breaks                                     │
│  ☐ Add zone markers                                        │
│                                                             │
│  [Preview] [Download]                                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Select export format
- Configure options
- Preview export
- Download file

**API Call:**
```
POST /api/v1/layout/{job_id}/export
Content-Type: application/json

{
  "format": "html",
  "options": {
    "include_images": true,
    "preserve_tables": true,
    "include_page_breaks": false
  }
}

Response:
{
  "download_url": "/api/v1/download/abc123",
  "format": "html",
  "size_bytes": 45678
}
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Layout detection accuracy | > 90% |
| Reading order accuracy | > 95% |
| Table structure accuracy | > 85% |

## Edge Cases

1. **Complex nested layouts** → Show hierarchy view, allow manual adjustment
2. **Mixed column counts** → Detect per-section, highlight boundaries
3. **Borderless tables** → Use AI to detect cell boundaries
4. **Rotated text** → Detect angle, offer auto-rotate

## Related Journeys

- [01-basic-ocr.md](./01-basic-ocr.md) - OCR cơ bản
- [02-edit-result.md](./02-edit-result.md) - Chỉnh sửa kết quả
- [06-batch-processing.md](./06-batch-processing.md) - Xử lý nhiều tài liệu
