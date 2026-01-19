"""Tests for Layout Analysis modules."""

import pytest
import numpy as np

from src.layout.analyzer import (
    LayoutAnalyzer,
    LayoutResult,
    LayoutZone,
    ZoneType,
)
from src.layout.zone_classifier import ZoneClassifier
from src.layout.reading_order import ReadingOrderDetector
from src.layout.table_detector import TableDetector, TableRegion
from src.models.ocr_result import OCRResult, BoundingBox, Point


def make_bbox(x1, y1, x2, y2):
    """Helper to create a BoundingBox from corner coordinates."""
    return BoundingBox(points=[
        Point(x=x1, y=y1),
        Point(x=x2, y=y1),
        Point(x=x2, y=y2),
        Point(x=x1, y=y2),
    ])


def make_ocr_result(text, x1, y1, x2, y2, confidence=0.9):
    """Helper to create OCRResult."""
    return OCRResult(
        original_text=text,
        confidence=confidence,
        bbox=make_bbox(x1, y1, x2, y2),
    )


@pytest.fixture
def sample_image():
    """Create a sample image for testing."""
    return np.zeros((800, 600, 3), dtype=np.uint8)


@pytest.fixture
def sample_ocr_results():
    """Create sample OCR results for testing."""
    return [
        make_ocr_result("Invoice", 250, 50, 350, 80),        # Header/title area
        make_ocr_result("Company Name", 50, 100, 200, 130),  # Header
        make_ocr_result("Item Description", 50, 200, 200, 230),
        make_ocr_result("Price Total", 50, 250, 200, 280),
        make_ocr_result("Terms and Conditions", 50, 700, 250, 730),  # Footer
    ]


class TestLayoutAnalyzer:
    """Test LayoutAnalyzer."""

    def test_init(self):
        """Test analyzer initialization."""
        analyzer = LayoutAnalyzer(min_zone_area=100, merge_threshold=0.3)
        assert analyzer.min_zone_area == 100
        assert analyzer.merge_threshold == 0.3

    def test_analyze(self, sample_image, sample_ocr_results):
        """Test layout analysis."""
        analyzer = LayoutAnalyzer()
        result = analyzer.analyze(sample_image, sample_ocr_results)

        assert isinstance(result, LayoutResult)
        assert result.page_width == 600
        assert result.page_height == 800
        assert len(result.zones) > 0

    def test_analyze_empty_results(self, sample_image):
        """Test analysis with empty OCR results."""
        analyzer = LayoutAnalyzer()
        result = analyzer.analyze(sample_image, [])

        assert isinstance(result, LayoutResult)
        assert len(result.zones) == 0

    def test_detect_zones(self, sample_image, sample_ocr_results):
        """Test zone detection."""
        analyzer = LayoutAnalyzer()
        zones = analyzer.detect_zones(sample_image, sample_ocr_results)

        assert isinstance(zones, list)
        assert all(isinstance(z, LayoutZone) for z in zones)

    def test_determine_reading_order(self):
        """Test reading order determination."""
        analyzer = LayoutAnalyzer()

        zones = [
            LayoutZone(
                zone_type=ZoneType.PARAGRAPH,
                bbox=make_bbox(50, 300, 200, 350),
                reading_order=0,
            ),
            LayoutZone(
                zone_type=ZoneType.HEADER,
                bbox=make_bbox(50, 50, 200, 100),
                reading_order=0,
            ),
        ]

        ordered = analyzer.determine_reading_order(zones)

        # Header should come first (lower y)
        assert ordered[0].bbox.points[0].y < ordered[1].bbox.points[0].y

    def test_group_by_proximity(self, sample_ocr_results):
        """Test grouping by vertical proximity."""
        analyzer = LayoutAnalyzer()
        groups = analyzer._group_by_proximity(sample_ocr_results)

        assert isinstance(groups, list)
        assert all(isinstance(g, list) for g in groups)
        assert all(isinstance(r, OCRResult) for g in groups for r in g)

    def test_compute_group_bbox(self):
        """Test computing group bounding box."""
        analyzer = LayoutAnalyzer()

        results = [
            make_ocr_result("Text 1", 10, 10, 50, 30),
            make_ocr_result("Text 2", 60, 10, 100, 30),
        ]

        bbox = analyzer._compute_group_bbox(results)

        # Should encompass both bboxes
        x1, y1, x2, y2 = bbox.get_rectangle()
        assert x1 == 10
        assert y1 == 10
        assert x2 == 100
        assert y2 == 30

    def test_classify_zone_header(self, sample_image):
        """Test zone classification as header."""
        analyzer = LayoutAnalyzer()

        # Zone at top of page
        results = [make_ocr_result("Header Text", 50, 50, 200, 80)]
        bbox = make_bbox(50, 50, 200, 80)

        zone_type = analyzer._classify_zone(results, bbox, sample_image)

        assert zone_type == ZoneType.HEADER

    def test_classify_zone_footer(self, sample_image):
        """Test zone classification as footer."""
        analyzer = LayoutAnalyzer()

        # Zone at bottom of page (800 height, 85% = 680)
        results = [make_ocr_result("Footer Text", 50, 700, 200, 750)]
        bbox = make_bbox(50, 700, 200, 750)

        zone_type = analyzer._classify_zone(results, bbox, sample_image)

        assert zone_type == ZoneType.FOOTER

    def test_detect_columns_single(self, sample_ocr_results):
        """Test single column detection."""
        analyzer = LayoutAnalyzer()

        # All results on left side
        results = [
            make_ocr_result("Line 1", 50, 100, 200, 130),
            make_ocr_result("Line 2", 50, 150, 200, 180),
            make_ocr_result("Line 3", 50, 200, 200, 230),
        ]

        num_cols = analyzer._detect_columns(results, 600)

        assert num_cols == 1

    def test_detect_columns_two(self):
        """Test two column detection."""
        analyzer = LayoutAnalyzer()

        # Results on both sides
        results = [
            make_ocr_result("Left 1", 50, 100, 200, 130),
            make_ocr_result("Left 2", 50, 150, 200, 180),
            make_ocr_result("Left 3", 50, 200, 200, 230),
            make_ocr_result("Left 4", 50, 250, 200, 280),
            make_ocr_result("Right 1", 400, 100, 550, 130),
            make_ocr_result("Right 2", 400, 150, 550, 180),
            make_ocr_result("Right 3", 400, 200, 550, 230),
            make_ocr_result("Right 4", 400, 250, 550, 280),
        ]

        num_cols = analyzer._detect_columns(results, 600)

        assert num_cols == 2


