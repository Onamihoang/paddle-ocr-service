"""JSON exporter for documents."""

import json
from datetime import datetime
from typing import Any, Dict
import logging

from src.export.base_exporter import BaseExporter
from src.models.document import Document

logger = logging.getLogger(__name__)


class JSONExporter(BaseExporter):
    """Export documents to JSON format."""

    def __init__(self, indent: int = 2, ensure_ascii: bool = False, **kwargs):
        """
        Initialize JSON exporter.

        Args:
            indent: Number of spaces for indentation
            ensure_ascii: Whether to escape non-ASCII characters
            **kwargs: Additional configuration options
        """
        super().__init__(**kwargs)
        self.indent = indent
        self.ensure_ascii = ensure_ascii

    def export(self, document: Document, output_path: str) -> str:
        """
        Export document to JSON file.

        Args:
            document: Document to export
            output_path: Path to output JSON file

        Returns:
            str: Path to the exported file
        """
        self.validate_document(document)
        path = self.ensure_output_dir(output_path)

        # Convert document to dict
        data = self.to_dict(document)

        # Write to file
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=self.indent, ensure_ascii=self.ensure_ascii, default=str)

        logger.info(f"Exported document to JSON: {path}")
        return str(path)

    def to_dict(self, document: Document) -> Dict[str, Any]:
        """
        Convert document to dictionary.

        Args:
            document: Document to convert

        Returns:
            Dict containing document data
        """
        return {
            "document_id": document.id,
            "document_type": document.document_type.value,
            "classification_confidence": document.classification_confidence,
            "created_at": document.created_at.isoformat() if isinstance(document.created_at, datetime) else document.created_at,
            "total_pages": document.total_pages,
            "metadata": document.metadata,
            "pages": [
                {
                    "page_number": page.page_number,
                    "image_path": page.image_path,
                    "width": page.width,
                    "height": page.height,
                    "ocr_results": [
                        {
                            "text": result.original_text,
                            "confidence": result.confidence,
                            "bbox": (lambda x1, y1, x2, y2: {
                                "x1": x1,
                                "y1": y1,
                                "x2": x2,
                                "y2": y2,
                                "width": x2 - x1,
                                "height": y2 - y1,
                            })(*result.bbox.get_rectangle())
                        }
                        for result in page.ocr_results
                    ]
                }
                for page in document.pages
            ]
        }

    def get_extension(self) -> str:
        """Get file extension."""
        return ".json"
