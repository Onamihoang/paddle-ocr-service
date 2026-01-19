"""Multi-column text merger for preserving reading order."""

from typing import List
from ..models.ocr_result import OCRResult


class MultiColumnMerger:
    """Merges multi-column text into proper reading order."""

    def __init__(self):
        """Initialize multi-column merger."""
        pass

    def merge(
        self,
        columns: List[List[OCRResult]],
        strategy: str = "column_first",
    ) -> List[OCRResult]:
        """Merge columns into single reading order.

        Args:
            columns: List of OCR results per column
            strategy: Merge strategy
                - "column_first": Read each column top-to-bottom, left-to-right
                - "row_first": Read row by row across columns

        Returns:
            Merged OCR results in reading order
        """
        if not columns:
            return []

        if strategy == "column_first":
            return self._merge_column_first(columns)
        elif strategy == "row_first":
            return self._merge_row_first(columns)
        else:
            raise ValueError(f"Unknown merge strategy: {strategy}")

    def _merge_column_first(
        self,
        columns: List[List[OCRResult]],
    ) -> List[OCRResult]:
        """Merge columns left-to-right, top-to-bottom within each column."""
        merged = []

        for col in columns:
            # Sort by y-coordinate
            sorted_col = sorted(
                col,
                key=lambda r: min(p.y for p in r.bbox.points)
            )
            merged.extend(sorted_col)

        return merged

    def _merge_row_first(
        self,
        columns: List[List[OCRResult]],
    ) -> List[OCRResult]:
        """Merge row by row across columns."""
        if not columns:
            return []

        # Get all unique y-coordinates (row positions)
        all_results = [r for col in columns for r in col]
        y_positions = set()

        for result in all_results:
            y = min(p.y for p in result.bbox.points)
            y_positions.add(y)

        sorted_y = sorted(y_positions)

        # Group results by row
        rows: List[List[OCRResult]] = []

        for y in sorted_y:
            row = []
            for col in columns:
                for result in col:
                    result_y = min(p.y for p in result.bbox.points)
                    if abs(result_y - y) < 20:  # Tolerance
                        row.append(result)

            # Sort row by x-coordinate
            row.sort(key=lambda r: min(p.x for p in r.bbox.points))
            rows.append(row)

        # Flatten rows
        merged = [r for row in rows for r in row]
        return merged

    def to_text(
        self,
        ocr_results: List[OCRResult],
        preserve_lines: bool = True,
        line_threshold: int = 15,
    ) -> str:
        """Convert OCR results to text with layout preservation.

        Args:
            ocr_results: Merged OCR results
            preserve_lines: Whether to preserve line breaks
            line_threshold: Y-distance threshold for new line

        Returns:
            Extracted text
        """
        if not ocr_results:
            return ""

        if not preserve_lines:
            return " ".join(r.original_text for r in ocr_results)

        # Sort by position
        sorted_results = sorted(
            ocr_results,
            key=lambda r: (
                min(p.y for p in r.bbox.points),
                min(p.x for p in r.bbox.points),
            )
        )

        lines: List[str] = []
        current_line: List[str] = []
        prev_y = None

        for result in sorted_results:
            curr_y = min(p.y for p in result.bbox.points)

            if prev_y is not None and curr_y - prev_y > line_threshold:
                # New line
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [result.original_text]
            else:
                current_line.append(result.original_text)

            prev_y = curr_y

        if current_line:
            lines.append(" ".join(current_line))

        return "\n".join(lines)
