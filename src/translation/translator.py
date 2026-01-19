"""
Translation Module

Provides unified translation interface with support for multiple providers,
caching, and batch processing using async/await patterns.
"""

import logging
import hashlib
import asyncio
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field

try:
    import aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logging.warning("aioredis not available. Using in-memory cache only.")

from .language_detector import LanguageDetector


logger = logging.getLogger(__name__)


@dataclass
class TranslationResult:
    """Result of a translation operation."""
    text: str
    source_lang: str
    target_lang: str
    provider: str
    cached: bool = False
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


class TranslationProvider(ABC):
    """
    Abstract base class for translation providers.

    All translation providers must implement the translate method
    with async support.
    """

    def __init__(self, name: str):
        """
        Initialize the translation provider.

        Args:
            name: Provider name (e.g., 'google', 'deepl', 'local')
        """
        self.name = name
        self.logger = logging.getLogger(f"{__name__}.{name}")

    @abstractmethod
    async def translate(
        self,
        text: str,
        source: str,
        target: str,
        **kwargs
    ) -> str:
        """
        Translate text from source to target language.

        Args:
            text: Text to translate
            source: Source language code
            target: Target language code
            **kwargs: Provider-specific options

        Returns:
            Translated text

        Raises:
            TranslationError: If translation fails
        """
        pass

    async def translate_batch(
        self,
        texts: List[str],
        source: str,
        target: str,
        **kwargs
    ) -> List[str]:
        """
        Translate multiple texts (default implementation).

        Can be overridden by providers with native batch support.

        Args:
            texts: List of texts to translate
            source: Source language code
            target: Target language code
            **kwargs: Provider-specific options

        Returns:
            List of translated texts
        """
        tasks = [
            self.translate(text, source, target, **kwargs)
            for text in texts
        ]
        return await asyncio.gather(*tasks)

    def supports_language_pair(self, source: str, target: str) -> bool:
        """
        Check if provider supports a language pair.

        Args:
            source: Source language code
            target: Target language code

        Returns:
            True if supported
        """
        return True  # Override in specific providers

    async def health_check(self) -> bool:
        """
        Check if provider is available and healthy.

        Returns:
            True if provider is operational
        """
        try:
            # Try translating a simple test phrase
            result = await self.translate("test", "en", "es")
            return bool(result)
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False


class TranslationError(Exception):
    """Exception raised when translation fails."""
    pass


