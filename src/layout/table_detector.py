"""Table detection in documents."""

from typing import List, Optional, Tuple
import numpy as np
from pydantic import BaseModel, Field

from ..models.ocr_result import BoundingBox, Point


class TableRegion(BaseModel):
    """Represents a detected table region."""
    bbox: BoundingBox
    confidence: float = 0.0
    num_rows: int = 0
    num_cols: int = 0


class TableDetector:
    """Detects tables in document images."""

    def __init__(
        self,
        min_table_area: int = 1000,
        line_threshold: int = 50,
    ):
        """Initialize table detector.

        Args:
            min_table_area: Minimum area for a valid table
            line_threshold: Threshold for line detection
        """
        self.min_table_area = min_table_area
        self.line_threshold = line_threshold

    def detect_tables(self, image: np.ndarray) -> List[TableRegion]:
        """Detect tables in an image.

        Args:
            image: Input image as numpy array

        Returns:
            List of detected table regions
        """
        tables: List[TableRegion] = []

        try:
            import cv2

            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()

            # Threshold
            _, binary = cv2.threshold(
                gray, 0, 255,
                cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
            )

            # Detect horizontal and vertical lines
            h_lines = self._detect_horizontal_lines(binary)
            v_lines = self._detect_vertical_lines(binary)

            # Combine lines
            combined = cv2.add(h_lines, v_lines)

            # Find contours
            contours, _ = cv2.findContours(
                combined,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE,
            )

            for contour in contours:
                area = cv2.contourArea(contour)
                if area < self.min_table_area:
                    continue

                x, y, w, h = cv2.boundingRect(contour)

                # Create bounding box
                bbox = BoundingBox(
                    points=[
                        Point(x=x, y=y),
                        Point(x=x + w, y=y),
                        Point(x=x + w, y=y + h),
                        Point(x=x, y=y + h),
                    ]
                )

                # Estimate rows and columns
                num_rows, num_cols = self._estimate_structure(
                    binary[y:y+h, x:x+w]
                )

                table = TableRegion(
                    bbox=bbox,
                    confidence=0.8,
                    num_rows=num_rows,
                    num_cols=num_cols,
                )
                tables.append(table)

        except Exception as e:
            print(f"Error detecting tables: {e}")

        return tables

    def _detect_horizontal_lines(
        self,
        binary: np.ndarray,
    ) -> np.ndarray:
        """Detect horizontal lines in binary image."""
        import cv2

        # Create horizontal kernel
        h_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT,
            (40, 1)
        )

        # Morphological operations
        h_lines = cv2.morphologyEx(
            binary,
            cv2.MORPH_OPEN,
            h_kernel,
            iterations=2,
        )

        return h_lines

    def _detect_vertical_lines(
        self,
        binary: np.ndarray,
    ) -> np.ndarray:
        """Detect vertical lines in binary image."""
        import cv2

        # Create vertical kernel
        v_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT,
            (1, 40)
        )

        # Morphological operations
        v_lines = cv2.morphologyEx(
            binary,
            cv2.MORPH_OPEN,
            v_kernel,
            iterations=2,
        )

        return v_lines

    def _estimate_structure(
        self,
        table_region: np.ndarray,
    ) -> Tuple[int, int]:
        """Estimate number of rows and columns in table region."""
        import cv2

        height, width = table_region.shape[:2]

        # Detect horizontal lines for rows
        h_lines = self._detect_horizontal_lines(table_region)
        h_projection = np.sum(h_lines, axis=1)
        row_separators = np.where(h_projection > width * 0.3)[0]

        # Detect vertical lines for columns
        v_lines = self._detect_vertical_lines(table_region)
        v_projection = np.sum(v_lines, axis=0)
        col_separators = np.where(v_projection > height * 0.3)[0]

        # Count distinct separators
        num_rows = self._count_groups(row_separators) + 1
        num_cols = self._count_groups(col_separators) + 1

        return max(1, num_rows), max(1, num_cols)

    def _count_groups(
        self,
        positions: np.ndarray,
        gap: int = 5,
    ) -> int:
        """Count groups of nearby positions."""
        if len(positions) == 0:
            return 0

        groups = 1
        prev = positions[0]

        for pos in positions[1:]:
            if pos - prev > gap:
                groups += 1
            prev = pos

        return groups
