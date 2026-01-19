"""
Language Detection Module

Provides language detection capabilities using langdetect library
with support for batch processing and mixed-language detection.
"""

import logging
from typing import List, Tuple, Dict, Optional
from collections import Counter
import re

try:
    from langdetect import detect, detect_langs, DetectorFactory, LangDetectException
    # Set seed for consistent results
    DetectorFactory.seed = 0
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False
    logging.warning("langdetect not installed. Install with: pip install langdetect")


logger = logging.getLogger(__name__)


class LanguageDetector:
    """
    Language detection service with support for single and batch detection.

    Features:
    - Single text language detection with confidence scores
    - Batch processing for multiple texts
    - Mixed language detection
    - Fallback to heuristic-based detection

    Example:
        >>> detector = LanguageDetector()
        >>> lang, conf = detector.detect("Hello world")
        >>> print(f"Language: {lang}, Confidence: {conf}")
        Language: en, Confidence: 0.99
    """

    # Character range patterns for heuristic detection
    LANGUAGE_PATTERNS = {
        'zh': re.compile(r'[\u4e00-\u9fff]'),  # Chinese
        'ja': re.compile(r'[\u3040-\u309f\u30a0-\u30ff]'),  # Japanese
        'ko': re.compile(r'[\uac00-\ud7af]'),  # Korean
        'ar': re.compile(r'[\u0600-\u06ff]'),  # Arabic
        'th': re.compile(r'[\u0e00-\u0e7f]'),  # Thai
        'vi': re.compile(r'[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]'),
        'ru': re.compile(r'[а-яА-ЯёЁ]'),  # Russian/Cyrillic
    }

    def __init__(self, default_language: str = "en", min_confidence: float = 0.5):
        """
        Initialize the language detector.

        Args:
            default_language: Fallback language code if detection fails
            min_confidence: Minimum confidence threshold for valid detection
        """
        self.default_language = default_language
        self.min_confidence = min_confidence

        if not LANGDETECT_AVAILABLE:
            logger.warning(
                "langdetect library not available. Using heuristic detection only. "
                "Install with: pip install langdetect"
            )

    def detect(self, text: str) -> Tuple[str, float]:
        """
        Detect the language of a single text.

        Args:
            text: Input text to analyze

        Returns:
            Tuple of (language_code, confidence_score)

        Example:
            >>> detector = LanguageDetector()
            >>> lang, conf = detector.detect("Bonjour le monde")
            >>> print(lang)  # 'fr'
        """
        if not text or not text.strip():
            return self.default_language, 0.0

        text = text.strip()

        # Try heuristic detection first for specific scripts
        heuristic_result = self._heuristic_detect(text)
        if heuristic_result:
            return heuristic_result

        # Fall back to langdetect if available
        if LANGDETECT_AVAILABLE:
            try:
                lang_probs = detect_langs(text)
                if lang_probs:
                    best_match = lang_probs[0]
                    return best_match.lang, best_match.prob
            except LangDetectException as e:
                logger.warning(f"Language detection failed: {e}")

        return self.default_language, 0.0

    def detect_batch(self, texts: List[str]) -> List[Tuple[str, float]]:
        """
        Detect languages for multiple texts in batch.

        Args:
            texts: List of text strings to analyze

        Returns:
            List of tuples (language_code, confidence_score)

        Example:
            >>> detector = LanguageDetector()
            >>> results = detector.detect_batch(["Hello", "Bonjour", "Hola"])
            >>> for lang, conf in results:
            ...     print(f"{lang}: {conf:.2f}")
        """
        return [self.detect(text) for text in texts]

    def is_mixed_language(
        self,
        text: str,
        threshold: float = 0.3,
        min_length: int = 50
    ) -> bool:
        """
        Check if text contains mixed languages.

        Args:
            text: Input text to analyze
            threshold: Minimum proportion for secondary language
            min_length: Minimum text length for reliable detection

        Returns:
            True if text appears to be mixed language

        Example:
            >>> detector = LanguageDetector()
            >>> detector.is_mixed_language("Hello world. Bonjour le monde.")
            True
        """
        if not text or len(text) < min_length:
            return False

        # Split text into segments and detect each
        segments = self._split_into_segments(text)
        if len(segments) < 2:
            return False

        # Detect language for each segment
        languages = []
        for segment in segments:
            if len(segment.strip()) > 10:  # Ignore very short segments
                lang, conf = self.detect(segment)
                if conf >= self.min_confidence:
                    languages.append(lang)

        # Check if we have multiple significant languages
        if len(languages) < 2:
            return False

        lang_counts = Counter(languages)
        total = len(languages)
        most_common = lang_counts.most_common(2)

        if len(most_common) >= 2:
            primary_ratio = most_common[0][1] / total
            secondary_ratio = most_common[1][1] / total
            return secondary_ratio >= threshold

        return False

    def get_language_distribution(self, text: str) -> Dict[str, float]:
        """
        Get distribution of languages in text.

        Args:
            text: Input text to analyze

        Returns:
            Dictionary mapping language codes to probability scores
        """
        if not text or not LANGDETECT_AVAILABLE:
            return {self.default_language: 1.0}

        try:
            lang_probs = detect_langs(text)
            return {lp.lang: lp.prob for lp in lang_probs}
        except LangDetectException:
            return {self.default_language: 1.0}

    def _heuristic_detect(self, text: str) -> Optional[Tuple[str, float]]:
        """
        Detect language using character-based heuristics.

        This is useful for scripts that are easily identifiable
        (Chinese, Japanese, Korean, Arabic, etc.)
        """
        char_counts = {lang: 0 for lang in self.LANGUAGE_PATTERNS}
        total_chars = len([c for c in text if not c.isspace()])

        if total_chars == 0:
            return None

        for lang, pattern in self.LANGUAGE_PATTERNS.items():
            matches = pattern.findall(text)
            char_counts[lang] = len(matches)

        # Find language with most matching characters
        max_lang = max(char_counts, key=char_counts.get)
        max_count = char_counts[max_lang]

        if max_count > 0:
            confidence = max_count / total_chars
            if confidence >= 0.3:  # At least 30% of characters match
                return max_lang, min(confidence * 1.2, 1.0)  # Boost confidence

        return None

    def _split_into_segments(
        self,
        text: str,
        max_segment_length: int = 100
    ) -> List[str]:
        """
        Split text into segments for mixed language detection.

        Segments are created by:
        1. Sentence boundaries (. ! ?)
        2. Maximum segment length
        """
        # Split by sentence boundaries
        sentence_pattern = r'[.!?]+\s+'
        segments = re.split(sentence_pattern, text)

        # Further split long segments
        result = []
        for segment in segments:
            if len(segment) <= max_segment_length:
                result.append(segment)
            else:
                # Split by whitespace
                words = segment.split()
                current = []
                current_length = 0

                for word in words:
                    if current_length + len(word) > max_segment_length:
                        if current:
                            result.append(' '.join(current))
                        current = [word]
                        current_length = len(word)
                    else:
                        current.append(word)
                        current_length += len(word) + 1

                if current:
                    result.append(' '.join(current))

        return [s for s in result if s.strip()]

    def supported_languages(self) -> List[str]:
        """
        Get list of supported language codes.

        Returns:
            List of ISO 639-1 language codes
        """
        # Common languages supported by langdetect
        return [
            'af', 'ar', 'bg', 'bn', 'ca', 'cs', 'cy', 'da', 'de', 'el',
            'en', 'es', 'et', 'fa', 'fi', 'fr', 'gu', 'he', 'hi', 'hr',
            'hu', 'id', 'it', 'ja', 'kn', 'ko', 'lt', 'lv', 'mk', 'ml',
            'mr', 'ne', 'nl', 'no', 'pa', 'pl', 'pt', 'ro', 'ru', 'sk',
            'sl', 'so', 'sq', 'sv', 'sw', 'ta', 'te', 'th', 'tl', 'tr',
            'uk', 'ur', 'vi', 'zh-cn', 'zh-tw'
        ]
