"""
Spell Checker Module

Provides spell checking and correction capabilities for multiple languages.
Useful for post-processing OCR output to correct recognition errors.

Features:
- Multi-language support
- Word-level error detection
- Suggestion generation
- Automatic correction
- Custom dictionary support
"""

import logging
import re
from typing import List, Optional, Tuple, Set, Dict
from dataclasses import dataclass
from pathlib import Path

try:
    from spellchecker import SpellChecker as PySpellChecker
    PYSPELLCHECKER_AVAILABLE = True
except ImportError:
    PYSPELLCHECKER_AVAILABLE = False
    logging.warning(
        "pyspellchecker not installed. Install with: pip install pyspellchecker"
    )

try:
    import enchant
    ENCHANT_AVAILABLE = True
except ImportError:
    ENCHANT_AVAILABLE = False
    logging.warning(
        "pyenchant not installed (optional). Install with: pip install pyenchant"
    )


logger = logging.getLogger(__name__)


@dataclass
class SpellingError:
    """
    Represents a spelling error.

    Attributes:
        word: The misspelled word
        position: Character position in original text
        suggestions: List of correction suggestions
        confidence: Confidence score (0.0 to 1.0)
        context: Surrounding words for context-aware correction
    """
    word: str
    position: int
    suggestions: List[str]
    confidence: float = 0.0
    context: str = ""

    def __repr__(self) -> str:
        top_suggestion = self.suggestions[0] if self.suggestions else "?"
        return f"SpellingError('{self.word}' -> '{top_suggestion}', pos={self.position})"


