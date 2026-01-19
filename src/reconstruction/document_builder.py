"""Document builder for reconstructing documents with layout preservation."""

from typing import List, Optional, Tuple
import numpy as np

from ..models.ocr_result import OCRResult
from ..layout.analyzer import LayoutResult, LayoutZone


class DocumentBuilder:
    """Builds reconstructed documents from OCR results."""

    def __init__(
        self,
        default_font_size: int = 12,
        line_spacing: float = 1.5,
    ):
        """Initialize document builder.

        Args:
            default_font_size: Default font size in points
            line_spacing: Line spacing multiplier
        """
        self.default_font_size = default_font_size
        self.line_spacing = line_spacing

    def build_text(
        self,
        layout: LayoutResult,
        ocr_results: List[OCRResult],
        preserve_spacing: bool = True,
    ) -> str:
        """Build plain text from OCR results with layout preservation.

        Args:
            layout: Layout analysis result
            ocr_results: OCR results
            preserve_spacing: Whether to preserve spacing

        Returns:
            Reconstructed text
        """
        if not ocr_results:
            return ""

        if not preserve_spacing:
            return " ".join(r.original_text for r in ocr_results)

        return self.preserve_spacing(ocr_results, layout.page_width)

    def preserve_spacing(
        self,
        results: List[OCRResult],
        page_width: int,
    ) -> str:
        """Preserve original spacing in text output.

        Args:
            results: OCR results
            page_width: Width of the page

        Returns:
            Text with preserved spacing
        """
        if not results:
            return ""

        # Sort by position
        sorted_results = sorted(
            results,
            key=lambda r: (
                min(p.y for p in r.bbox.points),
                min(p.x for p in r.bbox.points),
            )
        )

        lines: List[str] = []
        current_line: List[Tuple[int, str]] = []  # (x_position, text)
        prev_y = None
        line_threshold = 15

        for result in sorted_results:
            curr_y = min(p.y for p in result.bbox.points)
            curr_x = min(p.x for p in result.bbox.points)

            if prev_y is not None and curr_y - prev_y > line_threshold:
                # Process current line
                if current_line:
                    lines.append(self._format_line(current_line, page_width))
                current_line = [(curr_x, result.original_text)]
            else:
                current_line.append((curr_x, result.original_text))

            prev_y = curr_y

        if current_line:
            lines.append(self._format_line(current_line, page_width))

        return "\n".join(lines)

    def _format_line(
        self,
        items: List[Tuple[int, str]],
        page_width: int,
        char_width: int = 8,
    ) -> str:
        """Format a line with spacing based on x-positions."""
        if not items:
            return ""

        # Sort by x-position
        sorted_items = sorted(items, key=lambda x: x[0])

        result = ""
        prev_end = 0

        for x_pos, text in sorted_items:
            # Calculate spacing
            spaces_needed = max(0, (x_pos - prev_end) // char_width)
            result += " " * spaces_needed + text
            prev_end = x_pos + len(text) * char_width

        return result.strip()

    def estimate_font_size(
        self,
        bbox_height: int,
        text_length: int,
    ) -> int:
        """Estimate font size from bounding box.

        Args:
            bbox_height: Height of bounding box
            text_length: Length of text

        Returns:
            Estimated font size in points
        """
        # Rough estimation: bbox height ≈ font size * 1.2
        estimated = int(bbox_height / 1.2)

        # Clamp to reasonable range
        return max(8, min(72, estimated))

    def build_html(
        self,
        layout: LayoutResult,
        ocr_results: List[OCRResult],
        include_styles: bool = True,
    ) -> str:
        """Build HTML output with CSS positioning.

        Args:
            layout: Layout analysis result
            ocr_results: OCR results
            include_styles: Whether to include inline styles

        Returns:
            HTML string
        """
        html_parts = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            "<meta charset='UTF-8'>",
            "<style>",
            ".ocr-container { position: relative; }",
            ".ocr-text { position: absolute; white-space: nowrap; }",
            "</style>",
            "</head>",
            "<body>",
            f"<div class='ocr-container' style='width:{layout.page_width}px;height:{layout.page_height}px;'>",
        ]

        for result in ocr_results:
            x = min(p.x for p in result.bbox.points)
            y = min(p.y for p in result.bbox.points)
            height = max(p.y for p in result.bbox.points) - y

            font_size = self.estimate_font_size(height, len(result.original_text))

            style = f"left:{x}px;top:{y}px;font-size:{font_size}px;"

            html_parts.append(
                f"<div class='ocr-text' style='{style}'>{self._escape_html(result.original_text)}</div>"
            )

        html_parts.extend([
            "</div>",
            "</body>",
            "</html>",
        ])

        return "\n".join(html_parts)

    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters."""
        return (
            text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#39;")
        )

    def build_zones_text(
        self,
        layout: LayoutResult,
    ) -> str:
        """Build text organized by zones.

        Args:
            layout: Layout analysis result

        Returns:
            Text organized by zones
        """
        parts = []

        # Sort zones by reading order
        sorted_zones = sorted(layout.zones, key=lambda z: z.reading_order)

        for zone in sorted_zones:
            zone_text = " ".join(r.original_text for r in zone.content)
            if zone_text.strip():
                parts.append(f"[{zone.zone_type.upper()}]\n{zone_text}\n")

        return "\n".join(parts)
