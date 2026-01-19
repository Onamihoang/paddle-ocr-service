"""Table structure recognition."""

from typing import List, Optional
import numpy as np
from pydantic import BaseModel, Field

from ..models.ocr_result import BoundingBox, Point, OCRResult


class Cell(BaseModel):
    """Represents a table cell."""
    row: int
    col: int
    row_span: int = 1
    col_span: int = 1
    bbox: Optional[BoundingBox] = None
    text: str = ""
    is_header: bool = False


class TableStructure(BaseModel):
    """Represents table structure."""
    rows: int
    cols: int
    cells: List[List[Cell]] = Field(default_factory=list)
    has_header: bool = False
    bbox: Optional[BoundingBox] = None


class TableStructureRecognizer:
    """Recognizes table structure from image and OCR results."""

    def __init__(self):
        """Initialize table structure recognizer."""
        pass

    def recognize(
        self,
        image: np.ndarray,
        table_bbox: BoundingBox,
        ocr_results: List[OCRResult],
    ) -> TableStructure:
        """Recognize table structure.

        Args:
            image: Input image
            table_bbox: Bounding box of the table
            ocr_results: OCR results within table region

        Returns:
            Recognized table structure
        """
        # Filter OCR results within table region
        table_results = self._filter_results_in_region(ocr_results, table_bbox)

        if not table_results:
            return TableStructure(rows=0, cols=0, bbox=table_bbox)

        # Detect rows and columns from OCR positions
        rows, cols = self._detect_grid(table_results)

        # Build cell matrix
        cells = self._build_cells(table_results, rows, cols)

        # Detect header row
        has_header = self._detect_header(cells)

        return TableStructure(
            rows=len(rows),
            cols=len(cols),
            cells=cells,
            has_header=has_header,
            bbox=table_bbox,
        )

    def _filter_results_in_region(
        self,
        ocr_results: List[OCRResult],
        bbox: BoundingBox,
    ) -> List[OCRResult]:
        """Filter OCR results within a bounding box region."""
        min_x = min(p.x for p in bbox.points)
        max_x = max(p.x for p in bbox.points)
        min_y = min(p.y for p in bbox.points)
        max_y = max(p.y for p in bbox.points)

        filtered = []
        for result in ocr_results:
            center_x = sum(p.x for p in result.bbox.points) / 4
            center_y = sum(p.y for p in result.bbox.points) / 4

            if min_x <= center_x <= max_x and min_y <= center_y <= max_y:
                filtered.append(result)

        return filtered

    def _detect_grid(
        self,
        ocr_results: List[OCRResult],
        tolerance: int = 10,
    ) -> tuple:
        """Detect row and column positions from OCR results."""
        # Get y-coordinates for rows
        y_coords = []
        for result in ocr_results:
            y = min(p.y for p in result.bbox.points)
            y_coords.append(y)

        rows = self._cluster_positions(y_coords, tolerance)

        # Get x-coordinates for columns
        x_coords = []
        for result in ocr_results:
            x = min(p.x for p in result.bbox.points)
            x_coords.append(x)

        cols = self._cluster_positions(x_coords, tolerance)

        return sorted(rows), sorted(cols)

    def _cluster_positions(
        self,
        positions: List[int],
        tolerance: int,
    ) -> List[int]:
        """Cluster nearby positions."""
        if not positions:
            return []

        sorted_pos = sorted(positions)
        clusters = []
        current_cluster = [sorted_pos[0]]

        for pos in sorted_pos[1:]:
            if pos - current_cluster[-1] <= tolerance:
                current_cluster.append(pos)
            else:
                # Save cluster center
                clusters.append(sum(current_cluster) // len(current_cluster))
                current_cluster = [pos]

        if current_cluster:
            clusters.append(sum(current_cluster) // len(current_cluster))

        return clusters

    def _build_cells(
        self,
        ocr_results: List[OCRResult],
        rows: List[int],
        cols: List[int],
    ) -> List[List[Cell]]:
        """Build cell matrix from OCR results."""
        if not rows or not cols:
            return []

        # Initialize cell matrix
        cells = [
            [Cell(row=r, col=c) for c in range(len(cols))]
            for r in range(len(rows))
        ]

        # Assign OCR results to cells
        for result in ocr_results:
            center_y = sum(p.y for p in result.bbox.points) / 4
            center_x = sum(p.x for p in result.bbox.points) / 4

            # Find row
            row_idx = self._find_nearest_index(center_y, rows)

            # Find column
            col_idx = self._find_nearest_index(center_x, cols)

            if row_idx is not None and col_idx is not None:
                cells[row_idx][col_idx].text = result.original_text
                cells[row_idx][col_idx].bbox = result.bbox

        return cells

    def _find_nearest_index(
        self,
        value: float,
        positions: List[int],
        threshold: int = 50,
    ) -> Optional[int]:
        """Find index of nearest position."""
        if not positions:
            return None

        min_dist = float('inf')
        min_idx = None

        for i, pos in enumerate(positions):
            dist = abs(value - pos)
            if dist < min_dist and dist <= threshold:
                min_dist = dist
                min_idx = i

        return min_idx

    def _detect_header(self, cells: List[List[Cell]]) -> bool:
        """Detect if table has a header row."""
        if not cells or not cells[0]:
            return False

        first_row = cells[0]

        # Heuristics for header detection:
        # 1. First row has text in most cells
        filled_cells = sum(1 for cell in first_row if cell.text.strip())
        fill_ratio = filled_cells / len(first_row)

        if fill_ratio < 0.5:
            return False

        # 2. First row text is typically shorter (column names)
        avg_first_row_len = sum(len(cell.text) for cell in first_row) / len(first_row)

        if len(cells) > 1:
            other_rows_lens = []
            for row in cells[1:]:
                other_rows_lens.extend(len(cell.text) for cell in row)

            if other_rows_lens:
                avg_other_len = sum(other_rows_lens) / len(other_rows_lens)
                if avg_first_row_len < avg_other_len * 1.5:
                    return True

        return False