class SpellChecker:
    """
    Multi-language spell checker with correction capabilities.

    Supports multiple backends:
    - pyspellchecker (pure Python, fast)
    - pyenchant (bindings to enchant library, more accurate)
    - Custom dictionary

    Example:
        >>> checker = SpellChecker(language="en")
        >>> errors = checker.check("Ths is a tesst")
        >>> for error in errors:
        ...     print(f"{error.word} -> {error.suggestions[0]}")
        Ths -> This
        tesst -> test
    """

    # Supported languages
    SUPPORTED_LANGUAGES = {
        'en', 'es', 'fr', 'de', 'pt', 'ru', 'ar', 'it', 'nl', 'pl',
        'uk', 'ro', 'cs', 'sv', 'da', 'fi', 'no', 'tr', 'he', 'el'
    }

    def __init__(
        self,
        language: str = "en",
        backend: str = "auto",
        custom_words: Optional[Set[str]] = None,
        case_sensitive: bool = False
    ):
        """
        Initialize spell checker.

        Args:
            language: Language code (ISO 639-1)
            backend: Backend to use ('pyspellchecker', 'enchant', 'auto')
            custom_words: Set of custom words to add to dictionary
            case_sensitive: Whether to consider case in spell checking
        """
        self.language = language
        self.case_sensitive = case_sensitive
        self.custom_words = custom_words or set()

        # Select backend
        if backend == "auto":
            if PYSPELLCHECKER_AVAILABLE:
                backend = "pyspellchecker"
            elif ENCHANT_AVAILABLE:
                backend = "enchant"
            else:
                raise ImportError(
                    "No spell checking backend available. Install one of:\n"
                    "  pip install pyspellchecker\n"
                    "  pip install pyenchant"
                )

        self.backend = backend
        self._spell_checker = None
        self._initialize_backend()

        logger.info(
            f"Initialized spell checker: language={language}, backend={backend}"
        )

    def _initialize_backend(self):
        """Initialize the spell checking backend."""
        if self.backend == "pyspellchecker":
            if not PYSPELLCHECKER_AVAILABLE:
                raise ImportError("pyspellchecker not available")

            self._spell_checker = PySpellChecker(language=self.language)

            # Add custom words
            if self.custom_words:
                self._spell_checker.word_frequency.load_words(self.custom_words)

        elif self.backend == "enchant":
            if not ENCHANT_AVAILABLE:
                raise ImportError("pyenchant not available")

            # Map language codes to enchant dictionary names
            lang_map = {
                'en': 'en_US',
                'es': 'es_ES',
                'fr': 'fr_FR',
                'de': 'de_DE',
                'pt': 'pt_PT',
                'it': 'it_IT',
                'nl': 'nl_NL',
                'ru': 'ru_RU',
            }

            dict_lang = lang_map.get(self.language, self.language)

            try:
                self._spell_checker = enchant.Dict(dict_lang)
            except enchant.errors.DictNotFoundError:
                logger.error(
                    f"Dictionary for '{dict_lang}' not found. "
                    f"Available: {enchant.list_languages()}"
                )
                raise

            # Add custom words
            if self.custom_words:
                for word in self.custom_words:
                    self._spell_checker.add(word)

        else:
            raise ValueError(f"Unknown backend: {self.backend}")

    def check(self, text: str) -> List[SpellingError]:
        """
        Check text for spelling errors.

        Args:
            text: Text to check

        Returns:
            List of SpellingError objects

        Example:
            >>> checker = SpellChecker()
            >>> errors = checker.check("Helo wrld")
            >>> print(len(errors))  # 2
        """
        if not text or not text.strip():
            return []

        errors = []

        # Tokenize text into words with positions
        words_with_positions = self._tokenize_with_positions(text)

        for word, position in words_with_positions:
            # Skip if word is in custom dictionary
            if word.lower() in {w.lower() for w in self.custom_words}:
                continue

            # Check if word is misspelled
            if not self._is_correct(word):
                suggestions = self.suggest(word)
                confidence = self._calculate_confidence(word, suggestions)

                # Get context (words before and after)
                context = self._get_context(text, position, word)

                error = SpellingError(
                    word=word,
                    position=position,
                    suggestions=suggestions,
                    confidence=confidence,
                    context=context
                )
                errors.append(error)

        logger.debug(f"Found {len(errors)} spelling errors in text")
        return errors

    def _is_correct(self, word: str) -> bool:
        """Check if a word is spelled correctly."""
        if not word or not word.strip():
            return True

        # Skip numbers, URLs, emails
        if self._is_special_token(word):
            return True

        if self.backend == "pyspellchecker":
            # pyspellchecker returns the word itself if correct
            result = self._spell_checker.correction(word)
            if not self.case_sensitive:
                return result.lower() == word.lower()
            return result == word

        elif self.backend == "enchant":
            return self._spell_checker.check(word)

        return True

    def suggest(self, word: str, max_suggestions: int = 5) -> List[str]:
        """
        Get spelling suggestions for a word.

        Args:
            word: Word to get suggestions for
            max_suggestions: Maximum number of suggestions

        Returns:
            List of suggested corrections

        Example:
            >>> checker = SpellChecker()
            >>> suggestions = checker.suggest("speling")
            >>> print(suggestions)  # ['spelling', 'spieling', ...]
        """
        if not word or self._is_special_token(word):
            return []

        suggestions = []

        if self.backend == "pyspellchecker":
            candidates = self._spell_checker.candidates(word)
            if candidates:
                suggestions = list(candidates)[:max_suggestions]

        elif self.backend == "enchant":
            suggestions = self._spell_checker.suggest(word)[:max_suggestions]

        return suggestions

    def correct(self, text: str, confidence_threshold: float = 0.8) -> str:
        """
        Automatically correct spelling errors in text.

        Args:
            text: Text to correct
            confidence_threshold: Only apply corrections above this confidence

        Returns:
            Corrected text

        Example:
            >>> checker = SpellChecker()
            >>> corrected = checker.correct("Ths is a tesst")
            >>> print(corrected)  # "This is a test"
        """
        if not text or not text.strip():
            return text

        errors = self.check(text)

        # Sort errors by position (descending) to maintain positions
        errors.sort(key=lambda e: e.position, reverse=True)

        result = text
        corrections_applied = 0

        for error in errors:
            if error.confidence >= confidence_threshold and error.suggestions:
                correction = error.suggestions[0]

                # Replace the word at its position
                start = error.position
                end = start + len(error.word)

                # Preserve original case pattern if possible
                if not self.case_sensitive:
                    correction = self._match_case(error.word, correction)

                result = result[:start] + correction + result[end:]
                corrections_applied += 1

        logger.debug(f"Applied {corrections_applied} spelling corrections")
        return result

    def add_word(self, word: str):
        """
        Add a word to the custom dictionary.

        Args:
            word: Word to add
        """
        self.custom_words.add(word)

        if self.backend == "pyspellchecker":
            self._spell_checker.word_frequency.load_words([word])
        elif self.backend == "enchant":
            self._spell_checker.add(word)

        logger.debug(f"Added word to dictionary: {word}")

    def add_words(self, words: List[str]):
        """
        Add multiple words to the custom dictionary.

        Args:
            words: List of words to add
        """
        for word in words:
            self.add_word(word)

    def remove_word(self, word: str):
        """
        Remove a word from the custom dictionary.

        Args:
            word: Word to remove
        """
        self.custom_words.discard(word)
        logger.debug(f"Removed word from dictionary: {word}")

    def load_dictionary(self, filepath: str):
        """
        Load custom dictionary from file.

        File should contain one word per line.

        Args:
            filepath: Path to dictionary file
        """
        path = Path(filepath)
        if not path.exists():
            logger.error(f"Dictionary file not found: {filepath}")
            return

        with open(path, 'r', encoding='utf-8') as f:
            words = [line.strip() for line in f if line.strip()]

        self.add_words(words)
        logger.info(f"Loaded {len(words)} words from dictionary: {filepath}")

    def save_dictionary(self, filepath: str):
        """
        Save custom dictionary to file.

        Args:
            filepath: Output file path
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, 'w', encoding='utf-8') as f:
            for word in sorted(self.custom_words):
                f.write(f"{word}\n")

        logger.info(f"Saved {len(self.custom_words)} words to: {filepath}")

    def _tokenize_with_positions(self, text: str) -> List[Tuple[str, int]]:
        """
        Tokenize text into words with their positions.

        Returns list of (word, position) tuples.
        """
        # Match word characters (letters, numbers, hyphens, apostrophes)
        pattern = r"\b[\w'-]+\b"
        matches = re.finditer(pattern, text)

        return [(match.group(), match.start()) for match in matches]

    def _is_special_token(self, word: str) -> bool:
        """Check if word is a special token (number, URL, email, etc.)."""
        # Numbers
        if re.match(r'^\d+$', word):
            return True

        # URLs
        if re.match(r'^https?://', word, re.IGNORECASE):
            return True

        # Emails
        if '@' in word and '.' in word:
            return True

        # Single letters (except 'a' and 'I' in English)
        if len(word) == 1 and word.lower() not in {'a', 'i'}:
            return True

        return False

    def _get_context(self, text: str, position: int, word: str, window: int = 20) -> str:
        """Get surrounding context for a word."""
        start = max(0, position - window)
        end = min(len(text), position + len(word) + window)
        return text[start:end]

    def _calculate_confidence(self, word: str, suggestions: List[str]) -> float:
        """
        Calculate confidence score for correction.

        Based on:
        - Edit distance to top suggestion
        - Number of suggestions available
        """
        if not suggestions:
            return 0.0

        top_suggestion = suggestions[0]

        # Calculate edit distance
        edit_distance = self._levenshtein_distance(word, top_suggestion)
        max_length = max(len(word), len(top_suggestion))

        if max_length == 0:
            return 1.0

        # Normalize to 0-1 range (lower distance = higher confidence)
        similarity = 1.0 - (edit_distance / max_length)

        # Adjust based on number of suggestions (fewer = more confident)
        suggestion_factor = 1.0 / (1.0 + len(suggestions) * 0.1)

        confidence = similarity * suggestion_factor
        return min(1.0, confidence)

    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculate Levenshtein edit distance between two strings."""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # Cost of insertions, deletions, or substitutions
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def _match_case(self, original: str, correction: str) -> str:
        """Match the case pattern of the original word."""
        if original.isupper():
            return correction.upper()
        elif original[0].isupper():
            return correction.capitalize()
        else:
            return correction.lower()

    def get_stats(self) -> Dict:
        """
        Get spell checker statistics.

        Returns:
            Dictionary with statistics
        """
        return {
            'language': self.language,
            'backend': self.backend,
            'custom_words_count': len(self.custom_words),
            'case_sensitive': self.case_sensitive,
            'supported_languages': list(self.SUPPORTED_LANGUAGES)
        }

    def __repr__(self) -> str:
        return (
            f"SpellChecker(language='{self.language}', "
            f"backend='{self.backend}', "
            f"custom_words={len(self.custom_words)})"
        )
