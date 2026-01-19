"""
FastAPI backend for PaddleOCR service.

This module provides a RESTful API for OCR processing, batch operations,
and result editing capabilities.
"""

__version__ = "1.0.0"
__author__ = "PaddleOCR Team"

from .main import app

__all__ = ["app"]
