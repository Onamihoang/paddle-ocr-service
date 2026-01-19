"""
Unit tests for Image Preprocessing.

Tests the ImagePreprocessor and filter functions.
"""

from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

from src.preprocessing import filters
from src.preprocessing.image_processor import ImagePreprocessor


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def sample_image() -> np.ndarray:
    """Create a sample grayscale image for testing."""
    # Create 100x100 grayscale image with some text-like patterns
    img = np.ones((100, 100), dtype=np.uint8) * 255
    # Add some dark rectangles simulating text
    img[20:30, 10:50] = 50
    img[40:50, 10:70] = 50
    img[60:70, 10:90] = 50
    return img


@pytest.fixture
def sample_color_image() -> np.ndarray:
    """Create a sample color image for testing."""
    # Create 100x100 color image
    img = np.ones((100, 100, 3), dtype=np.uint8) * 255
    # Add some colored rectangles
    img[20:30, 10:50] = [50, 100, 150]
    img[40:50, 10:70] = [100, 50, 150]
    return img


@pytest.fixture
def noisy_image() -> np.ndarray:
    """Create an image with noise."""
    img = np.ones((100, 100), dtype=np.uint8) * 128
    # Add salt and pepper noise
    noise = np.random.randint(0, 2, (100, 100)) * 255
    return cv2.addWeighted(img, 0.8, noise.astype(np.uint8), 0.2, 0)


@pytest.fixture
def image_path(tmp_path: Path, sample_image: np.ndarray) -> Path:
    """Save sample image to temporary file."""
    img_path = tmp_path / "test_image.jpg"
    cv2.imwrite(str(img_path), sample_image)
    return img_path


@pytest.fixture
def preprocessor() -> ImagePreprocessor:
    """Create ImagePreprocessor instance."""
    return ImagePreprocessor()


# ============================================================================
# Filter Tests
# ============================================================================

class TestFilters:
    """Tests for filter functions."""

    def test_gaussian_blur(self, sample_image):
        """Test Gaussian blur filter."""
        result = filters.gaussian_blur(sample_image, kernel_size=(5, 5))

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8
        # Blurred image should be smoother (lower std dev)
        assert np.std(result) <= np.std(sample_image)

    def test_gaussian_blur_invalid_kernel(self, sample_image):
        """Test Gaussian blur with invalid kernel size."""
        with pytest.raises(ValueError, match="Kernel size must be odd"):
            filters.gaussian_blur(sample_image, kernel_size=(4, 4))

    def test_median_blur(self, noisy_image):
        """Test median blur filter."""
        result = filters.median_blur(noisy_image, kernel_size=5)

        assert result.shape == noisy_image.shape
        assert result.dtype == np.uint8

    def test_median_blur_invalid_kernel(self, sample_image):
        """Test median blur with invalid kernel size."""
        with pytest.raises(ValueError, match="Kernel size must be odd"):
            filters.median_blur(sample_image, kernel_size=4)

    def test_bilateral_filter(self, sample_color_image):
        """Test bilateral filter."""
        result = filters.bilateral_filter(
            sample_color_image,
            d=9,
            sigma_color=75,
            sigma_space=75
        )

        assert result.shape == sample_color_image.shape
        assert result.dtype == np.uint8

    def test_morphological_opening(self, sample_image):
        """Test morphological opening."""
        result = filters.morphological_opening(sample_image, kernel_size=(3, 3))

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_morphological_closing(self, sample_image):
        """Test morphological closing."""
        result = filters.morphological_closing(sample_image, kernel_size=(3, 3))

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_sharpen(self, sample_image):
        """Test image sharpening."""
        result = filters.sharpen(sample_image, strength=1.0)

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_sharpen_invalid_strength(self, sample_image):
        """Test sharpening with invalid strength."""
        with pytest.raises(ValueError, match="Strength must be between"):
            filters.sharpen(sample_image, strength=3.0)

    def test_unsharp_mask(self, sample_image):
        """Test unsharp mask sharpening."""
        result = filters.unsharp_mask(
            sample_image,
            kernel_size=(5, 5),
            sigma=1.0,
            amount=1.5
        )

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_unsharp_mask_invalid_kernel(self, sample_image):
        """Test unsharp mask with invalid kernel size."""
        with pytest.raises(ValueError, match="Kernel size must be odd"):
            filters.unsharp_mask(sample_image, kernel_size=(4, 4))

    def test_adaptive_threshold(self, sample_image):
        """Test adaptive thresholding."""
        result = filters.adaptive_threshold(sample_image, block_size=11, c=2)

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8
        # Should be binary
        assert set(np.unique(result)).issubset({0, 255})

    def test_adaptive_threshold_color_image(self, sample_color_image):
        """Test adaptive threshold with color image (should convert to gray)."""
        result = filters.adaptive_threshold(sample_color_image, block_size=11, c=2)

        assert len(result.shape) == 2  # Should be grayscale
        assert result.dtype == np.uint8

    def test_clahe_grayscale(self, sample_image):
        """Test CLAHE on grayscale image."""
        result = filters.clahe(sample_image, clip_limit=2.0, tile_grid_size=(8, 8))

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_clahe_color(self, sample_color_image):
        """Test CLAHE on color image."""
        result = filters.clahe(
            sample_color_image,
            clip_limit=2.0,
            tile_grid_size=(8, 8)
        )

        assert result.shape == sample_color_image.shape
        assert result.dtype == np.uint8


