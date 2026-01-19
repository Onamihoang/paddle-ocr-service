"""
Unit tests for OCR Engine.

Tests the OCREngine class functionality including prediction,
batch processing, and async operations.
"""

import asyncio
import tempfile
from pathlib import Path
from typing import Any, List, Tuple
from unittest.mock import MagicMock, Mock, patch

import numpy as np
import pytest
from PIL import Image

from src.ocr.engine import OCREngine, OCRResult, TextBox


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_paddleocr():
    """Mock PaddleOCR instance."""
    with patch('paddleocr.PaddleOCR') as mock:
        instance = MagicMock()
        mock.return_value = instance
        yield instance


@pytest.fixture
def sample_image_path(tmp_path: Path) -> Path:
    """Create a temporary sample image file."""
    image_path = tmp_path / "test_image.jpg"

    # Create a simple test image
    img = Image.new('RGB', (100, 50), color='white')
    img.save(image_path)

    return image_path


@pytest.fixture
def sample_ocr_result() -> dict:
    """Sample OCR result in PaddleOCR 3.3+ format."""
    return {
        'rec_texts': ['Hello World', 'Test Text'],
        'rec_scores': [0.95, 0.87],
        'dt_polys': [
            [[10.0, 10.0], [90.0, 10.0], [90.0, 30.0], [10.0, 30.0]],
            [[10.0, 35.0], [90.0, 35.0], [90.0, 45.0], [10.0, 45.0]],
        ]
    }


@pytest.fixture
def ocr_engine(mock_paddleocr):
    """Create OCREngine instance with mocked PaddleOCR."""
    return OCREngine(lang='en', use_gpu=False, confidence_threshold=0.5)


# ============================================================================
# TextBox Tests
# ============================================================================

class TestTextBox:
    """Tests for TextBox dataclass."""

    def test_textbox_creation(self):
        """Test TextBox initialization."""
        bbox = [[10.0, 20.0], [50.0, 20.0], [50.0, 40.0], [10.0, 40.0]]
        text = "Test"
        confidence = 0.95

        box = TextBox(bbox=bbox, text=text, confidence=confidence)

        assert box.bbox == bbox
        assert box.text == text
        assert box.confidence == confidence

    def test_textbox_properties(self):
        """Test TextBox computed properties."""
        bbox = [[10.0, 20.0], [50.0, 20.0], [50.0, 40.0], [10.0, 40.0]]
        box = TextBox(bbox=bbox, text="Test", confidence=0.95)

        assert box.x_min == 10.0
        assert box.x_max == 50.0
        assert box.y_min == 20.0
        assert box.y_max == 40.0
        assert box.width == 40.0
        assert box.height == 20.0
        assert box.center == (30.0, 30.0)

    def test_textbox_to_dict(self):
        """Test TextBox conversion to dictionary."""
        bbox = [[10.0, 20.0], [50.0, 20.0], [50.0, 40.0], [10.0, 40.0]]
        box = TextBox(bbox=bbox, text="Test", confidence=0.95)

        result = box.to_dict()

        assert result['bbox'] == bbox
        assert result['text'] == "Test"
        assert result['confidence'] == 0.95
        assert result['width'] == 40.0
        assert result['height'] == 20.0


# ============================================================================
# OCRResult Tests
# ============================================================================

