"""
Image Preprocessing Package - Image enhancement and preparation for OCR.

This package provides image preprocessing utilities including denoising,
contrast enhancement, deskewing, binarization, and rotation correction.
"""

from src.preprocessing.image_processor import ImagePreprocessor
from src.preprocessing.filters import (
    gaussian_blur,
    median_blur,
    bilateral_filter,
    morphological_opening,
    morphological_closing,
    sharpen,
    unsharp_mask,
)

__all__ = [
    "ImagePreprocessor",
    "gaussian_blur",
    "median_blur",
    "bilateral_filter",
    "morphological_opening",
    "morphological_closing",
    "sharpen",
    "unsharp_mask",
]

__version__ = "1.0.0"
