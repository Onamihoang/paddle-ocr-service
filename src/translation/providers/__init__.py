"""
Translation Providers Package

Contains implementations of various translation service providers:
- Google Translate (googletrans)
- DeepL
- Local/offline models

Each provider implements the TranslationProvider interface.
"""

from typing import List

# Available provider names
AVAILABLE_PROVIDERS: List[str] = [
    "google",
    "deepl",
    "local",
]


def get_available_providers() -> List[str]:
    """
    Get list of available translation providers.

    Returns:
        List of provider names
    """
    return AVAILABLE_PROVIDERS.copy()


__all__ = [
    "AVAILABLE_PROVIDERS",
    "get_available_providers",
]
