"""
Suggestion service for auto-correction and improvements.

This service provides intelligent suggestions for correcting OCR errors,
improving text quality, and detecting common issues.
"""

import re
from typing import List, Dict, Optional, Set
from dataclasses import dataclass
from collections import Counter

from src.models.ocr_result import OCRResult


@dataclass
class Suggestion:
    """
    A suggestion for correcting or improving an OCR result.

    Attributes:
        result_id: ID of the OCR result
        original_text: Original text from OCR
        suggested_text: Suggested corrected text
        confidence: Confidence score for the suggestion (0.0 to 1.0)
        reason: Reason for the suggestion
        rule_name: Name of the rule that generated this suggestion
        auto_apply: Whether this suggestion can be auto-applied
    """
    result_id: str
    original_text: str
    suggested_text: str
    confidence: float
    reason: str
    rule_name: str
    auto_apply: bool = False

    def __str__(self) -> str:
        return f"{self.original_text} → {self.suggested_text} ({self.confidence:.2%})"


class SuggestionService:
    """
    Service for providing OCR correction suggestions.

    Uses various rules and heuristics to detect and suggest corrections
    for common OCR errors.
    """

    def __init__(self):
        """Initialize the suggestion service."""
        # Common OCR misrecognitions
        self._common_substitutions = {
            '0': 'O',  # Zero to letter O
            'O': '0',  # Letter O to zero
            '1': 'I',  # One to letter I
            'I': '1',  # Letter I to one
            '5': 'S',  # Five to letter S
            'S': '5',  # Letter S to five
            '8': 'B',  # Eight to letter B
            'B': '8',  # Letter B to eight
        }

        # Common words dictionary (can be expanded)
        self._common_words: Set[str] = {
            'invoice', 'receipt', 'total', 'subtotal', 'tax', 'date',
            'amount', 'quantity', 'price', 'description', 'customer',
            'address', 'phone', 'email', 'company', 'payment', 'balance',
        }

        # Currency patterns
        self._currency_pattern = re.compile(r'[$€£¥]\s*[\d,]+\.?\d*')

        # Date patterns
        self._date_patterns = [
            re.compile(r'\d{2}/\d{2}/\d{4}'),  # MM/DD/YYYY
            re.compile(r'\d{2}-\d{2}-\d{4}'),  # MM-DD-YYYY
            re.compile(r'\d{4}-\d{2}-\d{2}'),  # YYYY-MM-DD
        ]

        # Email pattern
        self._email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

        # Phone pattern
        self._phone_pattern = re.compile(r'[\d\s\-\(\)]{10,}')

    def get_suggestions(
        self,
        result: OCRResult,
        min_confidence: float = 0.5
    ) -> List[Suggestion]:
        """
        Get all suggestions for an OCR result.

        Args:
            result: The OCR result to analyze
            min_confidence: Minimum confidence threshold for suggestions

        Returns:
            List of suggestions
        """
        suggestions: List[Suggestion] = []

        # Check if result needs improvement
        if result.is_verified or result.confidence > 0.95:
            return suggestions

        # Apply various suggestion rules
        suggestions.extend(self._suggest_whitespace_fixes(result))
        suggestions.extend(self._suggest_number_letter_fixes(result))
        suggestions.extend(self._suggest_currency_fixes(result))
        suggestions.extend(self._suggest_date_fixes(result))
        suggestions.extend(self._suggest_case_fixes(result))
        suggestions.extend(self._suggest_punctuation_fixes(result))
        suggestions.extend(self._suggest_common_word_fixes(result))

        # Filter by minimum confidence
        suggestions = [s for s in suggestions if s.confidence >= min_confidence]

        # Sort by confidence (highest first)
        suggestions.sort(key=lambda s: s.confidence, reverse=True)

        return suggestions

    def _suggest_whitespace_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes for whitespace issues."""
        suggestions = []
        text = result.current_text

        # Remove multiple spaces
        if '  ' in text:
            suggested = re.sub(r'\s+', ' ', text)
            suggestions.append(Suggestion(
                result_id=result.id,
                original_text=text,
                suggested_text=suggested,
                confidence=0.9,
                reason="Multiple spaces detected",
                rule_name="whitespace_normalization",
                auto_apply=True
            ))

        # Remove leading/trailing whitespace
        if text != text.strip():
            suggested = text.strip()
            suggestions.append(Suggestion(
                result_id=result.id,
                original_text=text,
                suggested_text=suggested,
                confidence=0.95,
                reason="Leading or trailing whitespace detected",
                rule_name="whitespace_trim",
                auto_apply=True
            ))

        return suggestions

    def _suggest_number_letter_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes for number/letter confusion."""
        suggestions = []
        text = result.current_text

        # Check for numbers in words
        if re.search(r'[a-zA-Z]{2,}[0O1I5S8B][a-zA-Z]{2,}', text):
            # Try common substitutions
            suggested = text
            for wrong, correct in self._common_substitutions.items():
                suggested = suggested.replace(wrong, correct)

            if suggested != text:
                suggestions.append(Suggestion(
                    result_id=result.id,
                    original_text=text,
                    suggested_text=suggested,
                    confidence=0.7,
                    reason="Possible number/letter confusion in word",
                    rule_name="number_letter_substitution",
                    auto_apply=False
                ))

        # Check for letters in numbers
        if re.search(r'\d+[OI]\d+', text):
            suggested = text.replace('O', '0').replace('I', '1')
            suggestions.append(Suggestion(
                result_id=result.id,
                original_text=text,
                suggested_text=suggested,
                confidence=0.85,
                reason="Possible letters in numeric sequence",
                rule_name="letter_to_number",
                auto_apply=False
            ))

        return suggestions

    def _suggest_currency_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes for currency amounts."""
        suggestions = []
        text = result.current_text

        # Check for malformed currency
        if re.search(r'[$€£¥]', text):
            # Fix space between currency symbol and amount
            if re.search(r'[$€£¥]\s+\d', text):
                suggested = re.sub(r'([$€£¥])\s+', r'\1', text)
                suggestions.append(Suggestion(
                    result_id=result.id,
                    original_text=text,
                    suggested_text=suggested,
                    confidence=0.9,
                    reason="Extra space after currency symbol",
                    rule_name="currency_spacing",
                    auto_apply=True
                ))

            # Fix missing decimal point
            if re.search(r'[$€£¥]\d+\s+\d{2}(?!\d)', text):
                suggested = re.sub(r'([$€£¥]\d+)\s+(\d{2})(?!\d)', r'\1.\2', text)
                suggestions.append(Suggestion(
                    result_id=result.id,
                    original_text=text,
                    suggested_text=suggested,
                    confidence=0.8,
                    reason="Possible missing decimal point in currency",
                    rule_name="currency_decimal",
                    auto_apply=False
                ))

        return suggestions

    def _suggest_date_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes for dates."""
        suggestions = []
        text = result.current_text

        # Check for dates with wrong separators
        if re.search(r'\d{2}[/.]\d{2}[/.]\d{4}', text):
            # Normalize to forward slash
            if '-' in text or '.' in text:
                suggested = re.sub(r'(\d{2})[-.](\d{2})[-.](\d{4})', r'\1/\2/\3', text)
                suggestions.append(Suggestion(
                    result_id=result.id,
                    original_text=text,
                    suggested_text=suggested,
                    confidence=0.85,
                    reason="Normalize date separator",
                    rule_name="date_normalization",
                    auto_apply=False
                ))

        return suggestions

    def _suggest_case_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes for capitalization."""
        suggestions = []
        text = result.current_text

        # Check if all caps (common OCR issue)
        if text.isupper() and len(text) > 3:
            # Suggest title case for likely labels
            label_keywords = ['invoice', 'receipt', 'total', 'subtotal', 'tax', 'date']
            if any(keyword in text.lower() for keyword in label_keywords):
                suggested = text.title()
                suggestions.append(Suggestion(
                    result_id=result.id,
                    original_text=text,
                    suggested_text=suggested,
                    confidence=0.7,
                    reason="Text is all uppercase, suggest title case",
                    rule_name="case_normalization",
                    auto_apply=False
                ))

        return suggestions

    def _suggest_punctuation_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes for punctuation."""
        suggestions = []
        text = result.current_text

        # Fix comma instead of period in decimals
        if re.search(r'\d+,\d{2}(?!\d)', text):
            suggested = re.sub(r'(\d+),(\d{2})(?!\d)', r'\1.\2', text)
            suggestions.append(Suggestion(
                result_id=result.id,
                original_text=text,
                suggested_text=suggested,
                confidence=0.85,
                reason="Comma in decimal number (should be period)",
                rule_name="decimal_punctuation",
                auto_apply=False
            ))

        return suggestions

    def _suggest_common_word_fixes(self, result: OCRResult) -> List[Suggestion]:
        """Suggest fixes based on common words."""
        suggestions = []
        text = result.current_text.lower()

        # Check for near-matches to common words
        words = text.split()
        for word in words:
            if len(word) < 3:
                continue

            # Find similar common words (simple edit distance check)
            for common_word in self._common_words:
                if self._is_similar(word, common_word):
                    suggested = result.current_text.replace(word, common_word)
                    suggestions.append(Suggestion(
                        result_id=result.id,
                        original_text=result.current_text,
                        suggested_text=suggested,
                        confidence=0.6,
                        reason=f"Possible misspelling of '{common_word}'",
                        rule_name="common_word_correction",
                        auto_apply=False
                    ))

        return suggestions

    def auto_correct(
        self,
        result: OCRResult,
        confidence_threshold: float = 0.9
    ) -> Optional[str]:
        """
        Automatically apply high-confidence corrections.

        Args:
            result: The OCR result to correct
            confidence_threshold: Minimum confidence to auto-apply

        Returns:
            Corrected text if suggestions were applied, None otherwise
        """
        suggestions = self.get_suggestions(result, min_confidence=confidence_threshold)

        # Apply only auto-applicable suggestions
        auto_suggestions = [s for s in suggestions if s.auto_apply]

        if not auto_suggestions:
            return None

        # Apply the highest confidence suggestion
        best_suggestion = max(auto_suggestions, key=lambda s: s.confidence)
        return best_suggestion.suggested_text

    def get_suggestions_batch(
        self,
        results: List[OCRResult],
        min_confidence: float = 0.5
    ) -> Dict[str, List[Suggestion]]:
        """
        Get suggestions for multiple OCR results.

        Args:
            results: List of OCR results
            min_confidence: Minimum confidence threshold

        Returns:
            Dictionary mapping result IDs to their suggestions
        """
        return {
            result.id: self.get_suggestions(result, min_confidence)
            for result in results
        }

    def get_statistics(
        self,
        results: List[OCRResult]
    ) -> Dict[str, any]:
        """
        Get statistics about suggestions for a list of results.

        Args:
            results: List of OCR results

        Returns:
            Dictionary containing suggestion statistics
        """
        all_suggestions = []
        for result in results:
            all_suggestions.extend(self.get_suggestions(result))

        if not all_suggestions:
            return {
                "total_suggestions": 0,
                "auto_applicable": 0,
                "average_confidence": 0.0,
                "by_rule": {},
            }

        auto_applicable = sum(1 for s in all_suggestions if s.auto_apply)
        avg_confidence = sum(s.confidence for s in all_suggestions) / len(all_suggestions)

        # Count by rule
        rule_counts = Counter(s.rule_name for s in all_suggestions)

        return {
            "total_suggestions": len(all_suggestions),
            "auto_applicable": auto_applicable,
            "average_confidence": avg_confidence,
            "by_rule": dict(rule_counts),
        }

    @staticmethod
    def _is_similar(word1: str, word2: str, max_distance: int = 2) -> bool:
        """
        Check if two words are similar (simple Levenshtein distance).

        Args:
            word1: First word
            word2: Second word
            max_distance: Maximum edit distance to consider similar

        Returns:
            True if words are similar
        """
        if abs(len(word1) - len(word2)) > max_distance:
            return False

        # Simple Levenshtein distance
        if len(word1) < len(word2):
            word1, word2 = word2, word1

        if len(word2) == 0:
            return len(word1) <= max_distance

        previous_row = range(len(word2) + 1)
        for i, c1 in enumerate(word1):
            current_row = [i + 1]
            for j, c2 in enumerate(word2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1] <= max_distance


__all__ = ["Suggestion", "SuggestionService"]
