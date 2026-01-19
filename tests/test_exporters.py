"""Tests for export modules."""

import pytest
from pathlib import Path
import tempfile
import json

from src.models import Document, Page, OCRResult, BoundingBox, DocumentType, Point
from src.models.table import TableStructure, TableRow, TableCell
from src.models.layout import LayoutResult, LayoutElement, LayoutType
from src.export import (
    JSONExporter,
    CSVExporter,
    PDFExporter,
    WordExporter,
    HTMLExporter,
    TableExporter,
    BilingualExporter,
    TemplateEngine,
)


def make_bbox(x1, y1, x2, y2):
    """Helper to create a BoundingBox from corner coordinates."""
    return BoundingBox(points=[
        Point(x=x1, y=y1),  # top-left
        Point(x=x2, y=y1),  # top-right
        Point(x=x2, y=y2),  # bottom-right
        Point(x=x1, y=y2),  # bottom-left
    ])


@pytest.fixture
def sample_document():
    """Create a sample document for testing."""
    return Document(
        id="test_doc_001",
        filename="test_invoice.pdf",
        document_type=DocumentType.INVOICE,
        classification_confidence=0.95,
        pages=[
            Page(
                page_number=1,
                width=800,
                height=600,
                ocr_results=[
                    OCRResult(
                        original_text="Sample text 1",
                        confidence=0.95,
                        bbox=make_bbox(10, 20, 100, 50)
                    ),
                    OCRResult(
                        original_text="Sample text 2",
                        confidence=0.87,
                        bbox=make_bbox(10, 60, 100, 90)
                    ),
                ]
            )
        ]
    )


@pytest.fixture
def sample_table():
    """Create a sample table for testing."""
    return TableStructure(
        table_id="table_001",
        num_rows=3,
        num_cols=2,
        rows=[
            TableRow(
                row_index=0,
                cells=[
                    TableCell(row=0, col=0, text="Header 1", is_header=True),
                    TableCell(row=0, col=1, text="Header 2", is_header=True),
                ],
                is_header=True
            ),
            TableRow(
                row_index=1,
                cells=[
                    TableCell(row=1, col=0, text="Data 1"),
                    TableCell(row=1, col=1, text="Data 2"),
                ]
            ),
            TableRow(
                row_index=2,
                cells=[
                    TableCell(row=2, col=0, text="Data 3"),
                    TableCell(row=2, col=1, text="Data 4"),
                ]
            ),
        ]
    )


class TestJSONExporter:
    """Test JSONExporter."""

    def test_export_document(self, sample_document):
        """Test exporting document to JSON."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = JSONExporter()
            output_path = Path(tmpdir) / "test.json"

            result = exporter.export(sample_document, str(output_path))

            assert Path(result).exists()
            with open(result, 'r') as f:
                data = json.load(f)
                assert data["document_id"] == "test_doc_001"
                assert data["document_type"] == "invoice"
                assert len(data["pages"]) == 1

    def test_to_dict(self, sample_document):
        """Test converting document to dict."""
        exporter = JSONExporter()
        data = exporter.to_dict(sample_document)

        assert data["document_id"] == "test_doc_001"
        assert data["total_pages"] == 1
        assert len(data["pages"][0]["ocr_results"]) == 2


class TestCSVExporter:
    """Test CSVExporter."""

    def test_export_document(self, sample_document):
        """Test exporting document to CSV."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = CSVExporter()
            output_path = Path(tmpdir) / "test.csv"

            result = exporter.export(sample_document, str(output_path))

            assert Path(result).exists()
            content = Path(result).read_text()
            assert "page,text,confidence" in content
            assert "Sample text 1" in content

    def test_export_table(self, sample_table):
        """Test exporting table to CSV."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = CSVExporter()
            output_path = Path(tmpdir) / "table.csv"

            result = exporter.export_table(sample_table, str(output_path))

            assert Path(result).exists()
            content = Path(result).read_text()
            assert "Header 1" in content
            assert "Data 1" in content


class TestPDFExporter:
    """Test PDFExporter."""

    def test_export_document(self, sample_document):
        """Test exporting document to PDF."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = PDFExporter()
            output_path = Path(tmpdir) / "test.pdf"

            result = exporter.export(sample_document, str(output_path))

            assert Path(result).exists()
            assert Path(result).stat().st_size > 0