class InMemoryCache:
    """Simple in-memory LRU cache for translations."""

    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        """
        Initialize cache.

        Args:
            max_size: Maximum number of cached items
            ttl_seconds: Time-to-live for cached items in seconds
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, tuple[str, datetime]] = {}

    async def get(self, key: str) -> Optional[str]:
        """Get cached value if exists and not expired."""
        if key in self._cache:
            value, timestamp = self._cache[key]
            age = (datetime.now() - timestamp).total_seconds()
            if age < self.ttl_seconds:
                return value
            else:
                del self._cache[key]
        return None

    async def set(self, key: str, value: str) -> None:
        """Set cached value with timestamp."""
        # Implement simple LRU: remove oldest if at capacity
        if len(self._cache) >= self.max_size:
            oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k][1])
            del self._cache[oldest_key]

        self._cache[key] = (value, datetime.now())

    async def delete(self, key: str) -> None:
        """Delete cached value."""
        self._cache.pop(key, None)

    async def clear(self) -> None:
        """Clear all cached values."""
        self._cache.clear()

    def size(self) -> int:
        """Get current cache size."""
        return len(self._cache)


class Translator:
    """
    Main translation service with provider management and caching.

    Features:
    - Multiple translation provider support
    - Automatic language detection
    - Caching (Redis or in-memory)
    - Batch translation
    - Provider fallback

    Example:
        >>> translator = Translator(provider="google")
        >>> result = await translator.translate("Hello", target_lang="es")
        >>> print(result.text)  # "Hola"
    """

    def __init__(
        self,
        provider: str = "google",
        cache_backend: str = "memory",
        redis_url: Optional[str] = None,
        cache_ttl: int = 3600,
        auto_detect: bool = True,
    ):
        """
        Initialize translator.

        Args:
            provider: Default provider name ('google', 'deepl', 'local')
            cache_backend: Cache type ('redis' or 'memory')
            redis_url: Redis connection URL (if using Redis)
            cache_ttl: Cache time-to-live in seconds
            auto_detect: Auto-detect source language if not provided
        """
        self.default_provider = provider
        self.cache_ttl = cache_ttl
        self.auto_detect = auto_detect

        # Initialize providers registry
        self.providers: Dict[str, TranslationProvider] = {}

        # Initialize language detector
        self.language_detector = LanguageDetector()

        # Initialize cache
        if cache_backend == "redis" and REDIS_AVAILABLE and redis_url:
            self._init_redis_cache(redis_url)
        else:
            self.cache = InMemoryCache(ttl_seconds=cache_ttl)
            logger.info("Using in-memory cache for translations")

        # Stats tracking
        self.stats = {
            'translations': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'errors': 0
        }

    def _init_redis_cache(self, redis_url: str):
        """Initialize Redis cache (async connection lazy-loaded)."""
        self.redis_url = redis_url
        self._redis_client = None
        logger.info(f"Redis cache configured: {redis_url}")

    async def _get_redis_client(self):
        """Get or create Redis client."""
        if not hasattr(self, 'redis_url'):
            return None

        if self._redis_client is None:
            self._redis_client = await aioredis.create_redis_pool(self.redis_url)
        return self._redis_client

    def register_provider(self, name: str, provider: TranslationProvider):
        """
        Register a translation provider.

        Args:
            name: Provider identifier
            provider: TranslationProvider instance
        """
        self.providers[name] = provider
        logger.info(f"Registered translation provider: {name}")

    def get_provider(self, name: Optional[str] = None) -> TranslationProvider:
        """
        Get translation provider by name.

        Args:
            name: Provider name (uses default if None)

        Returns:
            TranslationProvider instance

        Raises:
            ValueError: If provider not found
        """
        provider_name = name or self.default_provider

        if provider_name not in self.providers:
            # Try to auto-load provider
            self._load_provider(provider_name)

        if provider_name not in self.providers:
            raise ValueError(
                f"Provider '{provider_name}' not found. "
                f"Available: {list(self.providers.keys())}"
            )

        return self.providers[provider_name]

    def _load_provider(self, name: str):
        """Dynamically load provider."""
        try:
            if name == "google":
                from .providers.google import GoogleTranslateProvider
                self.register_provider(name, GoogleTranslateProvider())
            elif name == "deepl":
                from .providers.deepl import DeepLTranslateProvider
                self.register_provider(name, DeepLTranslateProvider())
            elif name == "local":
                from .providers.local import LocalTranslateProvider
                self.register_provider(name, LocalTranslateProvider())
            else:
                logger.error(f"Unknown provider: {name}")
        except ImportError as e:
            logger.error(f"Failed to load provider {name}: {e}")

    async def translate(
        self,
        text: str,
        target_lang: str,
        source_lang: Optional[str] = None,
        provider: Optional[str] = None,
        use_cache: bool = True,
        **kwargs
    ) -> TranslationResult:
        """
        Translate text to target language.

        Args:
            text: Text to translate
            target_lang: Target language code
            source_lang: Source language code (auto-detected if None)
            provider: Provider to use (uses default if None)
            use_cache: Whether to use caching
            **kwargs: Provider-specific options

        Returns:
            TranslationResult with translated text and metadata

        Example:
            >>> result = await translator.translate("Hello", "es")
            >>> print(result.text)
            "Hola"
        """
        # Detect source language if needed
        if source_lang is None and self.auto_detect:
            source_lang, confidence = self.language_detector.detect(text)
            logger.debug(f"Detected language: {source_lang} (confidence: {confidence})")
        elif source_lang is None:
            source_lang = "auto"

        # Check if source and target are the same
        if source_lang == target_lang:
            return TranslationResult(
                text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider="none",
                cached=False
            )

        # Check cache
        cache_key = None
        if use_cache:
            cache_key = self._make_cache_key(text, source_lang, target_lang)
            cached_result = await self.get_cached(cache_key)
            if cached_result:
                self.stats['cache_hits'] += 1
                provider_name = provider or self.default_provider
                return TranslationResult(
                    text=cached_result,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    provider=provider_name,
                    cached=True
                )
            self.stats['cache_misses'] += 1

        # Perform translation
        try:
            translation_provider = self.get_provider(provider)
            translated_text = await translation_provider.translate(
                text, source_lang, target_lang, **kwargs
            )

            # Cache result
            if use_cache and cache_key:
                await self._set_cached(cache_key, translated_text)

            self.stats['translations'] += 1

            return TranslationResult(
                text=translated_text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider=translation_provider.name,
                cached=False
            )

        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Translation failed: {e}")
            raise TranslationError(f"Translation failed: {str(e)}") from e

    async def translate_batch(
        self,
        texts: List[str],
        target_lang: str,
        source_lang: Optional[str] = None,
        provider: Optional[str] = None,
        use_cache: bool = True,
        **kwargs
    ) -> List[TranslationResult]:
        """
        Translate multiple texts in batch.

        Args:
            texts: List of texts to translate
            target_lang: Target language code
            source_lang: Source language code (auto-detected if None)
            provider: Provider to use
            use_cache: Whether to use caching
            **kwargs: Provider-specific options

        Returns:
            List of TranslationResult objects
        """
        tasks = [
            self.translate(
                text, target_lang, source_lang, provider, use_cache, **kwargs
            )
            for text in texts
        ]
        return await asyncio.gather(*tasks)

    def _make_cache_key(self, text: str, source: str, target: str) -> str:
        """Generate cache key for translation."""
        key_str = f"{text}:{source}:{target}"
        return hashlib.md5(key_str.encode()).hexdigest()

    async def get_cached(self, key: str) -> Optional[str]:
        """Get cached translation."""
        if hasattr(self, 'redis_url'):
            redis = await self._get_redis_client()
            if redis:
                value = await redis.get(key)
                return value.decode() if value else None

        return await self.cache.get(key)

    async def _set_cached(self, key: str, value: str):
        """Set cached translation."""
        if hasattr(self, 'redis_url'):
            redis = await self._get_redis_client()
            if redis:
                await redis.set(key, value, expire=self.cache_ttl)
                return

        await self.cache.set(key, value)

    async def clear_cache(self):
        """Clear all cached translations."""
        if hasattr(self, 'redis_url'):
            redis = await self._get_redis_client()
            if redis:
                await redis.flushdb()
                return

        await self.cache.clear()

    def get_stats(self) -> Dict[str, Any]:
        """
        Get translation statistics.

        Returns:
            Dictionary with translation stats
        """
        stats = self.stats.copy()
        stats['cache_hit_rate'] = (
            self.stats['cache_hits'] / max(1, self.stats['cache_hits'] + self.stats['cache_misses'])
        )
        if hasattr(self.cache, 'size'):
            stats['cache_size'] = self.cache.size()
        return stats

    async def close(self):
        """Close connections and cleanup resources."""
        if hasattr(self, '_redis_client') and self._redis_client:
            self._redis_client.close()
            await self._redis_client.wait_closed()
            logger.info("Redis connection closed")
