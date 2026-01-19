"""Layout analysis for document structure detection."""

from typing import List, Optional
from enum import Enum
import numpy as np
from pydantic import BaseModel, Field

from ..models.ocr_result import OCRResult, BoundingBox


class ZoneType(str, Enum):
    """Types of document zones."""
    PARAGRAPH = "paragraph"
    COLUMN = "column"
    TABLE = "table"
    HEADER = "header"
    FOOTER = "footer"
    IMAGE = "image"
    TITLE = "title"
    LIST = "list"
    CAPTION = "caption"


class LayoutZone(BaseModel):
    """Represents a detected zone in the document."""
    zone_type: ZoneType
    bbox: BoundingBox
    content: List[OCRResult] = Field(default_factory=list)
    reading_order: int = 0
    confidence: float = 0.0

    class Config:
        use_enum_values = True


class LayoutResult(BaseModel):
    """Result of layout analysis."""
    zones: List[LayoutZone] = Field(default_factory=list)
    page_width: int = 0
    page_height: int = 0
    num_columns: int = 1
    has_tables: bool = False
    has_images: bool = False


class LayoutAnalyzer:
    """Analyzes document layout structure."""

    def __init__(
        self,
        min_zone_area: int = 100,
        merge_threshold: float = 0.3,
    ):
        """Initialize layout analyzer.

        Args:
            min_zone_area: Minimum area for a valid zone
            merge_threshold: IoU threshold for merging zones
        """
        self.min_zone_area = min_zone_area
        self.merge_threshold = merge_threshold

    def analyze(
        self,
        image: np.ndarray,
        ocr_results: List[OCRResult],
    ) -> LayoutResult:
        """Analyze document layout.

        Args:
            image: Input image as numpy array
            ocr_results: OCR results with bounding boxes

        Returns:
            LayoutResult with detected zones
        """
        height, width = image.shape[:2]

        # Detect zones based on OCR results
        zones = self.detect_zones(image, ocr_results)

        # Determine reading order
        zones = self.determine_reading_order(zones)

        # Check for tables and images
        has_tables = any(z.zone_type == ZoneType.TABLE for z in zones)
        has_images = any(z.zone_type == ZoneType.IMAGE for z in zones)

        # Detect number of columns
        num_columns = self._detect_columns(ocr_results, width)

        return LayoutResult(
            zones=zones,
            page_width=width,
            page_height=height,
            num_columns=num_columns,
            has_tables=has_tables,
            has_images=has_images,
        )

    def detect_zones(
        self,
        image: np.ndarray,
        ocr_results: List[OCRResult],
    ) -> List[LayoutZone]:
        """Detect zones in the document.

        Args:
            image: Input image
            ocr_results: OCR results

        Returns:
            List of detected zones
        """
        if not ocr_results:
            return []

        zones: List[LayoutZone] = []

        # Group OCR results by vertical proximity
        groups = self._group_by_proximity(ocr_results)

        for i, group in enumerate(groups):
            # Compute bounding box for the group
            bbox = self._compute_group_bbox(group)

            # Classify zone type
            zone_type = self._classify_zone(group, bbox, image)

            zone = LayoutZone(
                zone_type=zone_type,
                bbox=bbox,
                content=group,
                reading_order=i,
                confidence=0.8,
            )
            zones.append(zone)

        return zones

    def determine_reading_order(
        self,
        zones: List[LayoutZone],
    ) -> List[LayoutZone]:
        """Determine reading order for zones.

        Args:
            zones: List of zones to order

        Returns:
            Zones with updated reading_order
        """
        if not zones:
            return zones

        # Sort by y-coordinate first, then x-coordinate
        sorted_zones = sorted(
            zones,
            key=lambda z: (
                min(p.y for p in z.bbox.points),
                min(p.x for p in z.bbox.points),
            )
        )

        # Update reading order
        for i, zone in enumerate(sorted_zones):
            zone.reading_order = i

        return sorted_zones

    def _group_by_proximity(
        self,
        ocr_results: List[OCRResult],
        vertical_threshold: int = 20,
    ) -> List[List[OCRResult]]:
        """Group OCR results by vertical proximity."""
        if not ocr_results:
            return []

        # Sort by y-coordinate
        sorted_results = sorted(
            ocr_results,
            key=lambda r: min(p.y for p in r.bbox.points)
        )

        groups: List[List[OCRResult]] = []
        current_group: List[OCRResult] = [sorted_results[0]]

        for result in sorted_results[1:]:
            prev_bottom = max(p.y for p in current_group[-1].bbox.points)
            curr_top = min(p.y for p in result.bbox.points)

            if curr_top - prev_bottom <= vertical_threshold:
                current_group.append(result)
            else:
                groups.append(current_group)
                current_group = [result]

        if current_group:
            groups.append(current_group)

        return groups

    def _compute_group_bbox(
        self,
        group: List[OCRResult],
    ) -> BoundingBox:
        """Compute bounding box for a group of OCR results."""
        from ..models.ocr_result import Point

        all_points = []
        for result in group:
            all_points.extend(result.bbox.points)

        min_x = min(p.x for p in all_points)
        min_y = min(p.y for p in all_points)
        max_x = max(p.x for p in all_points)
        max_y = max(p.y for p in all_points)

        return BoundingBox(
            points=[
                Point(x=min_x, y=min_y),
                Point(x=max_x, y=min_y),
                Point(x=max_x, y=max_y),
                Point(x=min_x, y=max_y),
            ]
        )

    def _classify_zone(
        self,
        group: List[OCRResult],
        bbox: BoundingBox,
        image: np.ndarray,
    ) -> ZoneType:
        """Classify zone type based on content and position."""
        height, width = image.shape[:2]

        # Get zone position
        zone_top = min(p.y for p in bbox.points)
        zone_bottom = max(p.y for p in bbox.points)
        zone_height = zone_bottom - zone_top

        # Check if header (top 15% of page)
        if zone_top < height * 0.15:
            return ZoneType.HEADER

        # Check if footer (bottom 15% of page)
        if zone_bottom > height * 0.85:
            return ZoneType.FOOTER

        # Check if title (large text at top)
        if zone_top < height * 0.3 and zone_height > 30:
            avg_text_len = sum(len(r.original_text) for r in group) / len(group)
            if avg_text_len < 50:  # Short text might be title
                return ZoneType.TITLE

        # Default to paragraph
        return ZoneType.PARAGRAPH

    def _detect_columns(
        self,
        ocr_results: List[OCRResult],
        page_width: int,
    ) -> int:
        """Detect number of columns in the document."""
        if not ocr_results:
            return 1

        # Get x-coordinates of text centers
        centers = []
        for result in ocr_results:
            center_x = sum(p.x for p in result.bbox.points) / 4
            centers.append(center_x)

        if not centers:
            return 1

        # Simple heuristic: check if texts cluster on left/right
        left_count = sum(1 for c in centers if c < page_width * 0.45)
        right_count = sum(1 for c in centers if c > page_width * 0.55)

        if left_count > 3 and right_count > 3:
            return 2

        return 1
