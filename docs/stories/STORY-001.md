# STORY-001: Add Vietnamese Language Support

## Summary
As a document processor, I want to extract Vietnamese text from documents so that I can process Vietnamese invoices and ID cards.

## Status
- [ ] Ready for Development

## Priority
High

## Story Points
5

---

## Scope

### In Scope
- Add Vietnamese language model initialization
- Support `lang='vi'` parameter
- Test with Vietnamese document samples
- Update output encoding to handle Vietnamese characters

### Out of Scope
- Mixed language detection (auto-detect)
- Vietnamese handwriting recognition
- Training custom Vietnamese models

---

## Acceptance Criteria

- [ ] OCR engine initializes with Vietnamese model when `lang='vi'`
- [ ] Vietnamese characters are correctly extracted from test images
- [ ] Output TXT files are UTF-8 encoded with Vietnamese support
- [ ] Annotated images display Vietnamese text correctly
- [ ] Processing time remains under 10s per image
- [ ] Unit tests pass for Vietnamese text extraction

---

## Files to Touch

| File | Action | Description |
|------|--------|-------------|
| test/run_ocr.py | Modify | Add language parameter |
| test/input/vietnamese/ | Create | Sample Vietnamese images |
| tests/test_vietnamese.py | Create | Vietnamese-specific tests |
| docs/prd.md | Update | Mark Vietnamese as completed |

---

## Tests to Add

```python
# tests/test_vietnamese.py

def test_vietnamese_initialization():
    """Test OCR initializes with Vietnamese model"""
    ocr = PaddleOCR(lang='vi')
    assert ocr is not None

def test_vietnamese_text_extraction():
    """Test Vietnamese text is correctly extracted"""
    result = ocr.predict('test/input/vietnamese/sample.jpg')
    assert 'Việt Nam' in result[0].get('rec_texts', [])

def test_vietnamese_utf8_output():
    """Test output file is UTF-8 encoded"""
    with open('output/vietnamese.txt', 'r', encoding='utf-8') as f:
        content = f.read()
        assert 'ă' in content or 'ơ' in content
```

---

## Technical Notes

1. PaddleOCR Vietnamese model: `vi_PP-OCRv3_rec`
2. Ensure font supports Vietnamese in annotated images
3. Consider using `simhei.ttf` or similar Unicode font

---

## Dependencies

- Vietnamese sample images needed
- Font file with Vietnamese support

---

## Definition of Done

- [ ] Code implemented and reviewed
- [ ] All unit tests passing
- [ ] Documentation updated
- [ ] Tested with real Vietnamese documents
- [ ] PR merged to main branch