class TestWordExporter:
    """Test WordExporter."""

    def test_export_document(self, sample_document):
        """Test exporting document to Word."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = WordExporter()
            output_path = Path(tmpdir) / "test.docx"

            result = exporter.export(sample_document, str(output_path))

            assert Path(result).exists()
            assert Path(result).stat().st_size > 0


class TestHTMLExporter:
    """Test HTMLExporter."""

    def test_export_document(self, sample_document):
        """Test exporting document to HTML."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = HTMLExporter()
            output_path = Path(tmpdir) / "test.html"

            result = exporter.export(sample_document, str(output_path))

            assert Path(result).exists()
            content = Path(result).read_text()
            assert "<!DOCTYPE html>" in content
            assert "Sample text 1" in content

    def test_export_without_css(self, sample_document):
        """Test exporting without CSS."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = HTMLExporter(include_css=False)
            output_path = Path(tmpdir) / "test.html"

            result = exporter.export(sample_document, str(output_path))

            content = Path(result).read_text()
            assert "<style>" not in content


class TestTableExporter:
    """Test TableExporter."""

    def test_to_dataframe(self, sample_table):
        """Test converting table to DataFrame."""
        exporter = TableExporter()
        df = exporter.to_dataframe(sample_table)

        assert len(df) == 2  # 2 data rows (excluding header)
        assert len(df.columns) == 2
        assert "Header 1" in df.columns

    def test_to_csv(self, sample_table):
        """Test exporting table to CSV."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = TableExporter()
            output_path = Path(tmpdir) / "table.csv"

            result = exporter.to_csv(sample_table, str(output_path))

            assert Path(result).exists()
            content = Path(result).read_text()
            assert "Header 1" in content

    def test_to_excel(self, sample_table):
        """Test exporting table to Excel."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = TableExporter()
            output_path = Path(tmpdir) / "table.xlsx"

            result = exporter.to_excel(sample_table, str(output_path))

            assert Path(result).exists()
            assert Path(result).stat().st_size > 0


class TestBilingualExporter:
    """Test BilingualExporter."""

    def test_export_side_by_side_docx(self, sample_document):
        """Test side-by-side bilingual export."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = BilingualExporter()
            output_path = Path(tmpdir) / "bilingual.docx"

            result = exporter.export_side_by_side(
                original=sample_document,
                translated=sample_document,  # Using same doc for testing
                output_path=str(output_path),
                format="docx"
            )

            assert Path(result).exists()

    def test_export_inline_html(self, sample_document):
        """Test inline bilingual export."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = BilingualExporter()
            output_path = Path(tmpdir) / "bilingual.html"

            result = exporter.export_inline(
                original=sample_document,
                translated=sample_document,
                output_path=str(output_path),
                format="html"
            )

            assert Path(result).exists()
            content = Path(result).read_text()
            assert "Sample text 1" in content


class TestTemplateEngine:
    """Test TemplateEngine."""

    def test_register_and_render(self):
        """Test registering and rendering template."""
        with tempfile.TemporaryDirectory() as tmpdir:
            engine = TemplateEngine(template_dir=tmpdir)

            engine.register_template("test", "Hello $name!")

            result = engine.render("test", {"name": "World"})

            assert result == "Hello World!"

    def test_list_templates(self):
        """Test listing templates."""
        with tempfile.TemporaryDirectory() as tmpdir:
            engine = TemplateEngine(template_dir=tmpdir)
            engine.register_template("template1", "Test")
            engine.register_template("template2", "Test")

            templates = engine.list_templates()

            assert len(templates) >= 2
            assert "template1" in templates

    def test_create_default_templates(self):
        """Test creating default templates."""
        with tempfile.TemporaryDirectory() as tmpdir:
            engine = TemplateEngine(template_dir=tmpdir)
            engine.create_default_templates()

            templates = engine.list_templates()

            assert "simple_text" in templates
            assert "markdown" in templates
            assert "email" in templates

    def test_delete_template(self):
        """Test deleting template."""
        with tempfile.TemporaryDirectory() as tmpdir:
            engine = TemplateEngine(template_dir=tmpdir)
            engine.register_template("to_delete", "Test")

            assert "to_delete" in engine.list_templates()

            result = engine.delete_template("to_delete")

            assert result is True
            assert "to_delete" not in engine.list_templates()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
