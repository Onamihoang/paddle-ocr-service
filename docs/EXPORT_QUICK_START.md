# Export Module Quick Start Guide

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

1. Copy environment file:
```bash
cp .env.example .env
```

2. Edit `.env` with your settings:
```bash
# Minimal configuration
OCR_DEFAULT_LANG=en
OUTPUT_DIR=data/output
LOG_LEVEL=INFO
```

3. Load configuration in your code:
```python
from config import get_settings

settings = get_settings()
print(f"Output directory: {settings.output_dir}")
```

## Basic Usage

### 1. Export to JSON

```python
from src.models import Document, Page, OCRResult, BoundingBox
from src.export import JSONExporter

# Create or load your document
document = Document(
    document_id="doc_001",
    pages=[...]
)

# Export
exporter = JSONExporter(indent=2)
output_path = exporter.export(document, "output/document.json")
print(f"Exported to: {output_path}")
```

### 2. Export to PDF

```python
from src.export import PDFExporter

# Create searchable PDF
exporter = PDFExporter()
output_path = exporter.export(document, "output/document.pdf")
```

### 3. Export to Word

```python
from src.export import WordExporter

# Export to DOCX
exporter = WordExporter()
output_path = exporter.export(document, "output/document.docx")
```

### 4. Export to HTML

```python
from src.export import HTMLExporter

# Export with CSS styling
exporter = HTMLExporter(include_css=True)
output_path = exporter.export(document, "output/document.html")
```

### 5. Export to CSV

```python
from src.export import CSVExporter

# Export OCR results
exporter = CSVExporter()
output_path = exporter.export(document, "output/document.csv")
```

### 6. Export Tables

```python
from src.export import TableExporter
from src.models.table import TableStructure

# Convert table to Excel
exporter = TableExporter()
exporter.to_excel(table, "output/table.xlsx")

# Convert to DataFrame
df = exporter.to_dataframe(table)
print(df.head())
```

### 7. Bilingual Export

```python
from src.export import BilingualExporter

# Side-by-side export
exporter = BilingualExporter()
exporter.export_side_by_side(
    original=english_doc,
    translated=vietnamese_doc,
    output_path="output/bilingual.docx",
    format="docx"
)
```

### 8. Custom Templates

```python
from src.export import TemplateEngine

# Create engine
engine = TemplateEngine()

# Register template
engine.register_template(
    "summary",
    """
    Document Summary
    ================
    ID: $document_id
    Type: $document_type
    Pages: $total_pages

    $content
    """
)

# Render
output = engine.render("summary", {
    "document_id": document.document_id,
    "document_type": document.document_type.value,
    "total_pages": document.total_pages,
    "content": document.text
})

print(output)
```

## Common Patterns

### Export to Multiple Formats

```python
from src.export import (
    JSONExporter,
    PDFExporter,
    WordExporter,
    HTMLExporter
)

def export_all_formats(document, base_path):
    """Export document to all formats."""
    exporters = {
        'json': JSONExporter(),
        'pdf': PDFExporter(),
        'docx': WordExporter(),
        'html': HTMLExporter(),
    }

    results = {}
    for format_name, exporter in exporters.items():
        output_path = f"{base_path}.{exporter.get_extension().lstrip('.')}"
        results[format_name] = exporter.export(document, output_path)

    return results

# Use it
paths = export_all_formats(document, "output/document")
print(f"Exported to: {paths}")
```

### Batch Export

```python
from pathlib import Path
from src.export import JSONExporter

def batch_export(documents, output_dir):
    """Export multiple documents."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    exporter = JSONExporter()
    results = []

    for doc in documents:
        output_path = output_dir / f"{doc.document_id}.json"
        path = exporter.export(doc, str(output_path))
        results.append(path)

    return results

# Use it
documents = [doc1, doc2, doc3]
paths = batch_export(documents, "output/batch")
```

### Error Handling

```python
from src.export import BaseExporter
import logging

logger = logging.getLogger(__name__)

def safe_export(document, exporter, output_path):
    """Export with error handling."""
    try:
        # Validate first
        exporter.validate_document(document)

        # Export
        path = exporter.export(document, output_path)
        logger.info(f"Successfully exported to {path}")
        return path

    except ValueError as e:
        logger.error(f"Invalid document: {e}")
        return None
    except IOError as e:
        logger.error(f"Export failed: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return None

# Use it
from src.export import PDFExporter
result = safe_export(document, PDFExporter(), "output/doc.pdf")
```

## Logging

### Setup Logging

```python
from config import setup_logging

# Basic setup
setup_logging(log_level="INFO")

# With file output
from pathlib import Path
setup_logging(
    log_level="DEBUG",
    log_file=Path("logs/export.log")
)
```

### Use Logger

```python
import logging

logger = logging.getLogger(__name__)

def export_with_logging(document, output_path):
    logger.info(f"Starting export for document {document.document_id}")

    try:
        exporter = JSONExporter()
        path = exporter.export(document, output_path)
        logger.info(f"Export completed: {path}")
        return path
    except Exception as e:
        logger.error(f"Export failed: {e}", exc_info=True)
        raise
```

## Performance Tips

### 1. Reuse Exporters
```python
# Don't create new exporters for each document
exporter = JSONExporter()  # Create once

for doc in documents:
    exporter.export(doc, f"output/{doc.document_id}.json")
```

### 2. Use Appropriate Format
```python
# For large documents, prefer JSON or CSV
# For presentation, use PDF or Word
# For web display, use HTML
```

### 3. Batch Processing
```python
from concurrent.futures import ThreadPoolExecutor

def parallel_export(documents, output_dir):
    """Export documents in parallel."""
    exporter = JSONExporter()

    def export_one(doc):
        path = f"{output_dir}/{doc.document_id}.json"
        return exporter.export(doc, path)

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(export_one, documents))

    return results
```

## Testing

Run tests:
```bash
# All tests
pytest tests/test_exporters.py -v

# Specific test
pytest tests/test_exporters.py::TestJSONExporter -v

# With coverage
pytest tests/test_exporters.py --cov=src.export
```

## Troubleshooting

### Import Errors
```python
# Make sure PYTHONPATH includes project root
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
```

### Missing Dependencies
```bash
# Install all dependencies
pip install -r requirements.txt

# Or specific ones
pip install reportlab python-docx pandas openpyxl
```

### File Permissions
```python
from pathlib import Path

# Ensure directory exists and is writable
output_dir = Path("output")
output_dir.mkdir(parents=True, exist_ok=True)
```

## Examples Directory

See `examples/` directory for complete working examples:
- `examples/basic_export.py` - Basic export operations
- `examples/batch_export.py` - Batch processing
- `examples/custom_template.py` - Custom templates
- `examples/bilingual_export.py` - Translation exports

## Support

For issues or questions:
1. Check the documentation in `src/export/README.md`
2. Review test cases in `tests/test_exporters.py`
3. Check implementation summary in `IMPLEMENTATION_SUMMARY.md`
