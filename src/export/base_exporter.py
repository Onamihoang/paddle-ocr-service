"""Base exporter abstract class."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
import logging

from src.models.document import Document

logger = logging.getLogger(__name__)


class BaseExporter(ABC):
    """Abstract base class for all exporters."""

    def __init__(self, **kwargs):
        """
        Initialize base exporter.

        Args:
            **kwargs: Additional configuration options
        """
        self.config = kwargs

    @abstractmethod
    def export(self, document: Document, output_path: str) -> str:
        """
        Export document to specified format.

        Args:
            document: Document to export
            output_path: Path where exported file should be saved

        Returns:
            str: Path to the exported file

        Raises:
            ValueError: If document is invalid
            IOError: If export fails
        """
        pass

    def validate_document(self, document: Document) -> None:
        """
        Validate document before export.

        Args:
            document: Document to validate

        Raises:
            ValueError: If document is invalid
        """
        if not document:
            raise ValueError("Document cannot be None")

        if not document.pages:
            raise ValueError("Document has no pages")

        logger.debug(f"Document validation passed: {document.id}")

    def ensure_output_dir(self, output_path: str) -> Path:
        """
        Ensure output directory exists.

        Args:
            output_path: Path to output file

        Returns:
            Path: Path object for output file
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def get_extension(self) -> str:
        """
        Get file extension for this exporter.

        Returns:
            str: File extension (e.g., '.json', '.pdf')
        """
        return ""

    def __repr__(self) -> str:
        """String representation."""
        return f"{self.__class__.__name__}(config={self.config})"