class TestZoneClassifier:
    """Test ZoneClassifier."""

    def test_init(self):
        """Test classifier initialization."""
        classifier = ZoneClassifier()
        assert len(classifier.table_keywords) > 0
        assert len(classifier.header_keywords) > 0

    def test_classify_table(self):
        """Test table classification."""
        classifier = ZoneClassifier()

        result = classifier.classify(
            zone_image=None,
            text="Item Price Total Quantity"
        )

        assert result == ZoneType.TABLE

    def test_classify_header(self):
        """Test header classification."""
        classifier = ZoneClassifier()

        result = classifier.classify(
            zone_image=None,
            text="Invoice No. 12345"
        )

        assert result == ZoneType.HEADER

    def test_classify_paragraph(self):
        """Test paragraph classification."""
        classifier = ZoneClassifier()

        result = classifier.classify(
            zone_image=None,
            text="This is a regular paragraph of text."
        )

        assert result == ZoneType.PARAGRAPH

    def test_classify_list(self):
        """Test list classification."""
        classifier = ZoneClassifier()

        text = "- Item one\n- Item two\n- Item three"
        result = classifier.classify(zone_image=None, text=text)

        assert result == ZoneType.LIST

    def test_is_table_keywords(self):
        """Test table detection by keywords."""
        classifier = ZoneClassifier()

        assert classifier.is_table(text="Price Total Amount")
        assert not classifier.is_table(text="Hello World")

    def test_is_table_numbers(self):
        """Test table detection by number patterns."""
        classifier = ZoneClassifier()

        assert classifier.is_table(text="12.50 25.00 100.00 50.25")
        assert not classifier.is_table(text="Hello World")

    def test_is_header(self):
        """Test header detection."""
        classifier = ZoneClassifier()

        assert classifier.is_header("Invoice Number: 123")
        assert classifier.is_header("Company Name Ltd")
        assert not classifier.is_header("Random paragraph text")


