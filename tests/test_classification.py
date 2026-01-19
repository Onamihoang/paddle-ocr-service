"""Tests for Document Classification module."""

import pytest
import numpy as np
from PIL import Image

from src.classification.document_classifier import DocumentClassifier
from src.models.document import DocumentType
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


class TestDocumentClassifier:
    """Test DocumentClassifier."""

    def test_init(self):
        """Test classifier initialization."""
        classifier = DocumentClassifier()
        assert classifier._keyword_patterns is not None
        assert len(classifier._keyword_patterns) > 0

    def test_init_with_model_path(self):
        """Test initialization with model path."""
        classifier = DocumentClassifier(model_path="/path/to/model")
        assert classifier.model_path == "/path/to/model"

    def test_classify_returns_unknown_for_image_only(self):
        """Test classify returns unknown when only image provided."""
        classifier = DocumentClassifier()
        doc_type, confidence = classifier.classify("test_image.jpg")

        # Without OCR, should return UNKNOWN
        assert doc_type == DocumentType.UNKNOWN
        assert confidence == 0.0


class TestDocumentClassifierKeywordMatching:
    """Test keyword-based classification."""

    @pytest.fixture
    def classifier(self):
        """Create a classifier instance."""
        return DocumentClassifier()

    def test_classify_invoice_text(self, classifier):
        """Test classifying invoice text."""
        text = "INVOICE Number: 12345 Subtotal: $100.00 Tax: $10.00 Total Amount: $110.00"

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.INVOICE
        assert confidence > 0.0

    def test_classify_receipt_text(self, classifier):
        """Test classifying receipt text."""
        text = "Receipt Store Name Purchase Total: $50.00 Cash: $60.00 Change: $10.00 Thank you"

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.RECEIPT
        assert confidence > 0.0

    def test_classify_id_card_text(self, classifier):
        """Test classifying ID card text."""
        text = "Identity Card ID No: 123456789 Date of Birth: 01/01/1990 Nationality: USA Sex: M"

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.ID_CARD
        assert confidence > 0.0

    def test_classify_contract_text(self, classifier):
        """Test classifying contract text."""
        text = "Contract Agreement between Party A and Party B. Whereas terms and conditions apply. Signature required."

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.CONTRACT
        assert confidence > 0.0

    def test_classify_form_text(self, classifier):
        """Test classifying form text."""
        text = "Application Form Please fill in all sections. Applicant Name: Phone: Email: Check one: Yes/No"

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.FORM
        assert confidence > 0.0

    def test_classify_table_text(self, classifier):
        """Test classifying table text."""
        text = "No. Description Quantity Price Amount Item 1 Widget 10 $5.00 $50.00 Total: $50.00"

        doc_type, confidence = classifier.classify_from_text(text)

        # Table or Invoice both have similar keywords
        assert doc_type in [DocumentType.TABLE, DocumentType.INVOICE]
        assert confidence > 0.0

    def test_classify_unknown_text(self, classifier):
        """Test classifying generic/unknown text."""
        text = "The quick brown fox jumps over the lazy dog."

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.UNKNOWN
        assert confidence == 0.0

    def test_classify_vietnamese_invoice(self, classifier):
        """Test classifying Vietnamese invoice."""
        text = "Hóa Đơn Số hóa đơn: 12345 Thuế: 10% Tổng cộng: 1,000,000 VND Thành tiền"

        doc_type, confidence = classifier.classify_from_text(text)

        assert doc_type == DocumentType.INVOICE
        assert confidence > 0.0


class TestDocumentClassifierWithOCRResults:
    """Test classification with OCR results."""

    @pytest.fixture
    def classifier(self):
        """Create a classifier instance."""
        return DocumentClassifier()

    def test_classify_from_ocr_results(self, classifier):
        """Test classification from OCR results."""
        ocr_results = [
            make_ocr_result("Invoice", 100, 50, 200, 80),
            make_ocr_result("Invoice Number: 12345", 100, 100, 300, 130),
            make_ocr_result("Subtotal: $100.00", 100, 150, 250, 180),
            make_ocr_result("Tax: $10.00", 100, 200, 200, 230),
            make_ocr_result("Total: $110.00", 100, 250, 250, 280),
        ]

        doc_type, confidence = classifier.classify_from_ocr_results(ocr_results)

        assert doc_type == DocumentType.INVOICE
        assert confidence > 0.0

    def test_classify_from_text_with_ocr_results(self, classifier):
        """Test classification using both text and OCR results for structure."""
        text = "Invoice Number: 12345 Subtotal: $100 Tax: $10 Total Amount: $110 Bill To: Customer"
        ocr_results = [
            make_ocr_result("Invoice", 100, 50, 200, 80),
            make_ocr_result("Number: 12345", 100, 100, 250, 130),
            make_ocr_result("Subtotal: $100", 100, 150, 250, 180),
            make_ocr_result("Tax: $10", 100, 200, 250, 230),
            make_ocr_result("Total Amount: $110", 100, 250, 300, 280),
        ]

        doc_type, confidence = classifier.classify_from_text(text, ocr_results)

        # Should classify as INVOICE (has more invoice-specific keywords)
        assert doc_type == DocumentType.INVOICE
        assert confidence > 0.0


