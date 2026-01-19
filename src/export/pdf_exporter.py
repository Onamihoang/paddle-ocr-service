"""PDF exporter for creating searchable PDFs."""

from typing import Optional
import logging
from pathlib import Path

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image

from src.export.base_exporter import BaseExporter
from src.models.document import Document

logger = logging.getLogger(__name__)


class PDFExporter(BaseExporter):
    """Export documents to searchable PDF format."""

    def __init__(self, page_size: tuple = A4, **kwargs):
        """
        Initialize PDF exporter.

        Args:
            page_size: PDF page size (default: A4)
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self.page_size = page_size

    def export(self, document: Document, output_path: str) -> str:
        """
        Export document to searchable PDF.

        Args:
            document: Document to export
            output_path: Path to output PDF file

        Returns:
            str: Path to the exported file
        """
        self.validate_document(document)
        path = self.ensure_output_dir(output_path)

        # Create PDF
        c = canvas.Canvas(str(path), pagesize=self.page_size)

        for page in document.pages:
            if page.image_path and Path(page.image_path).exists():
                # Add image with OCR text overlay
                self._add_page_with_image(c, page)
            else:
                # Add text-only page
                self._add_text_page(c, page)

            c.showPage()

        c.save()
        logger.info(f"Exported document to PDF: {path}")
        return str(path)

    def _add_page_with_image(self, c: canvas.Canvas, page) -> None:
        """Add page with background image and text overlay."""
        # Load image
        img = Image.open(page.image_path)
        img_width, img_height = img.size

        # Calculate scaling to fit page
        page_width, page_height = self.page_size
        scale = min(page_width / img_width, page_height / img_height)

        # Draw image
        c.drawImage(
            page.image_path,
            0,
            0,
            width=img_width * scale,
            height=img_height * scale,
            preserveAspectRatio=True
        )

        # Add invisible text overlay for searchability
        c.setFillColorRGB(0, 0, 0, alpha=0)  # Transparent text
        c.setFont("Helvetica", 10)

        for result in page.ocr_results:
            # Scale coordinates
            x = result.bbox.x1 * scale
            y = (img_height - result.bbox.y2) * scale  # PDF coords are bottom-up

            c.drawString(x, y, result.original_text)

    def _add_text_page(self, c: canvas.Canvas, page) -> None:
        """Add text-only page."""
        page_width, page_height = self.page_size
        c.setFont("Helvetica", 12)

        y_position = page_height - 50
        for result in page.ocr_results:
            if y_position < 50:
                c.showPage()
                y_position = page_height - 50

            c.drawString(50, y_position, result.original_text)
            y_position -= 20

    def create_searchable_pdf(self, image_path: str, ocr_results: list) -> bytes:
        """
        Create searchable PDF from single image and OCR results.

        Args:
            image_path: Path to source image
            ocr_results: List of OCR results

        Returns:
            bytes: PDF content as bytes
        """
        from io import BytesIO

        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=self.page_size)

        # Load and add image
        img = Image.open(image_path)
        img_width, img_height = img.size

        page_width, page_height = self.page_size
        scale = min(page_width / img_width, page_height / img_height)

        c.drawImage(
            image_path,
            0,
            0,
            width=img_width * scale,
            height=img_height * scale,
            preserveAspectRatio=True
        )

        # Add text overlay
        c.setFillColorRGB(0, 0, 0, alpha=0)
        c.setFont("Helvetica", 10)

        for result in ocr_results:
            x = result.bbox.x1 * scale
            y = (img_height - result.bbox.y2) * scale
            c.drawString(x, y, result.original_text)

        c.save()
        return buffer.getvalue()

    def get_extension(self) -> str:
        """Get file extension."""
        return ".pdf"