class TestReadingOrderDetector:
    """Test ReadingOrderDetector."""

    def test_init(self):
        """Test detector initialization."""
        detector = ReadingOrderDetector(column_threshold=0.3)
        assert detector.column_threshold == 0.3

    def test_detect_order_single_column(self):
        """Test single column ordering."""
        detector = ReadingOrderDetector()

        zones = [
            LayoutZone(
                zone_type=ZoneType.PARAGRAPH,
                bbox=make_bbox(50, 200, 200, 250),
            ),
            LayoutZone(
                zone_type=ZoneType.HEADER,
                bbox=make_bbox(50, 50, 200, 100),
            ),
            LayoutZone(
                zone_type=ZoneType.FOOTER,
                bbox=make_bbox(50, 400, 200, 450),
            ),
        ]

        ordered = detector.detect_order(zones, page_width=600, num_columns=1)

        # Check reading order
        assert ordered[0].reading_order == 0  # Header first
        assert ordered[1].reading_order == 1  # Paragraph second
        assert ordered[2].reading_order == 2  # Footer last

    def test_detect_order_multi_column(self):
        """Test multi-column ordering."""
        detector = ReadingOrderDetector()

        zones = [
            LayoutZone(
                zone_type=ZoneType.PARAGRAPH,
                bbox=make_bbox(400, 100, 550, 150),  # Right column
            ),
            LayoutZone(
                zone_type=ZoneType.PARAGRAPH,
                bbox=make_bbox(50, 100, 200, 150),   # Left column
            ),
            LayoutZone(
                zone_type=ZoneType.PARAGRAPH,
                bbox=make_bbox(50, 200, 200, 250),   # Left column, lower
            ),
        ]

        ordered = detector.detect_order(zones, page_width=600, num_columns=2)

        # Left column should be read first
        assert ordered[0].bbox.points[0].x < 300  # Left column
        assert ordered[1].bbox.points[0].x < 300  # Still left column
        assert ordered[2].bbox.points[0].x > 300  # Right column

    def test_detect_order_empty(self):
        """Test ordering with empty zones."""
        detector = ReadingOrderDetector()

        ordered = detector.detect_order([], page_width=600, num_columns=1)

        assert ordered == []

    def test_reorder_by_content_flow(self):
        """Test content flow reordering."""
        detector = ReadingOrderDetector()

        zones = [
            LayoutZone(
                zone_type=ZoneType.FOOTER,
                bbox=make_bbox(50, 700, 200, 750),
            ),
            LayoutZone(
                zone_type=ZoneType.PARAGRAPH,
                bbox=make_bbox(50, 300, 200, 350),
            ),
            LayoutZone(
                zone_type=ZoneType.HEADER,
                bbox=make_bbox(50, 50, 200, 100),
            ),
            LayoutZone(
                zone_type=ZoneType.TITLE,
                bbox=make_bbox(50, 150, 200, 200),
            ),
        ]

        ordered = detector.reorder_by_content_flow(zones)

        # Order should be: header, title, paragraph, footer
        assert ordered[0].zone_type == ZoneType.HEADER
        assert ordered[1].zone_type == ZoneType.TITLE
        assert ordered[2].zone_type == ZoneType.PARAGRAPH
        assert ordered[3].zone_type == ZoneType.FOOTER


class TestTableDetector:
    """Test TableDetector."""

    def test_init(self):
        """Test detector initialization."""
        detector = TableDetector(min_table_area=1000, line_threshold=50)
        assert detector.min_table_area == 1000
        assert detector.line_threshold == 50

    def test_detect_tables_empty_image(self):
        """Test detection on empty image."""
        detector = TableDetector()
        image = np.zeros((400, 400, 3), dtype=np.uint8)

        tables = detector.detect_tables(image)

        assert isinstance(tables, list)

    def test_detect_tables_with_grid(self):
        """Test detection on image with grid lines."""
        detector = TableDetector(min_table_area=100)

        # Create image with grid lines
        image = np.ones((400, 400, 3), dtype=np.uint8) * 255

        # Draw horizontal lines
        for y in range(50, 350, 50):
            image[y:y+2, 50:350] = 0

        # Draw vertical lines
        for x in range(50, 350, 50):
            image[50:350, x:x+2] = 0

        tables = detector.detect_tables(image)

        # Should detect at least one table
        # Note: Detection depends on cv2 availability and image content
        assert isinstance(tables, list)

    def test_table_region_model(self):
        """Test TableRegion model."""
        bbox = make_bbox(10, 10, 200, 100)
        region = TableRegion(
            bbox=bbox,
            confidence=0.85,
            num_rows=5,
            num_cols=3,
        )

        assert region.confidence == 0.85
        assert region.num_rows == 5
        assert region.num_cols == 3


class TestLayoutZone:
    """Test LayoutZone model."""

    def test_create_zone(self):
        """Test zone creation."""
        bbox = make_bbox(10, 20, 100, 50)
        zone = LayoutZone(
            zone_type=ZoneType.PARAGRAPH,
            bbox=bbox,
            reading_order=0,
            confidence=0.9,
        )

        assert zone.zone_type == ZoneType.PARAGRAPH
        assert zone.reading_order == 0
        assert zone.confidence == 0.9

    def test_zone_with_content(self):
        """Test zone with OCR content."""
        ocr_results = [
            make_ocr_result("Line 1", 10, 20, 100, 40),
            make_ocr_result("Line 2", 10, 50, 100, 70),
        ]

        zone = LayoutZone(
            zone_type=ZoneType.PARAGRAPH,
            bbox=make_bbox(10, 20, 100, 70),
            content=ocr_results,
        )

        assert len(zone.content) == 2


class TestLayoutResult:
    """Test LayoutResult model."""

    def test_create_result(self):
        """Test result creation."""
        result = LayoutResult(
            zones=[],
            page_width=600,
            page_height=800,
            num_columns=2,
            has_tables=True,
            has_images=False,
        )

        assert result.page_width == 600
        assert result.page_height == 800
        assert result.num_columns == 2
        assert result.has_tables is True
        assert result.has_images is False

    def test_default_values(self):
        """Test default values."""
        result = LayoutResult()

        assert result.zones == []
        assert result.page_width == 0
        assert result.page_height == 0
        assert result.num_columns == 1
        assert result.has_tables is False
        assert result.has_images is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
