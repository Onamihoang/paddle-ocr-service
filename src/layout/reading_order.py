"""Reading order detection for document zones."""

from typing import List
from .analyzer import LayoutZone


class ReadingOrderDetector:
    """Detects and assigns reading order to document zones."""

    def __init__(self, column_threshold: float = 0.3):
        """Initialize reading order detector.

        Args:
            column_threshold: Threshold for column detection (fraction of page width)
        """
        self.column_threshold = column_threshold

    def detect_order(
        self,
        zones: List[LayoutZone],
        page_width: int,
        num_columns: int = 1,
    ) -> List[LayoutZone]:
        """Detect reading order for zones.

        Args:
            zones: List of zones to order
            page_width: Width of the page
            num_columns: Number of columns detected

        Returns:
            Zones with updated reading_order
        """
        if not zones:
            return zones

        if num_columns == 1:
            return self._order_single_column(zones)
        else:
            return self._order_multi_column(zones, page_width, num_columns)

    def _order_single_column(self, zones: List[LayoutZone]) -> List[LayoutZone]:
        """Order zones for single-column layout (top to bottom)."""
        sorted_zones = sorted(
            zones,
            key=lambda z: (
                min(p.y for p in z.bbox.points),
                min(p.x for p in z.bbox.points),
            )
        )

        for i, zone in enumerate(sorted_zones):
            zone.reading_order = i

        return sorted_zones

    def _order_multi_column(
        self,
        zones: List[LayoutZone],
        page_width: int,
        num_columns: int,
    ) -> List[LayoutZone]:
        """Order zones for multi-column layout.

        For 2-column: Read left column top-to-bottom, then right column.
        """
        column_width = page_width / num_columns

        # Assign zones to columns
        column_zones: List[List[LayoutZone]] = [[] for _ in range(num_columns)]

        for zone in zones:
            center_x = sum(p.x for p in zone.bbox.points) / 4
            col_idx = min(int(center_x / column_width), num_columns - 1)
            column_zones[col_idx].append(zone)

        # Sort each column by y-coordinate
        for col in column_zones:
            col.sort(key=lambda z: min(p.y for p in z.bbox.points))

        # Assign reading order: column by column
        order = 0
        ordered_zones: List[LayoutZone] = []

        for col in column_zones:
            for zone in col:
                zone.reading_order = order
                ordered_zones.append(zone)
                order += 1

        return ordered_zones

    def reorder_by_content_flow(
        self,
        zones: List[LayoutZone],
    ) -> List[LayoutZone]:
        """Reorder zones based on content flow analysis.

        Uses heuristics like:
        - Headers/titles come first
        - Footers come last
        - Connected text blocks stay together
        """
        from .analyzer import ZoneType

        # Separate by type
        headers = [z for z in zones if z.zone_type == ZoneType.HEADER]
        titles = [z for z in zones if z.zone_type == ZoneType.TITLE]
        footers = [z for z in zones if z.zone_type == ZoneType.FOOTER]
        content = [z for z in zones if z.zone_type not in
                   [ZoneType.HEADER, ZoneType.TITLE, ZoneType.FOOTER]]

        # Sort content by position
        content.sort(key=lambda z: (
            min(p.y for p in z.bbox.points),
            min(p.x for p in z.bbox.points),
        ))

        # Combine in order: headers, titles, content, footers
        ordered = headers + titles + content + footers

        # Assign reading order
        for i, zone in enumerate(ordered):
            zone.reading_order = i

        return ordered
