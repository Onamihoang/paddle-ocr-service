# Project Context - PaddleOCR Document Processing System

## Project Name
PaddleOCR Document Processing System

## Vision
A robust OCR solution for extracting text from various document types (invoices, ID cards, receipts) using PaddlePaddle's state-of-the-art OCR models.

---

## Current Status
**Phase**: MVP Complete, Phase 2 Planning

### Completed (MVP)
- [x] Environment setup (Miniconda + paddle_env)
- [x] Directory structure created
- [x] Basic OCR script (`run_ocr.py`)
- [x] PaddleOCR v3.3+ API integration
- [x] Batch processing with timestamped outputs
- [x] Annotated image generation
- [x] Text extraction with confidence scores
- [x] BMAD Method integration
- [x] Claude Code parallel execution setup

### In Progress (Phase 2)
- [ ] Vietnamese language support (STORY-001)
- [ ] Web interface for uploads
- [ ] API endpoint for programmatic access

### Backlog (Phase 3)
- [ ] GPU acceleration
- [ ] PDF document support
- [ ] Table structure recognition
- [ ] Cloud deployment

---

## Technical Stack

| Component | Version | Notes |
|-----------|---------|-------|
| Python | 3.10 | Conda managed |
| PaddlePaddle | 3.3.0 | CPU version |
| PaddleOCR | 3.3.2 | PP-OCRv5 models |
| OpenCV | Latest | Image processing |
| Conda Env | paddle_env | ~/miniconda3/envs/paddle_env |

---

## Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| API Choice | `predict()` | New API, deprecated `ocr()` |
| Output Format | TXT + Annotated Images | Verification + Integration |
| Directory Org | Timestamped folders | Preserve history |
| Framework | BMAD Method | AI-driven development |
| Execution | Claude Code Tasks | Parallel implementation |

---

## Constraints

- Running on Apple Silicon (M-series) without GPU support
- PaddlePaddle lacks Metal/MPS acceleration
- Model loading overhead (~10-15s cold start)
- Processing ~8s per image on CPU

---

## Success Metrics

| Metric | Target | Current |
|--------|--------|---------|
| OCR accuracy | >90% | TBD |
| Processing time | <10s/image | ~8s |
| Document types | 3+ | 2 (invoices, ID cards) |
| Languages | 2+ | 1 (English) |

---

## Team & Stakeholders

**BMAD Agents:**
- PM (John) - Product requirements
- Architect (Winston) - System design
- Developer - Implementation
- QA - Testing

**End Users:**
- Document processing operators
- Developers integrating OCR

---

## Sprint Planning

**Current Sprint:** Sprint 1 - Vietnamese Support
- STORY-001: Vietnamese language support (5 pts)

**Next Sprint:** Sprint 2 - API Development
- STORY-002: REST API endpoint (8 pts)
- STORY-003: Web upload interface (5 pts)

---

## Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Low accuracy on poor images | High | Medium | Preprocessing pipeline |
| Slow CPU processing | Medium | High | Batch optimization |
| Vietnamese font issues | Low | Medium | Bundle Unicode fonts |

---

## Links & Resources

- [PaddleOCR GitHub](https://github.com/PaddlePaddle/PaddleOCR)
- [PaddleOCR Docs](https://paddlepaddle.github.io/PaddleOCR/)
- [BMAD Method](https://github.com/bmad-code-org/BMAD-METHOD)
