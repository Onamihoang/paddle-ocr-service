"""
Translation Service Package

Provides comprehensive translation capabilities including:
- Multi-provider translation support (Google, DeepL, local models)
- Language detection
- Translation memory and caching
- Domain-specific glossaries
- Batch translation with async support
"""

from .language_detector import LanguageDetector
from .translator import Translator, TranslationProvider
from .translation_memory import TranslationMemory, Match
from .glossary import Glossary

__all__ = [
    "LanguageDetector",
    "Translator",
    "TranslationProvider",
    "TranslationMemory",
    "Match",
    "Glossary",
]

__version__ = "1.0.0"
