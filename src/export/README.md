# Export Module

The export module provides various exporters for converting OCR results to different formats.

## Available Exporters

### 1. JSONExporter
Export documents to JSON format.

```python
from src.export import JSONExporter
from src.models import Document

exporter = JSONExporter(indent=2, ensure_ascii=False)
output_path = exporter.export(document, "output/document.json")
```

### 2. CSVExporter
Export documents and tables to CSV format.

```python
from src.export import CSVExporter

# Export document OCR results
exporter = CSVExporter(delimiter=',')
exporter.export(document, "output/document.csv")

# Export table structure
exporter.export_table(table, "output/table.csv")
```

### 3. PDFExporter
Create searchable PDFs with OCR text overlay.

```python
from src.export import PDFExporter
from reportlab.lib.pagesizes import A4

exporter = PDFExporter(page_size=A4)
exporter.export(document, "output/searchable.pdf")

# Create from single image
pdf_bytes = exporter.create_searchable_pdf("image.jpg", ocr_results)
```

### 4. WordExporter
Export to Microsoft Word format (.docx).

```python
from src.export import WordExporter

exporter = WordExporter(preserve_formatting=True)
exporter.export(document, "output/document.docx")

# Preserve original layout
doc = exporter.preserve_layout(layout_result)
doc.save("output/layout.docx")
```

### 5. HTMLExporter
Export to HTML with optional CSS styling.

```python
from src.export import HTMLExporter

exporter = HTMLExporter(include_css=True, preserve_layout=False)
exporter.export(document, "output/document.html")

# With CSS positioning
html = exporter.with_css_positioning(layout_result)
```

### 6. TableExporter
Convert tables to DataFrame, Excel, or CSV.

```python
from src.export import TableExporter

exporter = TableExporter()

# To pandas DataFrame
df = exporter.to_dataframe(table)

# To Excel
exporter.to_excel(table, "output/table.xlsx", sheet_name="Sheet1")

# To CSV
exporter.to_csv(table, "output/table.csv")

# To Markdown
markdown = exporter.to_markdown(table)

# To HTML
html = exporter.to_html(table, include_style=True)
```

### 7. BilingualExporter
Export documents with translations.

```python
from src.export import BilingualExporter

exporter = BilingualExporter()

# Side-by-side layout
exporter.export_side_by_side(
    original=original_doc,
    translated=translated_doc,
    output_path="output/bilingual.docx",
    format="docx"
)

# Inline layout
exporter.export_inline(
    original=original_doc,
    translated=translated_doc,
    output_path="output/bilingual.html",
    format="html"
)
```

### 8. TemplateEngine
Render custom templates.

```python
from src.export import TemplateEngine

engine = TemplateEngine(template_dir="templates")

# Create default templates
engine.create_default_templates()

# Register custom template
engine.register_template(
    "invoice",
    """
    Invoice #$invoice_number
    Date: $date
    Total: $total
    """
)

# Render template
output = engine.render("invoice", {
    "invoice_number": "INV-001",
    "date": "2024-01-18",
    "total": "$100.00"
})
```

## Base Exporter

All exporters inherit from `BaseExporter`:

```python
from src.export import BaseExporter
from src.models import Document

class CustomExporter(BaseExporter):
    def export(self, document: Document, output_path: str) -> str:
        self.validate_document(document)
        path = self.ensure_output_dir(output_path)

        # Your export logic here

        return str(path)

    def get_extension(self) -> str:
        return ".custom"
```

## Error Handling

All exporters validate documents before export:

```python
from src.export import JSONExporter

try:
    exporter = JSONExporter()
    output = exporter.export(document, "output/doc.json")
except ValueError as e:
    print(f"Invalid document: {e}")
except IOError as e:
    print(f"Export failed: {e}")
```

## Configuration

Exporters can be configured with various options:

```python
# JSON with pretty printing
json_exporter = JSONExporter(indent=4, ensure_ascii=False)

# CSV with custom delimiter
csv_exporter = CSVExporter(delimiter=';', quoting=csv.QUOTE_ALL)

# PDF with custom page size
from reportlab.lib.pagesizes import LETTER
pdf_exporter = PDFExporter(page_size=LETTER)

# HTML without CSS
html_exporter = HTMLExporter(include_css=False)
```

## Complete Example

```python
from src.models import Document, Page, OCRResult, BoundingBox
from src.export import JSONExporter, PDFExporter, WordExporter

# Create sample document
document = Document(
    document_id="doc_001",
    document_type="invoice",
    pages=[
        Page(
            page_number=1,
            width=800,
            height=600,
            ocr_results=[
                OCRResult(
                    text="Sample invoice text",
                    confidence=0.95,
                    bbox=BoundingBox(x1=10, y1=20, x2=100, y2=50)
                )
            ]
        )
    ]
)

# Export to multiple formats
json_exporter = JSONExporter()
json_exporter.export(document, "output/invoice.json")

pdf_exporter = PDFExporter()
pdf_exporter.export(document, "output/invoice.pdf")

word_exporter = WordExporter()
word_exporter.export(document, "output/invoice.docx")

print("Exported to JSON, PDF, and Word formats")
```

## Dependencies

The export module requires:

- `reportlab>=4.0.0` - PDF generation
- `python-docx>=1.1.0` - Word document generation
- `pandas>=2.1.0` - DataFrame operations
- `openpyxl>=3.1.0` - Excel export
- `Pillow>=10.0.0` - Image handling

Install all dependencies:

```bash
pip install -r requirements.txt
```
