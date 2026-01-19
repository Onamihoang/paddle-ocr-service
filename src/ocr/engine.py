"""
OCR Engine - Wrapper for PaddleOCR with async support.

This module provides a comprehensive wrapper around PaddleOCR with support for
multiple languages, GPU acceleration, batch processing, and async operations.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


@dataclass
class TextBox:
    """
    Represents a detected text box in an image.

    Attributes:
        bbox: Bounding box coordinates as [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        text: Recognized text content
        confidence: Confidence score (0.0 to 1.0)
    """
    bbox: List[List[float]]
    text: str
    confidence: float

    @property
    def x_min(self) -> float:
        """Get minimum x coordinate."""
        return min(point[0] for point in self.bbox)

    @property
    def y_min(self) -> float:
        """Get minimum y coordinate."""
        return min(point[1] for point in self.bbox)

    @property
    def x_max(self) -> float:
        """Get maximum x coordinate."""
        return max(point[0] for point in self.bbox)

    @property
    def y_max(self) -> float:
        """Get maximum y coordinate."""
        return max(point[1] for point in self.bbox)

    @property
    def width(self) -> float:
        """Get bounding box width."""
        return self.x_max - self.x_min

    @property
    def height(self) -> float:
        """Get bounding box height."""
        return self.y_max - self.y_min

    @property
    def center(self) -> Tuple[float, float]:
        """Get center point of bounding box."""
        return (
            (self.x_min + self.x_max) / 2,
            (self.y_min + self.y_max) / 2
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "bbox": self.bbox,
            "text": self.text,
            "confidence": self.confidence,
            "x_min": self.x_min,
            "y_min": self.y_min,
            "x_max": self.x_max,
            "y_max": self.y_max,
            "width": self.width,
            "height": self.height,
            "center": self.center,
        }


@dataclass
class OCRResult:
    """
    OCR prediction result containing detected text boxes and metadata.

    Attributes:
        text_boxes: List of detected text boxes
        full_text: Complete text concatenated from all boxes
        image_path: Path to source image
        language: Language used for OCR
        processing_time: Time taken for OCR in seconds
        metadata: Additional metadata dictionary
    """
    text_boxes: List[TextBox] = field(default_factory=list)
    full_text: str = ""
    image_path: Optional[str] = None
    language: str = "en"
    processing_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def num_boxes(self) -> int:
        """Get number of detected text boxes."""
        return len(self.text_boxes)

    @property
    def avg_confidence(self) -> float:
        """Calculate average confidence across all text boxes."""
        if not self.text_boxes:
            return 0.0
        return sum(box.confidence for box in self.text_boxes) / len(self.text_boxes)

    @property
    def min_confidence(self) -> float:
        """Get minimum confidence score."""
        if not self.text_boxes:
            return 0.0
        return min(box.confidence for box in self.text_boxes)

    @property
    def max_confidence(self) -> float:
        """Get maximum confidence score."""
        if not self.text_boxes:
            return 0.0
        return max(box.confidence for box in self.text_boxes)

    def filter_by_confidence(self, threshold: float) -> "OCRResult":
        """
        Filter text boxes by confidence threshold.

        Args:
            threshold: Minimum confidence score (0.0 to 1.0)

        Returns:
            New OCRResult with filtered text boxes
        """
        filtered_boxes = [box for box in self.text_boxes if box.confidence >= threshold]
        filtered_text = " ".join(box.text for box in filtered_boxes)

        return OCRResult(
            text_boxes=filtered_boxes,
            full_text=filtered_text,
            image_path=self.image_path,
            language=self.language,
            processing_time=self.processing_time,
            metadata={**self.metadata, "filtered_threshold": threshold}
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "text_boxes": [box.to_dict() for box in self.text_boxes],
            "full_text": self.full_text,
            "image_path": self.image_path,
            "language": self.language,
            "processing_time": self.processing_time,
            "num_boxes": self.num_boxes,
            "avg_confidence": self.avg_confidence,
            "min_confidence": self.min_confidence,
            "max_confidence": self.max_confidence,
            "metadata": self.metadata,
        }


class OCREngine:
    """
    PaddleOCR Engine wrapper with multi-language support and async capabilities.

    Supports languages: en (English), vi (Vietnamese), ch (Chinese),
    ja (Japanese), ko (Korean).

    Example:
        >>> engine = OCREngine(lang='en', use_gpu=False, confidence_threshold=0.5)
        >>> result = engine.predict('invoice.jpg')
        >>> print(result.full_text)
        >>> print(f"Detected {result.num_boxes} text boxes")

        >>> # Batch processing
        >>> results = engine.batch_predict(['img1.jpg', 'img2.jpg'])

        >>> # Async processing
        >>> result = await engine.async_predict('invoice.jpg')
    """

    SUPPORTED_LANGUAGES = {
        'en': 'en',
        'vi': 'vi',
        'ch': 'ch',
        'ja': 'japan',
        'ko': 'korean',
    }

    def __init__(
        self,
        lang: str = 'en',
        use_gpu: bool = False,
        confidence_threshold: float = 0.5,
        det_model_dir: Optional[str] = None,
        rec_model_dir: Optional[str] = None,
        cls_model_dir: Optional[str] = None,
        show_log: bool = False,
        **kwargs: Any
    ) -> None:
        """
        Initialize OCR Engine.

        Args:
            lang: Language code ('en', 'vi', 'ch', 'ja', 'ko')
            use_gpu: Enable GPU acceleration
            confidence_threshold: Minimum confidence score for text boxes (0.0 to 1.0)
            det_model_dir: Custom detection model directory
            rec_model_dir: Custom recognition model directory
            cls_model_dir: Custom classification model directory
            show_log: Show PaddleOCR logs
            **kwargs: Additional PaddleOCR parameters

        Raises:
            ValueError: If language is not supported
            ImportError: If PaddleOCR is not installed
        """
        if lang not in self.SUPPORTED_LANGUAGES:
            raise ValueError(
                f"Unsupported language: {lang}. "
                f"Supported languages: {', '.join(self.SUPPORTED_LANGUAGES.keys())}"
            )

        self.lang = lang
        self.use_gpu = use_gpu
        self.confidence_threshold = confidence_threshold
        self._ocr_instance: Optional[Any] = None

        # Store initialization parameters for PaddleOCR 3.3+
        # Note: PaddleOCR 3.3+ has simplified API with different parameter names
        self._init_params = {
            'lang': self.SUPPORTED_LANGUAGES[lang],
            'use_textline_orientation': kwargs.pop('use_textline_orientation', kwargs.pop('use_angle_cls', True)),
            'text_detection_model_dir': det_model_dir,
            'text_recognition_model_dir': rec_model_dir,
            'textline_orientation_model_dir': cls_model_dir,
        }

        # Add any additional kwargs that are valid for PaddleOCR 3.3+
        valid_params = [
            'text_det_limit_side_len', 'text_det_limit_type', 'text_det_thresh',
            'text_det_box_thresh', 'text_det_unclip_ratio', 'text_rec_score_thresh',
            'return_word_box', 'ocr_version'
        ]
        for key in valid_params:
            if key in kwargs:
                self._init_params[key] = kwargs.pop(key)

        # Remove None values
        self._init_params = {k: v for k, v in self._init_params.items() if v is not None}

        logger.info(
            f"Initializing OCREngine with lang={lang}, use_gpu={use_gpu}, "
            f"confidence_threshold={confidence_threshold}"
        )

    @property
    def ocr(self) -> Any:
        """
        Lazy initialization of PaddleOCR instance.

        Returns:
            PaddleOCR instance

        Raises:
            ImportError: If PaddleOCR is not installed
        """
        if self._ocr_instance is None:
            try:
                from paddleocr import PaddleOCR
            except ImportError as e:
                raise ImportError(
                    "PaddleOCR is not installed. "
                    "Install it with: pip install paddleocr"
                ) from e

            self._ocr_instance = PaddleOCR(**self._init_params)
            logger.debug("PaddleOCR instance created successfully")

        return self._ocr_instance

    def _validate_image_path(self, image_path: Union[str, Path]) -> Path:
        """
        Validate image path exists and is readable.

        Args:
            image_path: Path to image file

        Returns:
            Validated Path object

        Raises:
            FileNotFoundError: If image file doesn't exist
            ValueError: If path is not a file
        """
        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        if not path.is_file():
            raise ValueError(f"Path is not a file: {image_path}")

        return path

    def _parse_ocr_result(
        self,
        raw_result: List[Tuple[List[List[float]], Tuple[str, float]]],
        image_path: Optional[str],
        processing_time: float
    ) -> OCRResult:
        """
        Parse raw PaddleOCR result into OCRResult object.

        Args:
            raw_result: Raw result from PaddleOCR
            image_path: Source image path
            processing_time: Processing time in seconds

        Returns:
            Structured OCRResult object
        """
        text_boxes = []
        full_text_parts = []

        if raw_result is None or len(raw_result) == 0:
            logger.warning("Empty OCR result received")
            return OCRResult(
                image_path=str(image_path) if image_path else None,
                language=self.lang,
                processing_time=processing_time
            )

        for detection in raw_result:
            bbox, (text, confidence) = detection

            # Filter by confidence threshold
            if confidence < self.confidence_threshold:
                logger.debug(
                    f"Skipping text box with low confidence: "
                    f"{confidence:.2f} < {self.confidence_threshold}"
                )
                continue

            text_box = TextBox(
                bbox=bbox,
                text=text,
                confidence=float(confidence)
            )
            text_boxes.append(text_box)
            full_text_parts.append(text)

        full_text = " ".join(full_text_parts)

        return OCRResult(
            text_boxes=text_boxes,
            full_text=full_text,
            image_path=str(image_path) if image_path else None,
            language=self.lang,
            processing_time=processing_time,
            metadata={
                "confidence_threshold": self.confidence_threshold,
                "use_gpu": self.use_gpu,
            }
        )

    def _parse_ocr_result_v3(
        self,
        raw_result: Dict[str, Any],
        image_path: Optional[str],
        processing_time: float
    ) -> OCRResult:
        """
        Parse PaddleOCR 3.3+ result format into OCRResult object.

        Args:
            raw_result: Raw result from PaddleOCR predict()
            image_path: Source image path
            processing_time: Processing time in seconds

        Returns:
            Structured OCRResult object
        """
        text_boxes = []
        full_text_parts = []

        if raw_result is None:
            logger.warning("Empty OCR result received")
            return OCRResult(
                image_path=str(image_path) if image_path else None,
                language=self.lang,
                processing_time=processing_time
            )

        # PaddleOCR 3.3+ returns dict-like object
        rec_texts = raw_result.get('rec_texts', []) if isinstance(raw_result, dict) else getattr(raw_result, 'rec_texts', [])
        rec_scores = raw_result.get('rec_scores', []) if isinstance(raw_result, dict) else getattr(raw_result, 'rec_scores', [])
        dt_polys = raw_result.get('dt_polys', []) if isinstance(raw_result, dict) else getattr(raw_result, 'dt_polys', [])

        if not rec_texts:
            logger.warning("No text detected in image")
            return OCRResult(
                image_path=str(image_path) if image_path else None,
                language=self.lang,
                processing_time=processing_time
            )

        for i, (text, score, bbox) in enumerate(zip(rec_texts, rec_scores, dt_polys)):
            confidence = float(score)

            # Filter by confidence threshold
            if confidence < self.confidence_threshold:
                logger.debug(
                    f"Skipping text box with low confidence: "
                    f"{confidence:.2f} < {self.confidence_threshold}"
                )
                continue

            # Convert bbox to list of lists format
            if hasattr(bbox, 'tolist'):
                bbox = bbox.tolist()

            text_box = TextBox(
                bbox=bbox,
                text=text,
                confidence=confidence
            )
            text_boxes.append(text_box)
            full_text_parts.append(text)

        full_text = " ".join(full_text_parts)

        return OCRResult(
            text_boxes=text_boxes,
            full_text=full_text,
            image_path=str(image_path) if image_path else None,
            language=self.lang,
            processing_time=processing_time,
            metadata={
                "confidence_threshold": self.confidence_threshold,
                "use_gpu": self.use_gpu,
                "paddleocr_version": "3.3+"
            }
        )

    def predict(self, image_path: Union[str, Path]) -> OCRResult:
        """
        Perform OCR on a single image.

        Args:
            image_path: Path to image file

        Returns:
            OCRResult containing detected text and metadata

        Raises:
            FileNotFoundError: If image file doesn't exist
            ValueError: If image cannot be processed

        Example:
            >>> engine = OCREngine(lang='en')
            >>> result = engine.predict('invoice.jpg')
            >>> print(result.full_text)
            >>> for box in result.text_boxes:
            ...     print(f"{box.text} (confidence: {box.confidence:.2f})")
        """
        import time

        path = self._validate_image_path(image_path)
        logger.info(f"Processing image: {path}")

        start_time = time.time()

        try:
            # PaddleOCR 3.3+ uses predict() method
            # Returns dict with keys: rec_texts, rec_scores, dt_polys, etc.
            raw_result = self.ocr.predict(str(path))

            processing_time = time.time() - start_time

            result = self._parse_ocr_result_v3(raw_result, str(path), processing_time)

            logger.info(
                f"OCR completed in {processing_time:.2f}s. "
                f"Detected {result.num_boxes} text boxes "
                f"(avg confidence: {result.avg_confidence:.2f})"
            )

            return result

        except Exception as e:
            logger.error(f"OCR prediction failed for {path}: {e}")
            raise ValueError(f"Failed to process image {path}: {e}") from e

    def batch_predict(
        self,
        image_paths: List[Union[str, Path]],
        max_workers: Optional[int] = None
    ) -> List[OCRResult]:
        """
        Perform OCR on multiple images in batch.

        Args:
            image_paths: List of image file paths
            max_workers: Maximum number of concurrent workers (None for auto)

        Returns:
            List of OCRResult objects

        Example:
            >>> engine = OCREngine(lang='en')
            >>> results = engine.batch_predict(['img1.jpg', 'img2.jpg'])
            >>> for i, result in enumerate(results):
            ...     print(f"Image {i+1}: {result.num_boxes} text boxes")
        """
        logger.info(f"Batch processing {len(image_paths)} images")

        results = []
        for image_path in image_paths:
            try:
                result = self.predict(image_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {image_path}: {e}")
                # Add empty result for failed images
                results.append(
                    OCRResult(
                        image_path=str(image_path),
                        language=self.lang,
                        metadata={"error": str(e)}
                    )
                )

        logger.info(f"Batch processing completed. Processed {len(results)} images")
        return results

    async def async_predict(self, image_path: Union[str, Path]) -> OCRResult:
        """
        Perform OCR asynchronously on a single image.

        Args:
            image_path: Path to image file

        Returns:
            OCRResult containing detected text and metadata

        Example:
            >>> engine = OCREngine(lang='en')
            >>> result = await engine.async_predict('invoice.jpg')
            >>> print(result.full_text)
        """
        logger.debug(f"Async OCR prediction for: {image_path}")

        # Run blocking OCR in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self.predict, image_path)

        return result

    async def async_batch_predict(
        self,
        image_paths: List[Union[str, Path]],
        max_concurrent: int = 4
    ) -> List[OCRResult]:
        """
        Perform OCR asynchronously on multiple images with concurrency control.

        Args:
            image_paths: List of image file paths
            max_concurrent: Maximum number of concurrent operations

        Returns:
            List of OCRResult objects

        Example:
            >>> engine = OCREngine(lang='en')
            >>> results = await engine.async_batch_predict(['img1.jpg', 'img2.jpg'])
        """
        logger.info(
            f"Async batch processing {len(image_paths)} images "
            f"(max_concurrent={max_concurrent})"
        )

        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_with_semaphore(path: Union[str, Path]) -> OCRResult:
            async with semaphore:
                return await self.async_predict(path)

        tasks = [process_with_semaphore(path) for path in image_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions in results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Failed to process {image_paths[i]}: {result}")
                final_results.append(
                    OCRResult(
                        image_path=str(image_paths[i]),
                        language=self.lang,
                        metadata={"error": str(result)}
                    )
                )
            else:
                final_results.append(result)

        return final_results

    def __repr__(self) -> str:
        """String representation of OCREngine."""
        return (
            f"OCREngine(lang='{self.lang}', use_gpu={self.use_gpu}, "
            f"confidence_threshold={self.confidence_threshold})"
        )
