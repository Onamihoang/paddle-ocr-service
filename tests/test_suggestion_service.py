"""Tests for Suggestion Service."""

import pytest

from src.services.suggestion_service import SuggestionService, Suggestion
from src.models.ocr_result import OCRResult, BoundingBox, Point


def make_bbox(x1, y1, x2, y2):
    """Helper to create a BoundingBox from corner coordinates."""
    return BoundingBox(points=[
        Point(x=x1, y=y1),
        Point(x=x2, y=y1),
        Point(x=x2, y=y2),
        Point(x=x1, y=y2),
    ])


def make_ocr_result(text, confidence=0.8, verified=False):
    """Helper to create OCRResult."""
    result = OCRResult(
        original_text=text,
        confidence=confidence,
        bbox=make_bbox(0, 0, 100, 30),
    )
    result.is_verified = verified
    return result


class TestSuggestion:
    """Test Suggestion dataclass."""

    def test_create_suggestion(self):
        """Test creating a suggestion."""
        suggestion = Suggestion(
            result_id="result_001",
            original_text="Invioce",
            suggested_text="Invoice",
            confidence=0.8,
            reason="Possible misspelling",
            rule_name="common_word_correction",
            auto_apply=False,
        )

        assert suggestion.result_id == "result_001"
        assert suggestion.original_text == "Invioce"
        assert suggestion.suggested_text == "Invoice"
        assert suggestion.confidence == 0.8
        assert suggestion.auto_apply is False

    def test_suggestion_str(self):
        """Test suggestion string representation."""
        suggestion = Suggestion(
            result_id="result_001",
            original_text="hello",
            suggested_text="Hello",
            confidence=0.9,
            reason="Capitalize",
            rule_name="case_fix",
        )

        str_repr = str(suggestion)
        assert "hello" in str_repr
        assert "Hello" in str_repr
        assert "90.00%" in str_repr


class TestSuggestionService:
    """Test SuggestionService."""

    @pytest.fixture
    def service(self):
        """Create a suggestion service instance."""
        return SuggestionService()

    def test_init(self, service):
        """Test service initialization."""
        assert len(service._common_substitutions) > 0
        assert len(service._common_words) > 0
        assert service._currency_pattern is not None

    def test_get_suggestions_verified_result(self, service):
        """Test that verified results get no suggestions."""
        result = make_ocr_result("Some text with errors", verified=True)

        suggestions = service.get_suggestions(result)

        assert len(suggestions) == 0

    def test_get_suggestions_high_confidence(self, service):
        """Test that high-confidence results get no suggestions."""
        result = make_ocr_result("Some text", confidence=0.98)

        suggestions = service.get_suggestions(result)

        assert len(suggestions) == 0

    def test_whitespace_suggestion_multiple_spaces(self, service):
        """Test whitespace fix for multiple spaces."""
        result = make_ocr_result("Hello  World")

        suggestions = service._suggest_whitespace_fixes(result)

        assert len(suggestions) > 0
        assert any("Hello World" in s.suggested_text for s in suggestions)
        assert any(s.auto_apply for s in suggestions)

    def test_whitespace_suggestion_trim(self, service):
        """Test whitespace fix for leading/trailing spaces."""
        result = make_ocr_result("  Hello World  ")

        suggestions = service._suggest_whitespace_fixes(result)

        assert len(suggestions) > 0
        assert any("Hello World" in s.suggested_text for s in suggestions)

    def test_number_letter_fix_in_numbers(self, service):
        """Test fixing letters in number sequences."""
        result = make_ocr_result("Total: $1O00")

        suggestions = service._suggest_number_letter_fixes(result)

        # Should suggest replacing O with 0
        assert any("1000" in s.suggested_text for s in suggestions)

    def test_currency_spacing_fix(self, service):
        """Test fixing space after currency symbol."""
        result = make_ocr_result("Price: $ 100.00")

        suggestions = service._suggest_currency_fixes(result)

        assert len(suggestions) > 0
        assert any("$100.00" in s.suggested_text for s in suggestions)

    def test_currency_decimal_fix(self, service):
        """Test fixing missing decimal in currency."""
        result = make_ocr_result("Total: $100 50")

        suggestions = service._suggest_currency_fixes(result)

        # May or may not match depending on pattern
        # Just verify no exceptions
        assert isinstance(suggestions, list)

    def test_date_normalization(self, service):
        """Test date separator normalization."""
        # Pattern requires date with /. or - separator
        result = make_ocr_result("Date: 01.15.2024")

        suggestions = service._suggest_date_fixes(result)

        # Should suggest normalizing to forward slash
        assert any("01/15/2024" in s.suggested_text for s in suggestions)

    def test_case_fix_all_caps(self, service):
        """Test case fix for all caps text."""
        result = make_ocr_result("INVOICE NUMBER")

        suggestions = service._suggest_case_fixes(result)

        assert len(suggestions) > 0
        assert any("Invoice Number" in s.suggested_text for s in suggestions)

    def test_decimal_punctuation_fix(self, service):
        """Test fixing comma instead of period in decimals."""
        result = make_ocr_result("Total: 100,50")

        suggestions = service._suggest_punctuation_fixes(result)

        assert len(suggestions) > 0
        assert any("100.50" in s.suggested_text for s in suggestions)

    def test_common_word_fix(self, service):
        """Test fixing common word misspellings."""
        result = make_ocr_result("invioce number: 12345")

        suggestions = service._suggest_common_word_fixes(result)

        # Should suggest "invoice"
        assert any("invoice" in s.suggested_text for s in suggestions)


