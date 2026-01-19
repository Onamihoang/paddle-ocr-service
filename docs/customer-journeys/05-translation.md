# Journey 05: OCR + Translation

## Mô tả
OCR tài liệu và dịch sang ngôn ngữ khác, với tùy chọn xuất song ngữ.

## Persona
**International Business User** - Cần đọc và hiểu tài liệu nước ngoài

## User Goal
> "Tôi muốn OCR hóa đơn tiếng Trung và dịch sang tiếng Việt để hiểu nội dung"

---

## Flow Diagram

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│ UPLOAD  │────▶│   OCR   │────▶│ DETECT  │────▶│TRANSLATE│
└─────────┘     └─────────┘     │LANGUAGE │     └─────────┘
                                └─────────┘          │
                                    │               │
                                    ▼               ▼
                               ┌─────────┐     ┌─────────┐
                               │ MANUAL  │     │BILINGUAL│
                               │ SELECT  │     │  VIEW   │
                               └─────────┘     └─────────┘
                                                    │
                                                    ▼
                                               ┌─────────┐
                                               │ EXPORT  │
                                               └─────────┘
```

---

## Screens

### Screen 1: Upload with Translation Option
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
│  │ OCR Settings:                                        │   │
│  │ Source Language: [Auto-detect ▼]                    │   │
│  │                                                      │   │
│  │ ☑️ Enable Translation                                │   │
│  │                                                      │   │
│  │ Target Language: [Vietnamese ▼]                     │   │
│  │                                                      │   │
│  │ Translation Provider:                                │   │
│  │ ◉ Google Translate (Fast, general purpose)          │   │
│  │ ○ DeepL (Higher quality for European languages)     │   │
│  │ ○ Local Model (Offline, privacy-focused)            │   │
│  │                                                      │   │
│  │ ☐ Preserve technical terms                          │   │
│  │ ☐ Use glossary: [Select glossary ▼]                 │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│                    [  START OCR + TRANSLATE  ]              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Upload document
- Set source language or auto-detect
- Enable translation
- Select target language
- Choose translation provider
- Configure translation options

**API Call:**
```
POST /api/v1/ocr-translate
Content-Type: multipart/form-data

{
  "file": <binary>,
  "source_language": "auto",
  "target_language": "vi",
  "translation_provider": "google",
  "options": {
    "preserve_technical_terms": false,
    "glossary_id": null
  }
}
```

---

### Screen 2: Processing with Translation
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                    Processing...                            │
│                                                             │
│           ┌────────────────────────────────┐               │
│           │ ████████████████░░░░░░ 75%    │               │
│           └────────────────────────────────┘               │
│                                                             │
│           📄 chinese_invoice.jpg                            │
│                                                             │
│           Steps:                                            │
│           ✅ Uploading file                                 │
│           ✅ Preprocessing image                            │
│           ✅ Running OCR                                    │
│           ✅ Detected language: Chinese (Simplified)       │
│           🔄 Translating to Vietnamese...                  │
│           ⏳ Generating bilingual output                    │
│                                                             │
│           Translation progress: 45/60 segments             │
│                                                             │
│                    [  CANCEL  ]                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View progress
- See detected source language
- Cancel processing

**API Call:**
```
GET /api/v1/ocr-translate/status/{job_id}

Response:
{
  "status": "translating",
  "progress": 75,
  "current_step": "Translating to Vietnamese",
  "detected_language": "zh-CN",
  "translation_progress": {
    "completed": 45,
    "total": 60
  }
}
```

---

### Screen 3: Bilingual View
```
┌─────────────────────────────────────────────────────────────┐
│  🏠 Dashboard    📄 Documents    ⚙️ Settings                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  📄 chinese_invoice.jpg              [Edit] [Export] [📋]  │
│  Chinese → Vietnamese                                       │
│                                                             │
│  View: [Side-by-side ▼]    [Original] [Translated] [Both]  │
│                                                             │
│  ┌─────────────────────┬───────────────────────────────┐   │
│  │ Original (Chinese)  │ Translation (Vietnamese)      │   │
│  ├─────────────────────┼───────────────────────────────┤   │
│  │                     │                               │   │
│  │ 发票                │ Hóa đơn                       │   │
│  │                     │                               │   │
│  │ 发票号码: 12345     │ Số hóa đơn: 12345             │   │
│  │                     │                               │   │
│  │ 日期: 2024年1月15日 │ Ngày: 15 tháng 1 năm 2024    │   │
│  │                     │                               │   │
│  │ 卖方: ABC公司       │ Bên bán: Công ty ABC          │   │
│  │                     │                               │   │
│  │ 买方: XYZ有限公司   │ Bên mua: Công ty TNHH XYZ    │   │
│  │                     │                               │   │
│  │ ┌─────────────────┐ │ ┌─────────────────────────┐ │   │
│  │ │ 商品   数量 金额│ │ │ Sản phẩm  SL    Giá    │ │   │
│  │ │ 产品A  10  ¥100 │ │ │ Sản phẩm A 10   ¥100  │ │   │
│  │ │ 服务B  1   ¥200 │ │ │ Dịch vụ B  1    ¥200  │ │   │
│  │ └─────────────────┘ │ └─────────────────────────┘ │   │
│  │                     │                               │   │
│  │ 合计: ¥300          │ Tổng cộng: ¥300              │   │
│  │                     │                               │   │
│  └─────────────────────┴───────────────────────────────┘   │
│                                                             │
│  [Copy Original] [Copy Translation] [Copy Both]            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Switch between side-by-side, original only, translated only views
- Click text to see alignment
- Copy text (original, translated, or both)
- Edit translations
- Export results

