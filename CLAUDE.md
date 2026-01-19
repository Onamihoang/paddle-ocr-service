# Project: PaddleOCR Document Processing System

## Project Overview
OCR solution for extracting text from documents (invoices, ID cards, receipts) using PaddlePaddle's OCR models.

## BMAD Configuration
devLoadAlwaysFiles:
  - docs/prd.md
  - docs/architecture.md
  - docs/project-context.md
  - docs/stories/

## Directory Structure
```
24_PaddleOCR/
├── src/                 # Main source code
│   ├── api/             # FastAPI backend
│   ├── ocr/             # OCR engine wrapper
│   ├── preprocessing/   # Image preprocessing
│   ├── models/          # Data models
│   ├── services/        # Business logic
│   ├── classification/  # Document classifier
│   ├── extraction/      # Field extraction
│   ├── validation/      # Data validation
│   ├── layout/          # Layout analysis
│   ├── reconstruction/  # Document reconstruction
│   ├── export/          # Export formats
│   ├── translation/     # Translation service
│   └── nlp/             # NLP utilities
├── tests/               # Unit tests
├── config/              # Configuration files
├── docs/                # Documentation
│   ├── prd.md
│   ├── architecture.md
│   ├── project-context.md
│   ├── feature-breakdown.md
│   ├── stories/
│   └── implementation/  # Implementation docs
├── test/                # Legacy test (run_ocr.py)
├── .bmad-core/          # BMAD Method framework
├── .claude/commands/    # Custom slash commands
└── CLAUDE.md            # This file
```

## Technology Stack
| Component | Version | Notes |
|-----------|---------|-------|
| Python | 3.10+ | Conda managed |
| PaddlePaddle | 3.3.0 | CPU version |
| PaddleOCR | 3.3.2 | PP-OCRv5 models |
| Conda Env | paddle_env | ~/miniconda3/envs/paddle_env |

## Running the Project
```bash
source ~/miniconda3/bin/activate paddle_env
cd test && python run_ocr.py
```

---

## Parallel Execution System

### CRITICAL RULES
- **IMMEDIATE EXECUTION**: Launch parallel Tasks immediately upon feature requests
- **NO CLARIFICATION**: Skip asking unless absolutely critical
- **PARALLEL BY DEFAULT**: Always use 7-parallel-Task method for efficiency

### Task Delegation Workflow
When implementing features from BMAD stories, spawn parallel Tasks:

| Task | Responsibility | Files |
|------|---------------|-------|
| Task 1 | Core Module | Main Python modules |
| Task 2 | API Layer | FastAPI/Flask endpoints |
| Task 3 | Tests | pytest test files |
| Task 4 | Types | Type hints, Pydantic models |
| Task 5 | Utils | Helper functions, utilities |
| Task 6 | Docs | README, docstrings |
| Task 7 | Config | requirements.txt, configs |

### Context Optimization
- Strip comments when reading code for analysis
- Each Task handles ONLY specified files
- Task 7 combines small config/doc updates

### Sub-agent Instructions Template
```
Analyze the story in docs/stories/[STORY-ID].md
Spawn 7 parallel Tasks to implement:
- Task 1: [specific files]
- Task 2: [specific files]
...
Report back with summary when all complete
```

---

## Agent Roles (BMAD)

| Command | Agent | Role |
|---------|-------|------|
| /pm | John | Product Manager: PRD, backlog |
| /sm | - | Scrum Master: Sprint planning |
| /architect | Winston | System design, architecture |
| /dev | - | Developer: Implementation |
| /qa | - | QA: Testing, validation |

### BMAD Workflow Sequence
```
/workflow-init → /product-brief → /prd → /architecture → /sprint-planning → /create-story
```

---

## Development Guidelines

### PaddleOCR API (v3.3+)
```python
# Use new predict() API
result = ocr.predict(image_path)
ocr_result = result[0]

# Access results as dict
rec_texts = ocr_result.get('rec_texts', [])
rec_scores = ocr_result.get('rec_scores', [])
dt_polys = ocr_result.get('dt_polys', [])
```

### Code Standards
1. Use type hints for all functions
2. Follow PEP 8 style guide
3. Write docstrings for public functions
4. Add unit tests for new features

### Performance Notes
- CPU only (Apple Silicon, no Metal/MPS support)
- Model loading: ~10-15s cold start
- Processing: ~8s per image
- Batch processing recommended for multiple images

---

## Custom Commands

| Command | Description |
|---------|-------------|
| /parallel-dev | Execute story with 7 parallel Tasks |
| /ocr-test | Run OCR test suite |

---

## Excluded from Context
- `PaddleOCR/` (large repo)
- `test/output/` (generated files)
- `__pycache__/`
- `*.pyc`