class TestOCRResult:
    """Tests for OCRResult dataclass."""

    def test_ocrresult_creation(self):
        """Test OCRResult initialization."""
        text_boxes = [
            TextBox([[0, 0], [10, 0], [10, 10], [0, 10]], "Hello", 0.9),
            TextBox([[0, 15], [10, 15], [10, 25], [0, 25]], "World", 0.85),
        ]

        result = OCRResult(
            text_boxes=text_boxes,
            full_text="Hello World",
            language="en",
            processing_time=1.5
        )

        assert len(result.text_boxes) == 2
        assert result.full_text == "Hello World"
        assert result.language == "en"
        assert result.processing_time == 1.5

    def test_ocrresult_properties(self):
        """Test OCRResult computed properties."""
        text_boxes = [
            TextBox([[0, 0], [10, 0], [10, 10], [0, 10]], "Hello", 0.9),
            TextBox([[0, 15], [10, 15], [10, 25], [0, 25]], "World", 0.8),
        ]

        result = OCRResult(text_boxes=text_boxes, full_text="Hello World")

        assert result.num_boxes == 2
        assert abs(result.avg_confidence - 0.85) < 0.0001  # floating point comparison
        assert result.min_confidence == 0.8
        assert result.max_confidence == 0.9

    def test_ocrresult_empty(self):
        """Test OCRResult with no text boxes."""
        result = OCRResult()

        assert result.num_boxes == 0
        assert result.avg_confidence == 0.0
        assert result.min_confidence == 0.0
        assert result.max_confidence == 0.0

    def test_filter_by_confidence(self):
        """Test filtering text boxes by confidence threshold."""
        text_boxes = [
            TextBox([[0, 0], [10, 0], [10, 10], [0, 10]], "High", 0.9),
            TextBox([[0, 15], [10, 15], [10, 25], [0, 25]], "Low", 0.4),
            TextBox([[0, 30], [10, 30], [10, 40], [0, 40]], "Medium", 0.7),
        ]

        result = OCRResult(text_boxes=text_boxes, full_text="High Low Medium")
        filtered = result.filter_by_confidence(0.6)

        assert filtered.num_boxes == 2
        assert "High" in filtered.full_text
        assert "Medium" in filtered.full_text
        assert "Low" not in filtered.full_text

    def test_ocrresult_to_dict(self):
        """Test OCRResult conversion to dictionary."""
        text_boxes = [
            TextBox([[0, 0], [10, 0], [10, 10], [0, 10]], "Test", 0.9),
        ]

        result = OCRResult(
            text_boxes=text_boxes,
            full_text="Test",
            language="en"
        )

        result_dict = result.to_dict()

        assert 'text_boxes' in result_dict
        assert 'full_text' in result_dict
        assert 'language' in result_dict
        assert 'num_boxes' in result_dict
        assert result_dict['num_boxes'] == 1


# ============================================================================
# OCREngine Tests
# ============================================================================

