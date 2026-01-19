"""
Image Filters - Common image filtering operations for preprocessing.

This module provides various filtering functions for noise reduction,
image enhancement, and morphological operations.
"""

import logging
from typing import Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)


def gaussian_blur(
    image: np.ndarray,
    kernel_size: Tuple[int, int] = (5, 5),
    sigma: float = 0
) -> np.ndarray:
    """
    Apply Gaussian blur to reduce image noise.

    Args:
        image: Input image array
        kernel_size: Gaussian kernel size (must be odd numbers)
        sigma: Gaussian kernel standard deviation (0 for auto)

    Returns:
        Blurred image array

    Example:
        >>> blurred = gaussian_blur(image, kernel_size=(5, 5))
    """
    if kernel_size[0] % 2 == 0 or kernel_size[1] % 2 == 0:
        raise ValueError("Kernel size must be odd numbers")

    logger.debug(f"Applying Gaussian blur with kernel_size={kernel_size}, sigma={sigma}")
    return cv2.GaussianBlur(image, kernel_size, sigma)


def median_blur(image: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """
    Apply median blur to reduce salt-and-pepper noise.

    Args:
        image: Input image array
        kernel_size: Median kernel size (must be odd)

    Returns:
        Blurred image array

    Example:
        >>> denoised = median_blur(image, kernel_size=5)
    """
    if kernel_size % 2 == 0:
        raise ValueError("Kernel size must be odd")

    logger.debug(f"Applying median blur with kernel_size={kernel_size}")
    return cv2.medianBlur(image, kernel_size)


def bilateral_filter(
    image: np.ndarray,
    d: int = 9,
    sigma_color: float = 75,
    sigma_space: float = 75
) -> np.ndarray:
    """
    Apply bilateral filter for edge-preserving smoothing.

    Args:
        image: Input image array
        d: Diameter of pixel neighborhood
        sigma_color: Filter sigma in color space
        sigma_space: Filter sigma in coordinate space

    Returns:
        Filtered image array

    Example:
        >>> smoothed = bilateral_filter(image, d=9, sigma_color=75, sigma_space=75)
    """
    logger.debug(
        f"Applying bilateral filter with d={d}, "
        f"sigma_color={sigma_color}, sigma_space={sigma_space}"
    )
    return cv2.bilateralFilter(image, d, sigma_color, sigma_space)


def morphological_opening(
    image: np.ndarray,
    kernel_size: Tuple[int, int] = (5, 5),
    kernel_shape: int = cv2.MORPH_RECT
) -> np.ndarray:
    """
    Apply morphological opening (erosion followed by dilation).

    Removes small objects from foreground.

    Args:
        image: Input image array (binary or grayscale)
        kernel_size: Structuring element size
        kernel_shape: cv2.MORPH_RECT, cv2.MORPH_ELLIPSE, or cv2.MORPH_CROSS

    Returns:
        Processed image array

    Example:
        >>> cleaned = morphological_opening(binary_image, kernel_size=(3, 3))
    """
    kernel = cv2.getStructuringElement(kernel_shape, kernel_size)
    logger.debug(f"Applying morphological opening with kernel_size={kernel_size}")
    return cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel)


def morphological_closing(
    image: np.ndarray,
    kernel_size: Tuple[int, int] = (5, 5),
    kernel_shape: int = cv2.MORPH_RECT
) -> np.ndarray:
    """
    Apply morphological closing (dilation followed by erosion).

    Closes small holes in foreground.

    Args:
        image: Input image array (binary or grayscale)
        kernel_size: Structuring element size
        kernel_shape: cv2.MORPH_RECT, cv2.MORPH_ELLIPSE, or cv2.MORPH_CROSS

    Returns:
        Processed image array

    Example:
        >>> filled = morphological_closing(binary_image, kernel_size=(3, 3))
    """
    kernel = cv2.getStructuringElement(kernel_shape, kernel_size)
    logger.debug(f"Applying morphological closing with kernel_size={kernel_size}")
    return cv2.morphologyEx(image, cv2.MORPH_CLOSE, kernel)


