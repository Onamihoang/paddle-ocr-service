"""
Google Translate Provider

Provides translation using googletrans library (unofficial Google Translate API).
This is suitable for MVP and development. For production, consider using
the official Google Cloud Translation API.
"""

import logging
import asyncio
from typing import List, Optional

try:
    from googletrans import Translator as GoogleTranslator
    GOOGLETRANS_AVAILABLE = True
except ImportError:
    GOOGLETRANS_AVAILABLE = False
    logging.warning(
        "googletrans not installed. Install with: pip install googletrans==4.0.0-rc1"
    )

from ..translator import TranslationProvider, TranslationError


logger = logging.getLogger(__name__)


class GoogleTranslateProvider(TranslationProvider):
    """
    Google Translate provider using googletrans library.

    Features:
    - Free translation service (unofficial API)
    - Supports 100+ languages
    - Automatic language detection
    - No API key required

    Note:
        This uses the unofficial googletrans library. For production use,
        consider using the official Google Cloud Translation API.

    Example:
        >>> provider = GoogleTranslateProvider()
        >>> result = await provider.translate("Hello", "en", "es")
        >>> print(result)  # "Hola"
    """

    # Language codes supported by Google Translate
    SUPPORTED_LANGUAGES = {
        'af', 'sq', 'am', 'ar', 'hy', 'az', 'eu', 'be', 'bn', 'bs', 'bg',
        'ca', 'ceb', 'ny', 'zh-cn', 'zh-tw', 'co', 'hr', 'cs', 'da', 'nl',
        'en', 'eo', 'et', 'tl', 'fi', 'fr', 'fy', 'gl', 'ka', 'de', 'el',
        'gu', 'ht', 'ha', 'haw', 'iw', 'hi', 'hmn', 'hu', 'is', 'ig', 'id',
        'ga', 'it', 'ja', 'jw', 'kn', 'kk', 'km', 'ko', 'ku', 'ky', 'lo',
        'la', 'lv', 'lt', 'lb', 'mk', 'mg', 'ms', 'ml', 'mt', 'mi', 'mr',
        'mn', 'my', 'ne', 'no', 'ps', 'fa', 'pl', 'pt', 'pa', 'ro', 'ru',
        'sm', 'gd', 'sr', 'st', 'sn', 'sd', 'si', 'sk', 'sl', 'so', 'es',
        'su', 'sw', 'sv', 'tg', 'ta', 'te', 'th', 'tr', 'uk', 'ur', 'uz',
        'vi', 'cy', 'xh', 'yi', 'yo', 'zu'
    }

    def __init__(self, timeout: int = 10, max_retries: int = 3):
        """
        Initialize Google Translate provider.

        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
        """
        super().__init__("google")

        if not GOOGLETRANS_AVAILABLE:
            raise ImportError(
                "googletrans library not available. "
                "Install with: pip install googletrans==4.0.0-rc1"
            )

        self.timeout = timeout
        self.max_retries = max_retries
        self.translator = GoogleTranslator()

        logger.info("Initialized Google Translate provider")

    async def translate(
        self,
        text: str,
        source: str,
        target: str,
        **kwargs
    ) -> str:
        """
        Translate text using Google Translate.

        Args:
            text: Text to translate
            source: Source language code ('auto' for auto-detection)
            target: Target language code
            **kwargs: Additional options (ignored for googletrans)

        Returns:
            Translated text

        Raises:
            TranslationError: If translation fails
        """
        if not text or not text.strip():
            return text

        # Validate language codes
        if target not in self.SUPPORTED_LANGUAGES:
            raise TranslationError(
                f"Target language '{target}' not supported by Google Translate"
            )

        # Try translation with retries
        for attempt in range(self.max_retries):
            try:
                # Run translation in thread pool (googletrans is synchronous)
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    lambda: self.translator.translate(
                        text,
                        src=source,
                        dest=target
                    )
                )

                if result and result.text:
                    logger.debug(
                        f"Translated '{text[:50]}...' from {source} to {target}"
                    )
                    return result.text

                raise TranslationError("Empty translation result")

            except Exception as e:
                logger.warning(
                    f"Translation attempt {attempt + 1}/{self.max_retries} failed: {e}"
                )

                if attempt == self.max_retries - 1:
                    raise TranslationError(
                        f"Failed to translate after {self.max_retries} attempts: {str(e)}"
                    ) from e

                # Exponential backoff
                await asyncio.sleep(2 ** attempt)

        raise TranslationError("Translation failed: maximum retries exceeded")

    async def translate_batch(
        self,
        texts: List[str],
        source: str,
        target: str,
        **kwargs
    ) -> List[str]:
        """
        Translate multiple texts in batch.

        Note:
            googletrans doesn't have native batch support, so we use
            concurrent translation with rate limiting.

        Args:
            texts: List of texts to translate
            source: Source language code
            target: Target language code
            **kwargs: Additional options

        Returns:
            List of translated texts
        """
        # Use semaphore to limit concurrent requests
        max_concurrent = kwargs.get('max_concurrent', 5)
        semaphore = asyncio.Semaphore(max_concurrent)

        async def translate_with_semaphore(text: str) -> str:
            async with semaphore:
                return await self.translate(text, source, target)

        tasks = [translate_with_semaphore(text) for text in texts]
        return await asyncio.gather(*tasks)

    def supports_language_pair(self, source: str, target: str) -> bool:
        """
        Check if language pair is supported.

        Args:
            source: Source language code
            target: Target language code

        Returns:
            True if both languages are supported
        """
        # Auto-detection is always supported as source
        if source == "auto":
            return target in self.SUPPORTED_LANGUAGES

        return (
            source in self.SUPPORTED_LANGUAGES and
            target in self.SUPPORTED_LANGUAGES
        )

    async def health_check(self) -> bool:
        """
        Check if Google Translate is available.

        Returns:
            True if service is operational
        """
        try:
            result = await self.translate("test", "en", "es")
            return bool(result)
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    def get_supported_languages(self) -> List[str]:
        """
        Get list of supported language codes.

        Returns:
            List of ISO 639-1 language codes
        """
        return sorted(self.SUPPORTED_LANGUAGES)


# Alternative: Official Google Cloud Translation API provider
class GoogleCloudTranslateProvider(TranslationProvider):
    """
    Google Cloud Translation API provider (official, requires API key).

    This is a stub for production use. Requires:
    - Google Cloud project
    - Translation API enabled
    - Service account credentials

    To use:
        pip install google-cloud-translate
    """

    def __init__(self, credentials_path: Optional[str] = None):
        """
        Initialize Google Cloud Translation provider.

        Args:
            credentials_path: Path to service account JSON credentials
        """
        super().__init__("google_cloud")
        self.credentials_path = credentials_path

        logger.warning(
            "GoogleCloudTranslateProvider is a stub. "
            "Implement with google-cloud-translate library for production use."
        )

    async def translate(
        self,
        text: str,
        source: str,
        target: str,
        **kwargs
    ) -> str:
        """
        Translate using Google Cloud Translation API.

        TODO: Implement using google-cloud-translate library

        Example implementation:
            from google.cloud import translate_v2 as translate
            client = translate.Client.from_service_account_json(credentials_path)
            result = client.translate(text, target_language=target, source_language=source)
            return result['translatedText']
        """
        raise NotImplementedError(
            "Google Cloud Translation API not implemented. "
            "Use GoogleTranslateProvider for MVP or implement this for production."
        )
