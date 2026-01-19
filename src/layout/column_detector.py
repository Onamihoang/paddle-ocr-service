"""Column detection for multi-column documents."""

from typing import List, Tuple
import numpy as np

from ..models.ocr_result import OCRResult


class ColumnDetector:
    """Detects columns in document layout."""

    def __init__(
        self,
        min_gap_ratio: float = 0.05,
        min_column_width_ratio: float = 0.2,
    ):
        """Initialize column detector.

        Args:
            min_gap_ratio: Minimum gap between columns as ratio of page width
            min_column_width_ratio: Minimum column width as ratio of page width
        """
        self.min_gap_ratio = min_gap_ratio
        self.min_column_width_ratio = min_column_width_ratio

    def detect_columns(
        self,
        image: np.ndarray,
        ocr_results: List[OCRResult],
    ) -> int:
        """Detect number of columns in document.

        Args:
            image: Input image
            ocr_results: OCR results

        Returns:
            Number of detected columns
        """
        if not ocr_results:
            return 1

        height, width = image.shape[:2]

        # Get x-coordinates of all text blocks
        x_positions = self._get_text_positions(ocr_results)

        if not x_positions:
            return 1

        # Create histogram of x-positions
        gaps = self._find_vertical_gaps(x_positions, width)

        # Count columns based on gaps
        significant_gaps = [
            gap for gap in gaps
            if gap[1] - gap[0] > width * self.min_gap_ratio
        ]

        return len(significant_gaps) + 1

    def split_by_columns(
        self,
        ocr_results: List[OCRResult],
        num_columns: int,
        page_width: int,
    ) -> List[List[OCRResult]]:
        """Split OCR results by columns.

        Args:
            ocr_results: All OCR results
            num_columns: Number of columns
            page_width: Width of the page

        Returns:
            List of OCR results per column
        """
        if num_columns <= 1:
            return [ocr_results]

        column_width = page_width / num_columns
        columns: List[List[OCRResult]] = [[] for _ in range(num_columns)]

        for result in ocr_results:
            center_x = sum(p.x for p in result.bbox.points) / 4
            col_idx = min(int(center_x / column_width), num_columns - 1)
            columns[col_idx].append(result)

        # Sort each column by y-coordinate
        for col in columns:
            col.sort(key=lambda r: min(p.y for p in r.bbox.points))

        return columns

    def _get_text_positions(
        self,
        ocr_results: List[OCRResult],
    ) -> List[Tuple[int, int]]:
        """Get left and right x-positions of text blocks."""
        positions = []

        for result in ocr_results:
            left = min(p.x for p in result.bbox.points)
            right = max(p.x for p in result.bbox.points)
            positions.append((left, right))

        return positions

    def _find_vertical_gaps(
        self,
        positions: List[Tuple[int, int]],
        page_width: int,
    ) -> List[Tuple[int, int]]:
        """Find vertical gaps (areas with no text)."""
        if not positions:
            return []

        # Create occupancy array
        occupancy = np.zeros(page_width, dtype=bool)

        for left, right in positions:
            left = max(0, left)
            right = min(page_width, right)
            occupancy[left:right] = True

        # Find gaps
        gaps = []
        in_gap = False
        gap_start = 0

        for i, occupied in enumerate(occupancy):
            if not occupied and not in_gap:
                in_gap = True
                gap_start = i
            elif occupied and in_gap:
                in_gap = False
                if i - gap_start > 10:  # Minimum gap width
                    gaps.append((gap_start, i))

        return gaps

    def get_column_boundaries(
        self,
        ocr_results: List[OCRResult],
        page_width: int,
        num_columns: int,
    ) -> List[Tuple[int, int]]:
        """Get boundaries for each column.

        Args:
            ocr_results: OCR results
            page_width: Width of the page
            num_columns: Number of columns

        Returns:
            List of (left, right) tuples for each column
        """
        if num_columns <= 1:
            return [(0, page_width)]

        column_width = page_width // num_columns
        boundaries = []

        for i in range(num_columns):
            left = i * column_width
            right = (i + 1) * column_width if i < num_columns - 1 else page_width
            boundaries.append((left, right))

        return boundaries