class TestOCREngine:
    """Tests for OCREngine class."""

    def test_engine_initialization(self, mock_paddleocr):
        """Test OCREngine initialization."""
        engine = OCREngine(lang='en', use_gpu=False, confidence_threshold=0.7)

        assert engine.lang == 'en'
        assert engine.use_gpu is False
        assert engine.confidence_threshold == 0.7

    def test_engine_initialization_with_custom_models(self, mock_paddleocr):
        """Test OCREngine initialization with custom model paths."""
        engine = OCREngine(
            lang='en',
            det_model_dir='/path/to/det',
            rec_model_dir='/path/to/rec',
            cls_model_dir='/path/to/cls'
        )

        # PaddleOCR 3.3+ uses different parameter names
        assert engine._init_params['text_detection_model_dir'] == '/path/to/det'
        assert engine._init_params['text_recognition_model_dir'] == '/path/to/rec'
        assert engine._init_params['textline_orientation_model_dir'] == '/path/to/cls'

    def test_unsupported_language(self):
        """Test initialization with unsupported language."""
        with pytest.raises(ValueError, match="Unsupported language"):
            OCREngine(lang='unsupported')

    def test_supported_languages(self):
        """Test all supported languages can be initialized."""
        languages = ['en', 'vi', 'ch', 'ja', 'ko']

        for lang in languages:
            with patch('paddleocr.PaddleOCR'):
                engine = OCREngine(lang=lang)
                assert engine.lang == lang

    def test_lazy_ocr_initialization(self, mock_paddleocr):
        """Test that PaddleOCR is lazily initialized."""
        engine = OCREngine(lang='en')

        # PaddleOCR should not be called yet
        assert engine._ocr_instance is None

        # Access ocr property
        _ = engine.ocr

        # Now it should be initialized
        assert engine._ocr_instance is not None

    def test_validate_image_path(self, ocr_engine, sample_image_path):
        """Test image path validation."""
        # Valid path
        path = ocr_engine._validate_image_path(sample_image_path)
        assert path.exists()

        # Non-existent path
        with pytest.raises(FileNotFoundError):
            ocr_engine._validate_image_path("/non/existent/path.jpg")

    def test_predict_success(
        self,
        ocr_engine,
        sample_image_path,
        sample_ocr_result
    ):
        """Test successful OCR prediction."""
        # Mock OCR result - PaddleOCR 3.3+ uses predict() method
        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = sample_ocr_result

        result = ocr_engine.predict(sample_image_path)

        assert isinstance(result, OCRResult)
        assert result.num_boxes == 2
        assert "Hello World" in result.full_text
        assert "Test Text" in result.full_text
        assert result.language == 'en'
        assert result.processing_time > 0

    def test_predict_with_confidence_filtering(
        self,
        ocr_engine,
        sample_image_path
    ):
        """Test prediction with confidence threshold filtering."""
        # Create result with varying confidence levels - PaddleOCR 3.3+ format
        mock_result = {
            'rec_texts': ['High Confidence', 'Low Confidence'],
            'rec_scores': [0.95, 0.3],
            'dt_polys': [
                [[10.0, 10.0], [90.0, 10.0], [90.0, 30.0], [10.0, 30.0]],
                [[10.0, 35.0], [90.0, 35.0], [90.0, 45.0], [10.0, 45.0]],
            ]
        }

        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = mock_result
        ocr_engine.confidence_threshold = 0.5

        result = ocr_engine.predict(sample_image_path)

        # Only high confidence text should be included
        assert result.num_boxes == 1
        assert "High Confidence" in result.full_text
        assert "Low Confidence" not in result.full_text

    def test_predict_empty_result(self, ocr_engine, sample_image_path):
        """Test prediction with empty OCR result."""
        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = {
            'rec_texts': [],
            'rec_scores': [],
            'dt_polys': []
        }

        result = ocr_engine.predict(sample_image_path)

        assert result.num_boxes == 0
        assert result.full_text == ""

    def test_predict_file_not_found(self, ocr_engine):
        """Test prediction with non-existent file."""
        with pytest.raises(FileNotFoundError):
            ocr_engine.predict("/non/existent/image.jpg")

    def test_batch_predict(
        self,
        ocr_engine,
        tmp_path,
        sample_ocr_result
    ):
        """Test batch prediction."""
        # Create multiple test images
        image_paths = []
        for i in range(3):
            img_path = tmp_path / f"test_{i}.jpg"
            img = Image.new('RGB', (100, 50), color='white')
            img.save(img_path)
            image_paths.append(img_path)

        # Mock OCR results - PaddleOCR 3.3+ format
        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = sample_ocr_result

        results = ocr_engine.batch_predict(image_paths)

        assert len(results) == 3
        for result in results:
            assert isinstance(result, OCRResult)
            assert result.num_boxes > 0

    def test_batch_predict_with_failures(self, ocr_engine, tmp_path):
        """Test batch prediction with some failed images."""
        # Create one valid and one invalid path
        valid_path = tmp_path / "valid.jpg"
        img = Image.new('RGB', (100, 50), color='white')
        img.save(valid_path)

        invalid_path = tmp_path / "invalid.jpg"

        image_paths = [valid_path, invalid_path]

        # Mock OCR result for valid image - PaddleOCR 3.3+ format
        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = {
            'rec_texts': [],
            'rec_scores': [],
            'dt_polys': []
        }

        results = ocr_engine.batch_predict(image_paths)

        assert len(results) == 2
        # First result should be successful (even if empty)
        assert results[0].num_boxes == 0
        # Second result should contain error metadata
        assert 'error' in results[1].metadata

    @pytest.mark.asyncio
    async def test_async_predict(
        self,
        ocr_engine,
        sample_image_path,
        sample_ocr_result
    ):
        """Test async OCR prediction."""
        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = sample_ocr_result

        result = await ocr_engine.async_predict(sample_image_path)

        assert isinstance(result, OCRResult)
        assert result.num_boxes == 2

    @pytest.mark.asyncio
    async def test_async_batch_predict(self, ocr_engine, tmp_path, sample_ocr_result):
        """Test async batch prediction."""
        # Create test images
        image_paths = []
        for i in range(3):
            img_path = tmp_path / f"test_{i}.jpg"
            img = Image.new('RGB', (100, 50), color='white')
            img.save(img_path)
            image_paths.append(img_path)

        # Mock OCR results - PaddleOCR 3.3+ format
        ocr_engine._ocr_instance = MagicMock()
        ocr_engine._ocr_instance.predict.return_value = sample_ocr_result

        results = await ocr_engine.async_batch_predict(image_paths, max_concurrent=2)

        assert len(results) == 3
        for result in results:
            assert isinstance(result, OCRResult)

    def test_parse_ocr_result(self, ocr_engine, sample_ocr_result):
        """Test parsing of raw OCR result - PaddleOCR 3.3+ format."""
        result = ocr_engine._parse_ocr_result_v3(
            sample_ocr_result,
            image_path="test.jpg",
            processing_time=1.0
        )

        assert isinstance(result, OCRResult)
        assert result.num_boxes == 2
        assert result.image_path == "test.jpg"
        assert result.processing_time == 1.0

    def test_repr(self, ocr_engine):
        """Test string representation of OCREngine."""
        repr_str = repr(ocr_engine)

        assert 'OCREngine' in repr_str
        assert 'en' in repr_str
        assert 'use_gpu=False' in repr_str