**API Call:**
```
GET /api/v1/ocr-translate/result/{job_id}

Response:
{
  "source_language": "zh-CN",
  "target_language": "vi",
  "segments": [
    {
      "id": "seg_001",
      "original": "发票",
      "translated": "Hóa đơn",
      "confidence": 0.95
    },
    {
      "id": "seg_002",
      "original": "发票号码: 12345",
      "translated": "Số hóa đơn: 12345",
      "confidence": 0.92
    }
  ],
  "full_text": {
    "original": "发票\n发票号码: 12345\n...",
    "translated": "Hóa đơn\nSố hóa đơn: 12345\n..."
  }
}
```

---

### Screen 4: Translation Editor
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Edit Translation                                [Close]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Segment 3 of 15                      [Prev] [Next]  │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │                                                     │   │
│  │ Original:                                           │   │
│  │ ┌─────────────────────────────────────────────┐   │   │
│  │ │ 买方: XYZ有限公司                           │   │   │
│  │ └─────────────────────────────────────────────┘   │   │
│  │                                                     │   │
│  │ Machine Translation:                                │   │
│  │ ┌─────────────────────────────────────────────┐   │   │
│  │ │ Bên mua: Công ty TNHH XYZ                   │   │   │
│  │ └─────────────────────────────────────────────┘   │   │
│  │                                                     │   │
│  │ Your Translation:                                   │   │
│  │ ┌─────────────────────────────────────────────┐   │   │
│  │ │ Bên mua: Công ty TNHH XYZ_________________  │   │   │
│  │ └─────────────────────────────────────────────┘   │   │
│  │                                                     │   │
│  │ Alternative Translations:                           │   │
│  │ • Người mua: Công ty TNHH XYZ                      │   │
│  │ • Bên mua: XYZ Co., Ltd                            │   │
│  │                                                     │   │
│  │ ☐ Add to glossary                                  │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [Accept Machine] [Save & Next] [Skip]                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- View original and machine translation
- Edit translation
- See alternative translations
- Add terms to glossary
- Navigate between segments

**API Call:**
```
PUT /api/v1/ocr-translate/result/{job_id}/segments/{segment_id}
Content-Type: application/json

{
  "translated": "Bên mua: Công ty TNHH XYZ",
  "add_to_glossary": false
}
```

---

### Screen 5: Glossary Management
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Translation Glossary                            [Close]    │
│                                                             │
│  Glossary: [Business Terms - ZH→VI ▼]      [+ New Glossary]│
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Search: [___________________] [+ Add Term]          │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ Source (Chinese)   │ Target (Vietnamese)  │ Actions │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ 有限公司            │ Công ty TNHH         │ [✏️][🗑]│   │
│  │ 增值税              │ Thuế GTGT            │ [✏️][🗑]│   │
│  │ 发票                │ Hóa đơn              │ [✏️][🗑]│   │
│  │ 合同                │ Hợp đồng             │ [✏️][🗑]│   │
│  │ 供应商              │ Nhà cung cấp         │ [✏️][🗑]│   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Total terms: 156                                          │
│                                                             │
│  [Import CSV] [Export CSV] [Clear All]                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Search glossary terms
- Add new terms
- Edit existing terms
- Delete terms
- Import/export CSV
- Create new glossaries

**API Call:**
```
GET /api/v1/translation/glossaries/{glossary_id}

Response:
{
  "glossary_id": "biz_zh_vi",
  "name": "Business Terms - ZH→VI",
  "source_language": "zh-CN",
  "target_language": "vi",
  "terms_count": 156,
  "terms": [
    {"source": "有限公司", "target": "Công ty TNHH"},
    {"source": "增值税", "target": "Thuế GTGT"}
  ]
}
```

---

### Screen 6: Export Bilingual Document
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  Export Bilingual Document                       [Close]    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Export Format:                                      │   │
│  │                                                     │   │
│  │ ◉ Side-by-side PDF                                 │   │
│  │   Original and translation in two columns          │   │
│  │                                                     │   │
│  │ ○ Interleaved                                      │   │
│  │   Each paragraph followed by its translation       │   │
│  │                                                     │   │
│  │ ○ Translation only                                 │   │
│  │   Export only the translated text                  │   │
│  │                                                     │   │
│  │ ○ Original only                                    │   │
│  │   Export only the original OCR text                │   │
│  │                                                     │   │
│  │ ○ TMX (Translation Memory)                         │   │
│  │   For CAT tools compatibility                      │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Output format: [PDF ▼]                                    │
│                                                             │
│  ☑️ Include confidence scores                               │
│  ☐ Highlight low-confidence translations                   │
│  ☑️ Add language labels                                     │
│                                                             │
│  [Preview] [Download]                                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Actions:**
- Select export layout
- Choose output format
- Configure options
- Preview and download

**API Call:**
```
POST /api/v1/ocr-translate/result/{job_id}/export
Content-Type: application/json

{
  "layout": "side_by_side",
  "format": "pdf",
  "options": {
    "include_confidence": true,
    "highlight_low_confidence": false,
    "add_language_labels": true
  }
}
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Language detection accuracy | > 98% |
| Translation quality (BLEU) | > 0.7 |
| End-to-end processing time | < 30 seconds |

## Edge Cases

1. **Mixed language document** → Detect per-segment, translate each appropriately
2. **Unsupported language** → Show error, suggest manual input
3. **Technical jargon** → Use domain-specific glossary
4. **Translation API failure** → Fallback to local model, show warning

## Related Journeys

- [01-basic-ocr.md](./01-basic-ocr.md) - OCR cơ bản
- [03-format-detection.md](./03-format-detection.md) - Detect và extract fields
- [06-batch-processing.md](./06-batch-processing.md) - Xử lý hàng loạt với dịch