class TestDocumentClassifierStructureAnalysis:
    """Test structure analysis methods."""

    @pytest.fixture
    def classifier(self):
        """Create a classifier instance."""
        return DocumentClassifier()

    def test_analyze_structure_few_elements(self, classifier):
        """Test structure analysis with few elements (like ID card)."""
        ocr_results = [
            make_ocr_result("Name: John", 50, 50, 200, 80),
            make_ocr_result("DOB: 01/01/90", 50, 100, 200, 130),
            make_ocr_result("ID: 12345", 50, 150, 200, 180),
        ]

        scores = classifier._analyze_structure(ocr_results)

        # Few elements should boost ID_CARD score
        assert scores[DocumentType.ID_CARD] > 0

    def test_has_table_structure(self, classifier):
        """Test table structure detection."""
        # Create results that look like a table
        ocr_results = []
        for row in range(5):
            for col in range(4):
                x = col * 100 + 50
                y = row * 30 + 100
                text = f"Cell {row}-{col}"
                ocr_results.append(make_ocr_result(text, x, y, x+80, y+25))

        has_table = classifier._has_table_structure(ocr_results)

        # Should detect table-like structure
        assert has_table is True

    def test_no_table_structure(self, classifier):
        """Test non-table structure detection."""
        ocr_results = [
            make_ocr_result("Line 1 text", 50, 50, 300, 80),
            make_ocr_result("Line 2 text", 50, 100, 300, 130),
            make_ocr_result("Line 3 text", 50, 150, 300, 180),
        ]

        has_table = classifier._has_table_structure(ocr_results)

        assert has_table is False

    def test_is_vertically_aligned(self, classifier):
        """Test vertical alignment detection."""
        # Vertically aligned (like receipt)
        x_positions = [100, 105, 98, 102, 100, 103]

        is_aligned = classifier._is_vertically_aligned(x_positions)

        # Use bool() to convert numpy bool to Python bool
        assert bool(is_aligned) is True

    def test_not_vertically_aligned(self, classifier):
        """Test non-vertical alignment detection."""
        # Spread across page
        x_positions = [50, 200, 350, 100, 400, 250]

        is_aligned = classifier._is_vertically_aligned(x_positions)

        assert bool(is_aligned) is False


class TestDocumentClassifierBatch:
    """Test batch classification."""

    def test_classify_batch(self):
        """Test batch classification of images."""
        classifier = DocumentClassifier()

        # Test with file paths
        images = ["image1.jpg", "image2.jpg", "image3.jpg"]
        results = classifier.classify_batch(images)

        assert len(results) == 3
        # All should be UNKNOWN without actual OCR
        for doc_type, confidence in results:
            assert doc_type == DocumentType.UNKNOWN


class TestKeywordPatterns:
    """Test keyword pattern compilation."""

    def test_patterns_compiled(self):
        """Test that patterns are compiled correctly."""
        classifier = DocumentClassifier()

        for doc_type in [
            DocumentType.INVOICE,
            DocumentType.RECEIPT,
            DocumentType.ID_CARD,
            DocumentType.CONTRACT,
            DocumentType.FORM,
            DocumentType.TABLE,
        ]:
            assert doc_type in classifier._keyword_patterns
            # Pattern should be compiled regex
            assert hasattr(classifier._keyword_patterns[doc_type], 'findall')

    def test_invoice_pattern_matches(self):
        """Test invoice pattern matching."""
        classifier = DocumentClassifier()
        pattern = classifier._keyword_patterns[DocumentType.INVOICE]

        text = "Invoice Number: 12345 Total Amount: $100"
        matches = pattern.findall(text.lower())

        assert len(matches) >= 2  # Should match "invoice" and "total amount"

    def test_case_insensitive_matching(self):
        """Test that matching is case insensitive."""
        classifier = DocumentClassifier()
        pattern = classifier._keyword_patterns[DocumentType.INVOICE]

        text = "INVOICE invoice Invoice"
        matches = pattern.findall(text.lower())

        assert len(matches) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
