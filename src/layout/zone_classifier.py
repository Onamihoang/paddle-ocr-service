"""Zone classification for layout analysis."""

from typing import Optional
import numpy as np

from .analyzer import ZoneType


class ZoneClassifier:
    """Classifies document zones by type."""

    def __init__(self):
        """Initialize zone classifier."""
        self.table_keywords = ["total", "amount", "price", "qty", "quantity", "item"]
        self.header_keywords = ["invoice", "receipt", "company", "date", "no."]

    def classify(self, zone_image: np.ndarray, text: str = "") -> ZoneType:
        """Classify a zone based on image and text content.

        Args:
            zone_image: Image of the zone
            text: Text content of the zone

        Returns:
            Classified zone type
        """
        text_lower = text.lower()

        # Check for table indicators
        if self.is_table(zone_image, text_lower):
            return ZoneType.TABLE

        # Check for header
        if self.is_header(text_lower):
            return ZoneType.HEADER

        # Check for list
        if self._is_list(text):
            return ZoneType.LIST

        return ZoneType.PARAGRAPH

    def is_table(
        self,
        zone_image: Optional[np.ndarray] = None,
        text: str = "",
    ) -> bool:
        """Check if zone is a table.

        Args:
            zone_image: Image of the zone
            text: Text content

        Returns:
            True if zone appears to be a table
        """
        # Check for table keywords
        text_lower = text.lower()
        keyword_count = sum(1 for kw in self.table_keywords if kw in text_lower)

        if keyword_count >= 2:
            return True

        # Check for numeric patterns (common in tables)
        import re
        numbers = re.findall(r'\d+[.,]\d+', text)
        if len(numbers) >= 3:
            return True

        # Check image for grid lines if provided
        if zone_image is not None:
            return self._detect_grid_lines(zone_image)

        return False

    def is_header(self, text: str) -> bool:
        """Check if zone is a header.

        Args:
            text: Text content

        Returns:
            True if zone appears to be a header
        """
        text_lower = text.lower()
        return any(kw in text_lower for kw in self.header_keywords)

    def _is_list(self, text: str) -> bool:
        """Check if zone is a list."""
        lines = text.strip().split('\n')
        if len(lines) < 2:
            return False

        # Check for bullet points or numbering
        list_patterns = [
            r'^\s*[-•*]\s+',
            r'^\s*\d+[.)]\s+',
            r'^\s*[a-zA-Z][.)]\s+',
        ]

        import re
        list_count = 0
        for line in lines:
            for pattern in list_patterns:
                if re.match(pattern, line):
                    list_count += 1
                    break

        return list_count >= len(lines) * 0.5

    def _detect_grid_lines(self, image: np.ndarray) -> bool:
        """Detect grid lines in image (table indicator)."""
        try:
            import cv2

            # Convert to grayscale if needed
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image

            # Edge detection
            edges = cv2.Canny(gray, 50, 150)

            # Detect lines
            lines = cv2.HoughLinesP(
                edges,
                rho=1,
                theta=np.pi / 180,
                threshold=50,
                minLineLength=50,
                maxLineGap=10,
            )

            if lines is None:
                return False

            # Count horizontal and vertical lines
            h_lines = 0
            v_lines = 0

            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = abs(np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi)

                if angle < 10 or angle > 170:
                    h_lines += 1
                elif 80 < angle < 100:
                    v_lines += 1

            # Table likely has multiple horizontal and vertical lines
            return h_lines >= 2 and v_lines >= 2

        except Exception:
            return False