# ============================================================================
# Integration Tests
# ============================================================================

class TestOCREngineIntegration:
    """Integration tests requiring actual PaddleOCR (optional)."""

    @pytest.mark.integration
    @pytest.mark.skipif(
        not pytest.importorskip("paddleocr", reason="PaddleOCR not installed"),
        reason="PaddleOCR not available"
    )
    def test_real_ocr_prediction(self, sample_image_path):
        """Test with real PaddleOCR (requires installation)."""
        engine = OCREngine(lang='en', use_gpu=False)
        result = engine.predict(sample_image_path)

        assert isinstance(result, OCRResult)
        # Result might be empty for blank test image, which is fine


# ============================================================================
# Parametrized Tests
# ============================================================================

@pytest.mark.parametrize("lang,expected_paddle_lang", [
    ('en', 'en'),
    ('vi', 'vi'),
    ('ch', 'ch'),
    ('ja', 'japan'),
    ('ko', 'korean'),
])
def test_language_mapping(lang, expected_paddle_lang):
    """Test language code mapping to PaddleOCR format."""
    with patch('paddleocr.PaddleOCR') as mock:
        engine = OCREngine(lang=lang)
        _ = engine.ocr  # Trigger lazy initialization

        # Check that PaddleOCR was called with correct language
        call_kwargs = mock.call_args[1]
        assert call_kwargs['lang'] == expected_paddle_lang


@pytest.mark.parametrize("confidence_threshold", [0.0, 0.5, 0.9, 1.0])
def test_confidence_thresholds(
    confidence_threshold,
    sample_image_path,
):
    """Test different confidence thresholds."""
    with patch('paddleocr.PaddleOCR') as mock:
        mock_instance = MagicMock()
        mock.return_value = mock_instance

        # Create result with varying confidence - PaddleOCR 3.3+ format
        scores = [0.95, 0.6, 0.3]
        mock_result = {
            'rec_texts': ['Text1', 'Text2', 'Text3'],
            'rec_scores': scores,
            'dt_polys': [
                [[10.0, 10.0], [90.0, 10.0], [90.0, 30.0], [10.0, 30.0]],
                [[10.0, 35.0], [90.0, 35.0], [90.0, 45.0], [10.0, 45.0]],
                [[10.0, 50.0], [90.0, 50.0], [90.0, 60.0], [10.0, 60.0]],
            ]
        }

        mock_instance.predict.return_value = mock_result

        engine = OCREngine(confidence_threshold=confidence_threshold)
        result = engine.predict(sample_image_path)

        # Count expected boxes based on threshold
        expected_count = sum(1 for conf in scores if conf >= confidence_threshold)

        assert result.num_boxes == expected_count
