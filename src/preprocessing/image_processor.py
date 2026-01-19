"""
Image Preprocessor - Comprehensive image preprocessing pipeline.

This module provides a complete image preprocessing pipeline with support
for deskewing, denoising, contrast enhancement, binarization, and rotation.
"""

import logging
from pathlib import Path
from typing import List, Optional, Union

import cv2
import numpy as np
from PIL import Image

from src.preprocessing import filters

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    Comprehensive image preprocessing pipeline for OCR optimization.

    Provides various preprocessing operations that can be chained together
    for optimal OCR performance.

    Example:
        >>> processor = ImagePreprocessor()
        >>> # Apply single operation
        >>> denoised = processor.denoise(image)
        >>>
        >>> # Chain multiple operations
        >>> processed = processor.process(
        ...     image,
        ...     steps=['denoise', 'enhance_contrast', 'binarize']
        ... )
    """

    def __init__(self) -> None:
        """Initialize ImagePreprocessor."""
        logger.info("ImagePreprocessor initialized")

    def _ensure_numpy(self, image: Union[np.ndarray, Image.Image, str, Path]) -> np.ndarray:
        """
        Convert image to numpy array if needed.

        Args:
            image: Image as numpy array, PIL Image, or file path

        Returns:
            Image as numpy array

        Raises:
            ValueError: If image format is not supported
        """
        if isinstance(image, np.ndarray):
            return image
        elif isinstance(image, Image.Image):
            return np.array(image)
        elif isinstance(image, (str, Path)):
            img = cv2.imread(str(image))
            if img is None:
                raise ValueError(f"Failed to load image from {image}")
            return img
        else:
            raise ValueError(f"Unsupported image type: {type(image)}")

    def _to_grayscale(self, image: np.ndarray) -> np.ndarray:
        """
        Convert image to grayscale if it's color.

        Args:
            image: Input image array

        Returns:
            Grayscale image array
        """
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    def deskew(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        delta: float = 1.0,
        limit: float = 45.0
    ) -> np.ndarray:
        """
        Automatically deskew (straighten) a rotated image.

        Uses Hough Line Transform to detect dominant angle and rotate.

        Args:
            image: Input image
            delta: Angle search step in degrees
            limit: Maximum angle to search (±limit degrees)

        Returns:
            Deskewed image array

        Example:
            >>> deskewed = processor.deskew(image)
        """
        img = self._ensure_numpy(image)
        gray = self._to_grayscale(img)

        logger.debug("Detecting skew angle")

        # Detect edges
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)

        # Detect lines using Hough Transform
        lines = cv2.HoughLines(edges, 1, np.pi / 180, 100)

        if lines is None:
            logger.warning("No lines detected for deskewing, returning original image")
            return img

        # Calculate angles
        angles = []
        for rho, theta in lines[:, 0]:
            angle = np.degrees(theta) - 90
            # Filter angles within range
            if abs(angle) <= limit:
                angles.append(angle)

        if not angles:
            logger.warning("No valid angles found for deskewing")
            return img

        # Use median angle to avoid outliers
        skew_angle = np.median(angles)
        logger.info(f"Detected skew angle: {skew_angle:.2f} degrees")

        # Rotate image
        if abs(skew_angle) < 0.1:
            logger.debug("Skew angle too small, skipping rotation")
            return img

        (h, w) = gray.shape[:2]
        center = (w // 2, h // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, skew_angle, 1.0)

        # Determine new image size
        cos = np.abs(rotation_matrix[0, 0])
        sin = np.abs(rotation_matrix[0, 1])
        new_w = int((h * sin) + (w * cos))
        new_h = int((h * cos) + (w * sin))

        # Adjust rotation matrix
        rotation_matrix[0, 2] += (new_w / 2) - center[0]
        rotation_matrix[1, 2] += (new_h / 2) - center[1]

        # Perform rotation
        rotated = cv2.warpAffine(
            img,
            rotation_matrix,
            (new_w, new_h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(255, 255, 255)
        )

        return rotated

    def denoise(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        method: str = 'bilateral',
        **kwargs
    ) -> np.ndarray:
        """
        Remove noise from image using various denoising methods.

        Args:
            image: Input image
            method: Denoising method ('bilateral', 'gaussian', 'median', 'nlmeans')
            **kwargs: Additional parameters for the chosen method

        Returns:
            Denoised image array

        Example:
            >>> denoised = processor.denoise(image, method='bilateral')
            >>> denoised = processor.denoise(image, method='gaussian', kernel_size=(5, 5))
        """
        img = self._ensure_numpy(image)

        logger.debug(f"Applying {method} denoising")

        if method == 'bilateral':
            d = kwargs.get('d', 9)
            sigma_color = kwargs.get('sigma_color', 75)
            sigma_space = kwargs.get('sigma_space', 75)
            return filters.bilateral_filter(img, d, sigma_color, sigma_space)

        elif method == 'gaussian':
            kernel_size = kwargs.get('kernel_size', (5, 5))
            sigma = kwargs.get('sigma', 0)
            return filters.gaussian_blur(img, kernel_size, sigma)

        elif method == 'median':
            kernel_size = kwargs.get('kernel_size', 5)
            return filters.median_blur(img, kernel_size)

        elif method == 'nlmeans':
            # Non-local means denoising
            h = kwargs.get('h', 10)
            template_window_size = kwargs.get('template_window_size', 7)
            search_window_size = kwargs.get('search_window_size', 21)

            if len(img.shape) == 3:
                return cv2.fastNlMeansDenoisingColored(
                    img, None, h, h, template_window_size, search_window_size
                )
            else:
                return cv2.fastNlMeansDenoising(
                    img, None, h, template_window_size, search_window_size
                )

        else:
            raise ValueError(f"Unsupported denoising method: {method}")

    def enhance_contrast(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        method: str = 'clahe',
        **kwargs
    ) -> np.ndarray:
        """
        Enhance image contrast using various methods.

        Args:
            image: Input image
            method: Enhancement method ('clahe', 'histogram_eq', 'gamma')
            **kwargs: Additional parameters for the chosen method

        Returns:
            Contrast-enhanced image array

        Example:
            >>> enhanced = processor.enhance_contrast(image, method='clahe')
            >>> enhanced = processor.enhance_contrast(image, method='gamma', gamma=1.5)
        """
        img = self._ensure_numpy(image)

        logger.debug(f"Enhancing contrast using {method}")

        if method == 'clahe':
            clip_limit = kwargs.get('clip_limit', 2.0)
            tile_grid_size = kwargs.get('tile_grid_size', (8, 8))
            return filters.clahe(img, clip_limit, tile_grid_size)

        elif method == 'histogram_eq':
            # Standard histogram equalization
            if len(img.shape) == 3:
                # Convert to YUV and equalize Y channel
                yuv = cv2.cvtColor(img, cv2.COLOR_BGR2YUV)
                yuv[:, :, 0] = cv2.equalizeHist(yuv[:, :, 0])
                return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
            else:
                return cv2.equalizeHist(img)

        elif method == 'gamma':
            gamma = kwargs.get('gamma', 1.0)
            # Build lookup table
            inv_gamma = 1.0 / gamma
            table = np.array([
                ((i / 255.0) ** inv_gamma) * 255
                for i in range(256)
            ]).astype(np.uint8)
            return cv2.LUT(img, table)

        else:
            raise ValueError(f"Unsupported contrast enhancement method: {method}")

    def binarize(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        method: str = 'adaptive',
        **kwargs
    ) -> np.ndarray:
        """
        Convert image to binary (black and white).

        Args:
            image: Input image
            method: Binarization method ('adaptive', 'otsu', 'simple')
            **kwargs: Additional parameters for the chosen method

        Returns:
            Binary image array

        Example:
            >>> binary = processor.binarize(image, method='adaptive')
            >>> binary = processor.binarize(image, method='otsu')
        """
        img = self._ensure_numpy(image)
        gray = self._to_grayscale(img)

        logger.debug(f"Binarizing image using {method}")

        if method == 'adaptive':
            block_size = kwargs.get('block_size', 11)
            c = kwargs.get('c', 2)
            adaptive_method = kwargs.get(
                'adaptive_method',
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C
            )
            return filters.adaptive_threshold(gray, block_size, c, adaptive_method)

        elif method == 'otsu':
            # Otsu's thresholding
            _, binary = cv2.threshold(
                gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
            )
            return binary

        elif method == 'simple':
            threshold = kwargs.get('threshold', 127)
            _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
            return binary

        else:
            raise ValueError(f"Unsupported binarization method: {method}")

    def auto_rotate(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        correct_orientation: bool = True
    ) -> np.ndarray:
        """
        Automatically detect and correct image orientation.

        Uses text detection to determine if image needs rotation.

        Args:
            image: Input image
            correct_orientation: Whether to correct orientation

        Returns:
            Rotated image array

        Example:
            >>> rotated = processor.auto_rotate(image)
        """
        img = self._ensure_numpy(image)

        if not correct_orientation:
            return img

        logger.debug("Auto-rotating image")

        # Try to detect orientation using EAST text detector or similar
        # For now, we'll use a simple approach based on variance in horizontal/vertical projections

        gray = self._to_grayscale(img)

        # Calculate projection profiles
        h_proj = np.sum(gray, axis=1)
        v_proj = np.sum(gray, axis=0)

        # Calculate variance
        h_var = np.var(h_proj)
        v_var = np.var(v_proj)

        # If vertical variance is higher, image might be rotated 90 degrees
        if v_var > h_var * 1.5:
            logger.info("Rotating image 90 degrees")
            return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)

        return img

    def remove_borders(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        margin: int = 10
    ) -> np.ndarray:
        """
        Remove borders/margins from image.

        Args:
            image: Input image
            margin: Additional margin to keep (pixels)

        Returns:
            Cropped image array

        Example:
            >>> cropped = processor.remove_borders(image, margin=10)
        """
        img = self._ensure_numpy(image)
        gray = self._to_grayscale(img)

        logger.debug("Removing image borders")

        # Threshold the image
        _, thresh = cv2.threshold(gray, 250, 255, cv2.THRESH_BINARY_INV)

        # Find contours
        contours, _ = cv2.findContours(
            thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        if not contours:
            logger.warning("No contours found, returning original image")
            return img

        # Get bounding box of all contours
        x_coords = []
        y_coords = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            x_coords.extend([x, x + w])
            y_coords.extend([y, y + h])

        x_min = max(0, min(x_coords) - margin)
        x_max = min(img.shape[1], max(x_coords) + margin)
        y_min = max(0, min(y_coords) - margin)
        y_max = min(img.shape[0], max(y_coords) + margin)

        # Crop image
        cropped = img[y_min:y_max, x_min:x_max]

        logger.info(f"Cropped image from {img.shape} to {cropped.shape}")

        return cropped

    def process(
        self,
        image: Union[np.ndarray, Image.Image, str, Path],
        steps: List[str],
        **kwargs
    ) -> np.ndarray:
        """
        Apply multiple preprocessing steps in sequence.

        Args:
            image: Input image
            steps: List of preprocessing step names
            **kwargs: Additional parameters for specific steps

        Returns:
            Processed image array

        Available steps:
            - 'denoise': Remove noise
            - 'deskew': Straighten rotated image
            - 'enhance_contrast': Improve contrast
            - 'binarize': Convert to binary
            - 'auto_rotate': Correct orientation
            - 'remove_borders': Remove margins
            - 'sharpen': Sharpen image

        Example:
            >>> processed = processor.process(
            ...     image,
            ...     steps=['denoise', 'deskew', 'enhance_contrast', 'binarize']
            ... )
        """
        img = self._ensure_numpy(image)

        logger.info(f"Processing image with steps: {steps}")

        for step in steps:
            logger.debug(f"Applying step: {step}")

            if step == 'denoise':
                method = kwargs.get('denoise_method', 'bilateral')
                img = self.denoise(img, method=method)

            elif step == 'deskew':
                img = self.deskew(img)

            elif step == 'enhance_contrast':
                method = kwargs.get('contrast_method', 'clahe')
                img = self.enhance_contrast(img, method=method)

            elif step == 'binarize':
                method = kwargs.get('binarize_method', 'adaptive')
                img = self.binarize(img, method=method)

            elif step == 'auto_rotate':
                img = self.auto_rotate(img)

            elif step == 'remove_borders':
                margin = kwargs.get('border_margin', 10)
                img = self.remove_borders(img, margin=margin)

            elif step == 'sharpen':
                strength = kwargs.get('sharpen_strength', 1.0)
                img = filters.sharpen(img, strength=strength)

            else:
                logger.warning(f"Unknown preprocessing step: {step}")

        logger.info("Image processing completed")

        return img

    def save(
        self,
        image: np.ndarray,
        output_path: Union[str, Path],
        quality: int = 95
    ) -> None:
        """
        Save processed image to file.

        Args:
            image: Image array to save
            output_path: Output file path
            quality: JPEG quality (0-100) for JPEG files

        Example:
            >>> processor.save(processed_image, 'output.jpg', quality=95)
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if output_path.suffix.lower() in ['.jpg', '.jpeg']:
            cv2.imwrite(
                str(output_path),
                image,
                [cv2.IMWRITE_JPEG_QUALITY, quality]
            )
        else:
            cv2.imwrite(str(output_path), image)

        logger.info(f"Image saved to {output_path}")

    def __repr__(self) -> str:
        """String representation of ImagePreprocessor."""
        return "ImagePreprocessor()"
