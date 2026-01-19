"""
Services for PaddleOCR project.

This module provides business logic services for editing OCR results,
managing edit history, and providing suggestions.
"""

from src.services.edit_service import EditService
from src.services.suggestion_service import SuggestionService

__all__ = [
    "EditService",
    "SuggestionService",
]