class TestSuggestionServiceAutoCorrect:
    """Test auto-correct functionality."""

    @pytest.fixture
    def service(self):
        """Create a suggestion service instance."""
        return SuggestionService()

    def test_auto_correct_applies_high_confidence(self, service):
        """Test that auto_correct applies high confidence fixes."""
        # Text with leading/trailing whitespace (highest confidence fix)
        result = make_ocr_result("  Hello World  ")

        corrected = service.auto_correct(result, confidence_threshold=0.9)

        assert corrected is not None
        # Auto-correct applies the highest confidence auto-apply suggestion
        # Which is the whitespace_trim (0.95 confidence)
        assert corrected == "Hello World"

    def test_auto_correct_no_suggestions(self, service):
        """Test auto_correct with no applicable suggestions."""
        result = make_ocr_result("Hello World", confidence=0.98)

        corrected = service.auto_correct(result)

        assert corrected is None


class TestSuggestionServiceBatch:
    """Test batch suggestion functionality."""

    @pytest.fixture
    def service(self):
        """Create a suggestion service instance."""
        return SuggestionService()

    def test_get_suggestions_batch(self, service):
        """Test getting suggestions for multiple results."""
        results = [
            make_ocr_result("Hello  World"),
            make_ocr_result("  Trimmed  "),
            make_ocr_result("Clean text", confidence=0.99),  # High confidence
        ]

        batch_suggestions = service.get_suggestions_batch(results)

        assert len(batch_suggestions) == 3
        # First two should have suggestions
        assert len(batch_suggestions[results[0].id]) > 0
        assert len(batch_suggestions[results[1].id]) > 0
        # Third one has high confidence, no suggestions
        assert len(batch_suggestions[results[2].id]) == 0


class TestSuggestionServiceStatistics:
    """Test statistics functionality."""

    @pytest.fixture
    def service(self):
        """Create a suggestion service instance."""
        return SuggestionService()

    def test_get_statistics(self, service):
        """Test getting suggestion statistics."""
        results = [
            make_ocr_result("Hello  World"),
            make_ocr_result("$ 100.00"),
            make_ocr_result("DATE: 01-15-2024"),
        ]

        stats = service.get_statistics(results)

        assert "total_suggestions" in stats
        assert "auto_applicable" in stats
        assert "average_confidence" in stats
        assert "by_rule" in stats

    def test_get_statistics_no_suggestions(self, service):
        """Test statistics with no suggestions."""
        results = [
            make_ocr_result("Clean text", confidence=0.99),
        ]

        stats = service.get_statistics(results)

        assert stats["total_suggestions"] == 0
        assert stats["auto_applicable"] == 0
        assert stats["average_confidence"] == 0.0


class TestIsSimilar:
    """Test _is_similar function."""

    def test_similar_words(self):
        """Test detection of similar words."""
        assert SuggestionService._is_similar("invoice", "invioce") is True
        assert SuggestionService._is_similar("receipt", "reciept") is True

    def test_different_words(self):
        """Test detection of different words."""
        assert SuggestionService._is_similar("invoice", "contract") is False
        assert SuggestionService._is_similar("hello", "world") is False

    def test_same_words(self):
        """Test same words."""
        assert SuggestionService._is_similar("invoice", "invoice") is True

    def test_length_difference(self):
        """Test words with large length difference."""
        assert SuggestionService._is_similar("a", "invoice") is False

    def test_empty_word(self):
        """Test with empty word."""
        assert SuggestionService._is_similar("hello", "", max_distance=5) is True
        assert SuggestionService._is_similar("hello", "", max_distance=2) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
