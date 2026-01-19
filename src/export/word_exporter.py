"""Word document exporter."""

from typing import Optional
import logging

from docx import Document as DocxDocument
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

from src.export.base_exporter import BaseExporter
from src.models.document import Document
from src.models.layout import LayoutResult, LayoutType

logger = logging.getLogger(__name__)


class WordExporter(BaseExporter):
    """Export documents to Microsoft Word format."""

    def __init__(self, preserve_formatting: bool = True, **kwargs):
        """
        Initialize Word exporter.

        Args:
            preserve_formatting: Whether to preserve layout formatting
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self.preserve_formatting = preserve_formatting

    def export(self, document: Document, output_path: str) -> str:
        """
        Export document to Word format.

        Args:
            document: Document to export
            output_path: Path to output DOCX file

        Returns:
            str: Path to the exported file
        """
        self.validate_document(document)
        path = self.ensure_output_dir(output_path)

        # Create Word document
        doc = DocxDocument()

        # Set default font
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)

        # Add document metadata
        doc.core_properties.title = f"Document {document.id}"
        doc.core_properties.subject = f"OCR Export - {document.document_type.value}"

        # Add content
        for page in document.pages:
            # Add page header
            doc.add_heading(f'Page {page.page_number}', level=2)

            # Add OCR text
            for result in page.ocr_results:
                if result.original_text.strip():
                    paragraph = doc.add_paragraph(result.original_text)
                    # Add confidence as comment/note if low
                    if result.confidence < 0.8:
                        run = paragraph.runs[0] if paragraph.runs else paragraph.add_run()
                        # Mark low-confidence text
                        run.font.color.rgb = None  # Could add color highlighting

            # Page break after each page (except last)
            if page != document.pages[-1]:
                doc.add_page_break()

        # Save document
        doc.save(str(path))
        logger.info(f"Exported document to Word: {path}")
        return str(path)

    def preserve_layout(self, layout: LayoutResult) -> DocxDocument:
        """
        Create Word document preserving original layout.

        Args:
            layout: Layout analysis result

        Returns:
            DocxDocument: Word document with preserved layout
        """
        doc = DocxDocument()

        # Sort elements by reading order
        sorted_elements = sorted(layout.elements, key=lambda e: e.order)

        for element in sorted_elements:
            if element.element_type == LayoutType.TITLE:
                doc.add_heading(element.text or '', level=1)

            elif element.element_type == LayoutType.HEADER:
                doc.add_heading(element.text or '', level=2)

            elif element.element_type == LayoutType.TEXT:
                doc.add_paragraph(element.text or '')

            elif element.element_type == LayoutType.LIST:
                # Add as bullet list
                doc.add_paragraph(element.text or '', style='List Bullet')

            elif element.element_type == LayoutType.TABLE:
                # Tables would need special handling
                doc.add_paragraph(f"[TABLE: {element.element_id}]")

            elif element.element_type == LayoutType.FIGURE:
                doc.add_paragraph(f"[FIGURE: {element.element_id}]")

        return doc

    def get_extension(self) -> str:
        """Get file extension."""
        return ".docx"
