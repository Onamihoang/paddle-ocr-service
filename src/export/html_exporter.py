"""HTML exporter for documents."""

from typing import Optional
import logging
from html import escape

from src.export.base_exporter import BaseExporter
from src.models.document import Document
from src.models.layout import LayoutResult, LayoutType

logger = logging.getLogger(__name__)


class HTMLExporter(BaseExporter):
    """Export documents to HTML format."""

    def __init__(self, include_css: bool = True, preserve_layout: bool = False, **kwargs):
        """
        Initialize HTML exporter.

        Args:
            include_css: Whether to include default CSS
            preserve_layout: Whether to preserve exact positioning
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self.include_css = include_css
        self.preserve_layout = preserve_layout

    def export(self, document: Document, output_path: str) -> str:
        """
        Export document to HTML file.

        Args:
            document: Document to export
            output_path: Path to output HTML file

        Returns:
            str: Path to the exported file
        """
        self.validate_document(document)
        path = self.ensure_output_dir(output_path)

        # Generate HTML
        html_content = self._generate_html(document)

        # Write to file
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        logger.info(f"Exported document to HTML: {path}")
        return str(path)

    def _generate_html(self, document: Document) -> str:
        """Generate HTML content from document."""
        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="en">',
            '<head>',
            '    <meta charset="UTF-8">',
            '    <meta name="viewport" content="width=device-width, initial-scale=1.0">',
            f'    <title>Document {document.id}</title>',
        ]

        if self.include_css:
            html_parts.append(self._get_default_css())

        html_parts.extend([
            '</head>',
            '<body>',
            f'    <div class="document" data-type="{document.document_type.value}">',
            f'        <h1>Document: {document.id}</h1>',
            f'        <div class="metadata">',
            f'            <p><strong>Type:</strong> {document.document_type.value}</p>',
            f'            <p><strong>Pages:</strong> {document.total_pages}</p>',
            f'            <p><strong>Confidence:</strong> {document.classification_confidence:.2%}</p>',
            f'        </div>',
        ])

        # Add pages
        for page in document.pages:
            html_parts.extend([
                f'        <div class="page" data-page="{page.page_number}">',
                f'            <h2>Page {page.page_number}</h2>',
                f'            <div class="content">',
            ])

            for result in page.ocr_results:
                confidence_class = 'high' if result.confidence >= 0.8 else 'low'
                html_parts.append(
                    f'                <p class="ocr-text {confidence_class}" '
                    f'data-confidence="{result.confidence:.2f}">{escape(result.original_text)}</p>'
                )

            html_parts.extend([
                '            </div>',
                '        </div>',
            ])

        html_parts.extend([
            '    </div>',
            '</body>',
            '</html>',
        ])

        return '\n'.join(html_parts)

    def _get_default_css(self) -> str:
        """Get default CSS styling."""
        return """
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .document {
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .metadata {
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 4px;
            margin-bottom: 20px;
        }
        .page {
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 2px solid #e9ecef;
        }
        .page:last-child {
            border-bottom: none;
        }
        h1 {
            color: #2c3e50;
            margin-bottom: 20px;
        }
        h2 {
            color: #34495e;
            margin-bottom: 15px;
        }
        .ocr-text {
            line-height: 1.6;
            margin: 10px 0;
        }
        .ocr-text.low {
            color: #e74c3c;
            font-style: italic;
        }
        .ocr-text.high {
            color: #2c3e50;
        }
    </style>"""

    def with_css_positioning(self, layout: LayoutResult) -> str:
        """
        Generate HTML with CSS absolute positioning to preserve layout.

        Args:
            layout: Layout analysis result

        Returns:
            str: HTML content with positioned elements
        """
        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="en">',
            '<head>',
            '    <meta charset="UTF-8">',
            '    <meta name="viewport" content="width=device-width, initial-scale=1.0">',
            '    <title>Document Layout</title>',
            '    <style>',
            '        body { margin: 0; padding: 20px; }',
            f'        .page {{ position: relative; width: {layout.width}px; height: {layout.height}px; border: 1px solid #ccc; margin: 0 auto; background: white; }}',
            '        .element { position: absolute; }',
            '        .text { font-family: Arial, sans-serif; }',
            '        .title { font-weight: bold; font-size: 1.5em; }',
            '        .header { font-weight: bold; font-size: 1.2em; }',
            '    </style>',
            '</head>',
            '<body>',
            '    <div class="page">',
        ]

        for element in layout.elements:
            # Get first point as position (assuming top-left)
            if element.bbox.points:
                x = element.bbox.points[0].x
                y = element.bbox.points[0].y
                width = element.bbox.points[1].x - x if len(element.bbox.points) > 1 else 100
                height = element.bbox.points[2].y - y if len(element.bbox.points) > 2 else 20

                style = f'left: {x}px; top: {y}px; width: {width}px; height: {height}px;'
                element_class = f'element {element.element_type.value}'

                html_parts.append(
                    f'        <div class="{element_class}" style="{style}">'
                    f'{escape(element.text or "")}</div>'
                )

        html_parts.extend([
            '    </div>',
            '</body>',
            '</html>',
        ])

        return '\n'.join(html_parts)

    def get_extension(self) -> str:
        """Get file extension."""
        return ".html"