# ============================================================================
# ImagePreprocessor Tests
# ============================================================================

class TestImagePreprocessor:
    """Tests for ImagePreprocessor class."""

    def test_initialization(self, preprocessor):
        """Test ImagePreprocessor initialization."""
        assert isinstance(preprocessor, ImagePreprocessor)

    def test_ensure_numpy_from_array(self, preprocessor, sample_image):
        """Test conversion from numpy array."""
        result = preprocessor._ensure_numpy(sample_image)
        assert isinstance(result, np.ndarray)
        np.testing.assert_array_equal(result, sample_image)

    def test_ensure_numpy_from_pil(self, preprocessor, sample_image):
        """Test conversion from PIL Image."""
        pil_img = Image.fromarray(sample_image)
        result = preprocessor._ensure_numpy(pil_img)
        assert isinstance(result, np.ndarray)

    def test_ensure_numpy_from_path(self, preprocessor, image_path):
        """Test loading from file path."""
        result = preprocessor._ensure_numpy(image_path)
        assert isinstance(result, np.ndarray)

    def test_ensure_numpy_invalid_path(self, preprocessor):
        """Test loading from invalid path."""
        with pytest.raises(ValueError, match="Failed to load image"):
            preprocessor._ensure_numpy("/invalid/path.jpg")

    def test_to_grayscale_color(self, preprocessor, sample_color_image):
        """Test conversion to grayscale."""
        result = preprocessor._to_grayscale(sample_color_image)
        assert len(result.shape) == 2

    def test_to_grayscale_already_gray(self, preprocessor, sample_image):
        """Test grayscale conversion on already gray image."""
        result = preprocessor._to_grayscale(sample_image)
        np.testing.assert_array_equal(result, sample_image)

    def test_denoise_bilateral(self, preprocessor, sample_image):
        """Test bilateral denoising."""
        result = preprocessor.denoise(sample_image, method='bilateral')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_denoise_gaussian(self, preprocessor, sample_image):
        """Test Gaussian denoising."""
        result = preprocessor.denoise(sample_image, method='gaussian')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_denoise_median(self, preprocessor, sample_image):
        """Test median denoising."""
        result = preprocessor.denoise(sample_image, method='median')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_denoise_nlmeans(self, preprocessor, sample_image):
        """Test non-local means denoising."""
        result = preprocessor.denoise(sample_image, method='nlmeans')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_denoise_invalid_method(self, preprocessor, sample_image):
        """Test denoising with invalid method."""
        with pytest.raises(ValueError, match="Unsupported denoising method"):
            preprocessor.denoise(sample_image, method='invalid')

    def test_enhance_contrast_clahe(self, preprocessor, sample_image):
        """Test CLAHE contrast enhancement."""
        result = preprocessor.enhance_contrast(sample_image, method='clahe')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_enhance_contrast_histogram_eq(self, preprocessor, sample_image):
        """Test histogram equalization."""
        result = preprocessor.enhance_contrast(sample_image, method='histogram_eq')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_enhance_contrast_gamma(self, preprocessor, sample_image):
        """Test gamma correction."""
        result = preprocessor.enhance_contrast(sample_image, method='gamma', gamma=1.5)

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8

    def test_enhance_contrast_invalid_method(self, preprocessor, sample_image):
        """Test contrast enhancement with invalid method."""
        with pytest.raises(ValueError, match="Unsupported contrast enhancement"):
            preprocessor.enhance_contrast(sample_image, method='invalid')

    def test_binarize_adaptive(self, preprocessor, sample_image):
        """Test adaptive binarization."""
        result = preprocessor.binarize(sample_image, method='adaptive')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8
        assert set(np.unique(result)).issubset({0, 255})

    def test_binarize_otsu(self, preprocessor, sample_image):
        """Test Otsu's binarization."""
        result = preprocessor.binarize(sample_image, method='otsu')

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8
        assert set(np.unique(result)).issubset({0, 255})

    def test_binarize_simple(self, preprocessor, sample_image):
        """Test simple thresholding."""
        result = preprocessor.binarize(sample_image, method='simple', threshold=128)

        assert result.shape == sample_image.shape
        assert result.dtype == np.uint8
        assert set(np.unique(result)).issubset({0, 255})

    def test_binarize_invalid_method(self, preprocessor, sample_image):
        """Test binarization with invalid method."""
        with pytest.raises(ValueError, match="Unsupported binarization method"):
            preprocessor.binarize(sample_image, method='invalid')

    def test_deskew(self, preprocessor, sample_image):
        """Test image deskewing."""
        result = preprocessor.deskew(sample_image)

        assert result.dtype == np.uint8
        # Result might have different dimensions after rotation

    def test_auto_rotate(self, preprocessor, sample_image):
        """Test automatic rotation."""
        result = preprocessor.auto_rotate(sample_image)

        assert result.dtype == np.uint8

    def test_auto_rotate_disabled(self, preprocessor, sample_image):
        """Test auto-rotate when disabled."""
        result = preprocessor.auto_rotate(sample_image, correct_orientation=False)

        np.testing.assert_array_equal(result, sample_image)

    def test_remove_borders(self, preprocessor, sample_image):
        """Test border removal."""
        result = preprocessor.remove_borders(sample_image, margin=5)

        assert result.dtype == np.uint8
        # Result should be smaller or same size
        assert result.shape[0] <= sample_image.shape[0]
        assert result.shape[1] <= sample_image.shape[1]

    def test_process_single_step(self, preprocessor, sample_image):
        """Test processing with single step."""
        result = preprocessor.process(sample_image, steps=['denoise'])

        assert result.dtype == np.uint8

    def test_process_multiple_steps(self, preprocessor, sample_image):
        """Test processing with multiple steps."""
        steps = ['denoise', 'enhance_contrast', 'binarize']
        result = preprocessor.process(sample_image, steps=steps)

        assert result.dtype == np.uint8
        # Final result should be binary
        assert set(np.unique(result)).issubset({0, 255})

    def test_process_all_steps(self, preprocessor, sample_image):
        """Test processing with all available steps."""
        steps = [
            'denoise',
            'deskew',
            'enhance_contrast',
            'auto_rotate',
            'remove_borders',
            'sharpen',
            'binarize'
        ]
        result = preprocessor.process(sample_image, steps=steps)

        assert result.dtype == np.uint8

    def test_process_with_kwargs(self, preprocessor, sample_image):
        """Test processing with custom kwargs."""
        result = preprocessor.process(
            sample_image,
            steps=['denoise', 'enhance_contrast'],
            denoise_method='gaussian',
            contrast_method='gamma'
        )

        assert result.dtype == np.uint8

    def test_process_unknown_step(self, preprocessor, sample_image):
        """Test processing with unknown step (should log warning and continue)."""
        result = preprocessor.process(
            sample_image,
            steps=['denoise', 'unknown_step', 'binarize']
        )

        assert result.dtype == np.uint8

    def test_save_image(self, preprocessor, sample_image, tmp_path):
        """Test saving processed image."""
        output_path = tmp_path / "output.jpg"

        preprocessor.save(sample_image, output_path, quality=90)

        assert output_path.exists()
        # Verify image can be loaded
        loaded = cv2.imread(str(output_path))
        assert loaded is not None

    def test_save_image_creates_directory(self, preprocessor, sample_image, tmp_path):
        """Test that save creates parent directories."""
        output_path = tmp_path / "subdir" / "output.jpg"

        preprocessor.save(sample_image, output_path)

        assert output_path.exists()
        assert output_path.parent.exists()

    def test_repr(self, preprocessor):
        """Test string representation."""
        repr_str = repr(preprocessor)
        assert 'ImagePreprocessor' in repr_str


