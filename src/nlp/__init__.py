"""
NLP (Natural Language Processing) Package

Provides text processing and analysis capabilities including:
- Spell checking and correction
- Text normalization
- Language-specific processing
- Named entity recognition (future)
- Sentiment analysis (future)
"""

from .spell_checker import SpellChecker, SpellingError

__all__ = [
    "SpellChecker",
    "SpellingError",
]

__version__ = "1.0.0"
