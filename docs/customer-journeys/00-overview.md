# Customer Journeys Overview

## Tổng quan các màn hình

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              OCR SERVICE                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│  │   UPLOAD     │───▶│   PROCESS    │───▶│   RESULTS    │                  │
│  │   Screen     │    │   Screen     │    │   Screen     │                  │
│  └──────────────┘    └──────────────┘    └──────────────┘                  │
│         │                   │                   │                           │
│         │                   │                   ▼                           │
│         │                   │           ┌──────────────┐                   │
│         │                   │           │   EDITOR     │                   │
│         │                   │           │   Screen     │                   │
│         │                   │           └──────────────┘                   │
│         │                   │                   │                           │
│         │                   │                   ▼                           │
│         │                   │           ┌──────────────┐                   │
│         │                   │           │  TRANSLATE   │                   │
│         │                   │           │   Screen     │                   │
│         │                   │           └──────────────┘                   │
│         │                   │                   │                           │
│         │                   │                   ▼                           │
│         │                   │           ┌──────────────┐                   │
│         │                   │           │   EXPORT     │                   │
│         │                   │           │   Screen     │                   │
│         │                   │           └──────────────┘                   │
│         │                   │                                               │
│         ▼                   ▼                                               │
│  ┌──────────────────────────────────────────────────────────┐              │
│  │                    DASHBOARD / HISTORY                    │              │
│  └──────────────────────────────────────────────────────────┘              │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Danh sách màn hình

| # | Màn hình | Mô tả | Journey |
|---|----------|-------|---------|
| 1 | Upload | Upload ảnh/PDF để OCR | Basic OCR |
| 2 | Processing | Hiển thị tiến trình xử lý | Basic OCR |
| 3 | Results | Kết quả OCR với bounding boxes | Basic OCR |
| 4 | Editor | Chỉnh sửa text và bbox | Edit Result |
| 5 | Format Detection | Phát hiện loại tài liệu | Format Detection |
| 6 | Field Extraction | Trích xuất các trường | Format Detection |
| 7 | Layout View | Xem layout với zones | Layout Preservation |
| 8 | Table Editor | Chỉnh sửa cấu trúc bảng | Layout Preservation |
| 9 | Translation | Dịch kết quả OCR | Translation |
| 10 | Bilingual View | Xem song ngữ | Translation |
| 11 | Export | Chọn format và export | Export |
| 12 | Dashboard | Quản lý documents | Management |
| 13 | History | Lịch sử xử lý | Management |
| 14 | Settings | Cài đặt hệ thống | Settings |

## Customer Journeys

| Journey | File | Mô tả |
|---------|------|-------|
| 01 | [basic-ocr.md](./01-basic-ocr.md) | OCR cơ bản: Upload → Process → View Results |
| 02 | [edit-result.md](./02-edit-result.md) | Chỉnh sửa kết quả OCR |
| 03 | [format-detection.md](./03-format-detection.md) | Phát hiện format và trích xuất fields |
| 04 | [layout-preservation.md](./04-layout-preservation.md) | OCR giữ nguyên layout |
| 05 | [translation.md](./05-translation.md) | OCR kết hợp dịch thuật |
| 06 | [batch-processing.md](./06-batch-processing.md) | Xử lý hàng loạt |
| 07 | [api-integration.md](./07-api-integration.md) | Tích hợp API |