# ============================================================================
# Integration Tests
# ============================================================================

class TestPreprocessingIntegration:
    """Integration tests for complete preprocessing pipeline."""

    def test_complete_pipeline(self, preprocessor, sample_color_image):
        """Test complete preprocessing pipeline."""
        steps = [
            'denoise',
            'enhance_contrast',
            'deskew',
            'binarize'
        ]

        result = preprocessor.process(
            sample_color_image,
            steps=steps,
            denoise_method='bilateral',
            contrast_method='clahe',
            binarize_method='adaptive'
        )

        assert result is not None
        assert result.dtype == np.uint8

    def test_pipeline_with_file_io(
        self,
        preprocessor,
        sample_image,
        tmp_path
    ):
        """Test pipeline from file to file."""
        # Save input
        input_path = tmp_path / "input.jpg"
        cv2.imwrite(str(input_path), sample_image)

        # Process
        result = preprocessor.process(
            input_path,
            steps=['denoise', 'enhance_contrast', 'binarize']
        )

        # Save output
        output_path = tmp_path / "output.jpg"
        preprocessor.save(result, output_path)

        assert output_path.exists()

        # Verify output
        loaded = cv2.imread(str(output_path), cv2.IMREAD_GRAYSCALE)
        assert loaded is not None
        assert loaded.shape == result.shape


# ============================================================================
# Parametrized Tests
# ============================================================================

@pytest.mark.parametrize("method", ['bilateral', 'gaussian', 'median', 'nlmeans'])
def test_all_denoise_methods(preprocessor, sample_image, method):
    """Test all denoising methods."""
    result = preprocessor.denoise(sample_image, method=method)
    assert result.shape == sample_image.shape


@pytest.mark.parametrize("method", ['clahe', 'histogram_eq', 'gamma'])
def test_all_contrast_methods(preprocessor, sample_image, method):
    """Test all contrast enhancement methods."""
    result = preprocessor.enhance_contrast(sample_image, method=method)
    assert result.shape == sample_image.shape


@pytest.mark.parametrize("method", ['adaptive', 'otsu', 'simple'])
def test_all_binarize_methods(preprocessor, sample_image, method):
    """Test all binarization methods."""
    result = preprocessor.binarize(sample_image, method=method)
    assert result.shape == sample_image.shape
    assert set(np.unique(result)).issubset({0, 255})