def sharpen(
    image: np.ndarray,
    strength: float = 1.0
) -> np.ndarray:
    """
    Sharpen image using Laplacian kernel.

    Args:
        image: Input image array
        strength: Sharpening strength (0.0 to 2.0, default 1.0)

    Returns:
        Sharpened image array

    Example:
        >>> sharp = sharpen(image, strength=1.5)
    """
    if strength < 0 or strength > 2:
        raise ValueError("Strength must be between 0 and 2")

    logger.debug(f"Applying sharpening with strength={strength}")

    # Laplacian kernel for sharpening
    kernel = np.array([
        [0, -1, 0],
        [-1, 5, -1],
        [0, -1, 0]
    ], dtype=np.float32)

    # Adjust kernel strength
    kernel = (kernel - 1) * strength + 1

    sharpened = cv2.filter2D(image, -1, kernel)

    # Clip values to valid range
    return np.clip(sharpened, 0, 255).astype(np.uint8)


def unsharp_mask(
    image: np.ndarray,
    kernel_size: Tuple[int, int] = (5, 5),
    sigma: float = 1.0,
    amount: float = 1.0,
    threshold: int = 0
) -> np.ndarray:
    """
    Apply unsharp mask for image sharpening.

    Args:
        image: Input image array
        kernel_size: Gaussian blur kernel size
        sigma: Gaussian blur sigma
        amount: Sharpening amount (0.0 to 2.0)
        threshold: Minimum brightness change to sharpen

    Returns:
        Sharpened image array

    Example:
        >>> sharp = unsharp_mask(image, amount=1.5, sigma=1.0)
    """
    if kernel_size[0] % 2 == 0 or kernel_size[1] % 2 == 0:
        raise ValueError("Kernel size must be odd numbers")

    logger.debug(
        f"Applying unsharp mask with kernel_size={kernel_size}, "
        f"sigma={sigma}, amount={amount}, threshold={threshold}"
    )

    # Create blurred version
    blurred = cv2.GaussianBlur(image, kernel_size, sigma)

    # Calculate sharpened image
    sharpened = image.astype(np.float32)
    blurred = blurred.astype(np.float32)

    # Apply threshold
    low_contrast_mask = np.abs(image - blurred) < threshold
    sharpened = sharpened + amount * (sharpened - blurred)

    # Don't sharpen low-contrast areas
    sharpened = np.where(low_contrast_mask, image, sharpened)

    # Clip to valid range
    return np.clip(sharpened, 0, 255).astype(np.uint8)


def adaptive_threshold(
    image: np.ndarray,
    block_size: int = 11,
    c: int = 2,
    method: int = cv2.ADAPTIVE_THRESH_GAUSSIAN_C
) -> np.ndarray:
    """
    Apply adaptive thresholding for binarization.

    Args:
        image: Input grayscale image
        block_size: Size of pixel neighborhood (must be odd)
        c: Constant subtracted from mean
        method: cv2.ADAPTIVE_THRESH_MEAN_C or cv2.ADAPTIVE_THRESH_GAUSSIAN_C

    Returns:
        Binary image array

    Example:
        >>> binary = adaptive_threshold(gray_image, block_size=11, c=2)
    """
    if block_size % 2 == 0:
        raise ValueError("Block size must be odd")

    if len(image.shape) == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    logger.debug(f"Applying adaptive threshold with block_size={block_size}, c={c}")

    return cv2.adaptiveThreshold(
        image,
        255,
        method,
        cv2.THRESH_BINARY,
        block_size,
        c
    )


def clahe(
    image: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: Tuple[int, int] = (8, 8)
) -> np.ndarray:
    """
    Apply Contrast Limited Adaptive Histogram Equalization (CLAHE).

    Args:
        image: Input image array
        clip_limit: Threshold for contrast limiting
        tile_grid_size: Size of grid for histogram equalization

    Returns:
        Contrast-enhanced image array

    Example:
        >>> enhanced = clahe(image, clip_limit=2.0, tile_grid_size=(8, 8))
    """
    logger.debug(
        f"Applying CLAHE with clip_limit={clip_limit}, "
        f"tile_grid_size={tile_grid_size}"
    )

    clahe_obj = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)

    # Handle color images
    if len(image.shape) == 3:
        # Convert to LAB color space
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        # Apply CLAHE to L channel
        lab[:, :, 0] = clahe_obj.apply(lab[:, :, 0])
        # Convert back to BGR
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    else:
        # Apply directly to grayscale
        return clahe_obj.apply(image)
