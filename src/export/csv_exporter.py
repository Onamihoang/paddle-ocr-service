"""CSV exporter for documents and tables."""

import csv
from typing import List, Dict, Any
import logging

from src.export.base_exporter import BaseExporter
from src.models.document import Document
from src.models.table import TableStructure

logger = logging.getLogger(__name__)


class CSVExporter(BaseExporter):
    """Export documents and tables to CSV format."""

    def __init__(self, delimiter: str = ',', quoting: int = csv.QUOTE_MINIMAL, **kwargs):
        """
        Initialize CSV exporter.

        Args:
            delimiter: CSV delimiter character
            quoting: CSV quoting style
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self.delimiter = delimiter
        self.quoting = quoting

    def export(self, document: Document, output_path: str) -> str:
        """
        Export document to CSV file.

        Exports OCR results with text, confidence, and bounding box info.

        Args:
            document: Document to export
            output_path: Path to output CSV file

        Returns:
            str: Path to the exported file
        """
        self.validate_document(document)
        path = self.ensure_output_dir(output_path)

        # Prepare rows
        rows = []
        headers = ['page', 'text', 'confidence', 'x1', 'y1', 'x2', 'y2', 'width', 'height']

        for page in document.pages:
            for result in page.ocr_results:
                x1, y1, x2, y2 = result.bbox.get_rectangle()
                rows.append({
                    'page': page.page_number,
                    'text': result.original_text,
                    'confidence': result.confidence,
                    'x1': x1,
                    'y1': y1,
                    'x2': x2,
                    'y2': y2,
                    'width': x2 - x1,
                    'height': y2 - y1,
                })

        # Write to file
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(
                f,
                fieldnames=headers,
                delimiter=self.delimiter,
                quoting=self.quoting
            )
            writer.writeheader()
            writer.writerows(rows)

        logger.info(f"Exported document to CSV: {path}")
        return str(path)

    def export_table(self, table: TableStructure, output_path: str) -> str:
        """
        Export table structure to CSV file.

        Args:
            table: Table to export
            output_path: Path to output CSV file

        Returns:
            str: Path to the exported file
        """
        if not table.rows:
            raise ValueError("Table has no rows")

        path = self.ensure_output_dir(output_path)

        # Convert table to 2D array
        data = table.to_2d_array()

        # Write to file
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, delimiter=self.delimiter, quoting=self.quoting)
            writer.writerows(data)

        logger.info(f"Exported table to CSV: {path}")
        return str(path)

    def get_extension(self) -> str:
        """Get file extension."""
        return ".csv"
