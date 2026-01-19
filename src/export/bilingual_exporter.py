"""Bilingual exporter for side-by-side or inline translations."""

import logging
from pathlib import Path
from typing import Dict, List, Optional

from docx import Document as DocxDocument
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from src.models.document import Document

logger = logging.getLogger(__name__)


class BilingualExporter:
    """Export documents with original and translated text."""

    def __init__(self, **kwargs):
        """
        Initialize bilingual exporter.

        Args:
            **kwargs: Additional configuration options
        """
        self.config = kwargs

    def export_side_by_side(
        self,
        original: Document,
        translated: Document,
        output_path: str,
        format: str = 'docx'
    ) -> str:
        """
        Export original and translated text side by side.

        Args:
            original: Original document
            translated: Translated document
            output_path: Path to output file
            format: Output format ('docx', 'html', 'pdf')

        Returns:
            str: Path to the exported file
        """
        if format == 'docx':
            return self._export_docx_side_by_side(original, translated, output_path)
        elif format == 'html':
            return self._export_html_side_by_side(original, translated, output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def export_inline(
        self,
        original: Document,
        translated: Document,
        output_path: str,
        format: str = 'docx'
    ) -> str:
        """
        Export with translated text inline below original.

        Args:
            original: Original document
            translated: Translated document
            output_path: Path to output file
            format: Output format ('docx', 'html')

        Returns:
            str: Path to the exported file
        """
        if format == 'docx':
            return self._export_docx_inline(original, translated, output_path)
        elif format == 'html':
            return self._export_html_inline(original, translated, output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _export_docx_side_by_side(
        self,
        original: Document,
        translated: Document,
        output_path: str
    ) -> str:
        """Export to Word document with side-by-side layout."""
        doc = DocxDocument()

        # Add title
        title = doc.add_heading('Bilingual Document', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for page_num in range(min(original.total_pages, translated.total_pages)):
            orig_page = original.pages[page_num]
            trans_page = translated.pages[page_num]

            # Page header
            doc.add_heading(f'Page {page_num + 1}', level=2)

            # Create table for side-by-side layout
            table = doc.add_table(rows=1, cols=2)
            table.style = 'Light Grid Accent 1'

            # Header row
            header_cells = table.rows[0].cells
            header_cells[0].text = 'Original'
            header_cells[1].text = 'Translation'

            # Make header bold
            for cell in header_cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.bold = True

            # Add content rows
            max_results = max(len(orig_page.ocr_results), len(trans_page.ocr_results))

            for i in range(max_results):
                row_cells = table.add_row().cells

                # Original text
                if i < len(orig_page.ocr_results):
                    row_cells[0].text = orig_page.ocr_results[i].original_text

                # Translated text
                if i < len(trans_page.ocr_results):
                    row_cells[1].text = trans_page.ocr_results[i].original_text

            # Page break except for last page
            if page_num < min(original.total_pages, translated.total_pages) - 1:
                doc.add_page_break()

        # Save document
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        doc.save(output_path)

        logger.info(f"Exported side-by-side bilingual document: {output_path}")
        return output_path

    def _export_docx_inline(
        self,
        original: Document,
        translated: Document,
        output_path: str
    ) -> str:
        """Export to Word document with inline translations."""
        doc = DocxDocument()

        # Add title
        title = doc.add_heading('Bilingual Document (Inline)', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for page_num in range(min(original.total_pages, translated.total_pages)):
            orig_page = original.pages[page_num]
            trans_page = translated.pages[page_num]

            # Page header
            doc.add_heading(f'Page {page_num + 1}', level=2)

            # Add content with translations inline
            max_results = max(len(orig_page.ocr_results), len(trans_page.ocr_results))

            for i in range(max_results):
                # Original text
                if i < len(orig_page.ocr_results):
                    p_orig = doc.add_paragraph()
                    run_orig = p_orig.add_run(orig_page.ocr_results[i].original_text)
                    run_orig.font.size = Pt(11)

                # Translated text (slightly smaller, italic)
                if i < len(trans_page.ocr_results):
                    p_trans = doc.add_paragraph()
                    run_trans = p_trans.add_run(trans_page.ocr_results[i].original_text)
                    run_trans.font.size = Pt(10)
                    run_trans.font.italic = True
                    run_trans.font.color.rgb = RGBColor(64, 64, 64)

                # Add spacing
                doc.add_paragraph()

            # Page break except for last page
            if page_num < min(original.total_pages, translated.total_pages) - 1:
                doc.add_page_break()

        # Save document
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        doc.save(output_path)

        logger.info(f"Exported inline bilingual document: {output_path}")
        return output_path

    def _export_html_side_by_side(
        self,
        original: Document,
        translated: Document,
        output_path: str
    ) -> str:
        """Export to HTML with side-by-side layout."""
        from html import escape

        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="en">',
            '<head>',
            '    <meta charset="UTF-8">',
            '    <title>Bilingual Document</title>',
            '    <style>',
            '        body { font-family: Arial, sans-serif; max-width: 1400px; margin: 0 auto; padding: 20px; }',
            '        .page { margin-bottom: 40px; }',
            '        table { width: 100%; border-collapse: collapse; }',
            '        th, td { border: 1px solid #ddd; padding: 12px; vertical-align: top; }',
            '        th { background-color: #f2f2f2; font-weight: bold; }',
            '        .original { width: 50%; }',
            '        .translation { width: 50%; }',
            '    </style>',
            '</head>',
            '<body>',
            '    <h1>Bilingual Document</h1>',
        ]

        for page_num in range(min(original.total_pages, translated.total_pages)):
            orig_page = original.pages[page_num]
            trans_page = translated.pages[page_num]

            html_parts.append(f'    <div class="page">')
            html_parts.append(f'        <h2>Page {page_num + 1}</h2>')
            html_parts.append('        <table>')
            html_parts.append('            <tr><th>Original</th><th>Translation</th></tr>')

            max_results = max(len(orig_page.ocr_results), len(trans_page.ocr_results))

            for i in range(max_results):
                html_parts.append('            <tr>')

                # Original
                orig_text = orig_page.ocr_results[i].original_text if i < len(orig_page.ocr_results) else ''
                html_parts.append(f'                <td class="original">{escape(orig_text)}</td>')

                # Translation
                trans_text = trans_page.ocr_results[i].original_text if i < len(trans_page.ocr_results) else ''
                html_parts.append(f'                <td class="translation">{escape(trans_text)}</td>')

                html_parts.append('            </tr>')

            html_parts.append('        </table>')
            html_parts.append('    </div>')

        html_parts.extend([
            '</body>',
            '</html>',
        ])

        # Write file
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(html_parts))

        logger.info(f"Exported HTML side-by-side bilingual document: {output_path}")
        return output_path

    def _export_html_inline(
        self,
        original: Document,
        translated: Document,
        output_path: str
    ) -> str:
        """Export to HTML with inline translations."""
        from html import escape

        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="en">',
            '<head>',
            '    <meta charset="UTF-8">',
            '    <title>Bilingual Document (Inline)</title>',
            '    <style>',
            '        body { font-family: Arial, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }',
            '        .original { font-size: 16px; margin-bottom: 5px; }',
            '        .translation { font-size: 14px; color: #444; font-style: italic; margin-bottom: 20px; }',
            '    </style>',
            '</head>',
            '<body>',
            '    <h1>Bilingual Document (Inline)</h1>',
        ]

        for page_num in range(min(original.total_pages, translated.total_pages)):
            orig_page = original.pages[page_num]
            trans_page = translated.pages[page_num]

            html_parts.append(f'    <h2>Page {page_num + 1}</h2>')

            max_results = max(len(orig_page.ocr_results), len(trans_page.ocr_results))

            for i in range(max_results):
                if i < len(orig_page.ocr_results):
                    html_parts.append(f'    <p class="original">{escape(orig_page.ocr_results[i].original_text)}</p>')
                if i < len(trans_page.ocr_results):
                    html_parts.append(f'    <p class="translation">{escape(trans_page.ocr_results[i].original_text)}</p>')

        html_parts.extend([
            '</body>',
            '</html>',
        ])

        # Write file
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(html_parts))

        logger.info(f"Exported HTML inline bilingual document: {output_path}")
        return output_path
