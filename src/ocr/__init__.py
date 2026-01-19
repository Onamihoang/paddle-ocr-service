"""
OCR Package - Core OCR functionality using PaddleOCR.

This package provides the core OCR engine wrapper and related utilities
for text recognition from images.
"""

from src.ocr.engine import OCREngine, OCRResult, TextBox

__all__ = ["OCREngine", "OCRResult", "TextBox"]

__version__ = "1.0.0"
