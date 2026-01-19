"""Tests for Translation module."""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import MagicMock, AsyncMock, patch

from src.translation.translator import (
    Translator,
    TranslationProvider,
    TranslationResult,
    TranslationError,
    InMemoryCache,
)
from src.translation.language_detector import LanguageDetector


class TestLanguageDetector:
    """Test LanguageDetector."""

    @pytest.fixture
    def detector(self):
        """Create a detector instance."""
        return LanguageDetector()

    def test_init(self, detector):
        """Test detector initialization."""
        assert detector.default_language == "en"
        assert detector.min_confidence == 0.5

    def test_init_custom_params(self):
        """Test initialization with custom parameters."""
        detector = LanguageDetector(default_language="vi", min_confidence=0.7)
        assert detector.default_language == "vi"
        assert detector.min_confidence == 0.7

    def test_detect_empty_text(self, detector):
        """Test detection with empty text."""
        lang, conf = detector.detect("")
        assert lang == "en"  # default
        assert conf == 0.0

    def test_detect_whitespace_only(self, detector):
        """Test detection with whitespace only."""
        lang, conf = detector.detect("   \n\t  ")
        assert lang == "en"
        assert conf == 0.0

    def test_detect_chinese(self, detector):
        """Test detection of Chinese text."""
        lang, conf = detector.detect("你好世界，这是中文文本。")
        assert lang == "zh"
        assert conf > 0.3

    def test_detect_japanese(self, detector):
        """Test detection of Japanese text."""
        lang, conf = detector.detect("こんにちは世界")
        assert lang == "ja"
        assert conf > 0.3

    def test_detect_korean(self, detector):
        """Test detection of Korean text."""
        lang, conf = detector.detect("안녕하세요 세계")
        assert lang == "ko"
        assert conf > 0.3

    def test_detect_vietnamese(self, detector):
        """Test detection of Vietnamese text."""
        lang, conf = detector.detect("Xin chào thế giới, đây là văn bản tiếng Việt.")
        assert lang == "vi"
        assert conf > 0.3

    def test_detect_arabic(self, detector):
        """Test detection of Arabic text."""
        lang, conf = detector.detect("مرحبا بالعالم")
        assert lang == "ar"
        assert conf > 0.3

    def test_detect_russian(self, detector):
        """Test detection of Russian text."""
        lang, conf = detector.detect("Привет мир, это русский текст.")
        assert lang == "ru"
        assert conf > 0.3

    def test_detect_batch(self, detector):
        """Test batch detection."""
        texts = [
            "Hello world",
            "你好世界",
            "Bonjour le monde",
        ]

        results = detector.detect_batch(texts)

        assert len(results) == 3
        assert all(isinstance(r, tuple) for r in results)
        assert all(len(r) == 2 for r in results)

    def test_is_mixed_language_short_text(self, detector):
        """Test mixed language detection on short text."""
        # Too short to analyze
        result = detector.is_mixed_language("Hello 你好")
        assert result is False

    def test_get_language_distribution(self, detector):
        """Test getting language distribution."""
        dist = detector.get_language_distribution("Hello world, this is English text.")

        assert isinstance(dist, dict)
        assert len(dist) > 0

    def test_supported_languages(self, detector):
        """Test getting supported languages."""
        languages = detector.supported_languages()

        assert isinstance(languages, list)
        assert len(languages) > 0
        assert "en" in languages
        assert "vi" in languages

    def test_heuristic_detect_chinese(self, detector):
        """Test heuristic detection for Chinese."""
        result = detector._heuristic_detect("这是中文")

        assert result is not None
        assert result[0] == "zh"

    def test_heuristic_detect_latin(self, detector):
        """Test heuristic detection for Latin script."""
        # Should return None for Latin (no specific pattern)
        result = detector._heuristic_detect("Hello world")

        # Latin text doesn't match specific patterns
        assert result is None

    def test_split_into_segments(self, detector):
        """Test text segmentation."""
        text = "First sentence. Second sentence! Third question? Fourth."
        segments = detector._split_into_segments(text)

        assert len(segments) >= 3


class TestInMemoryCache:
    """Test InMemoryCache."""

    @pytest.fixture
    def cache(self):
        """Create a cache instance."""
        return InMemoryCache(max_size=10, ttl_seconds=3600)

    @pytest.mark.asyncio
    async def test_set_and_get(self, cache):
        """Test setting and getting values."""
        await cache.set("key1", "value1")
        result = await cache.get("key1")

        assert result == "value1"

    @pytest.mark.asyncio
    async def test_get_nonexistent(self, cache):
        """Test getting non-existent key."""
        result = await cache.get("nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_delete(self, cache):
        """Test deleting values."""
        await cache.set("key1", "value1")
        await cache.delete("key1")
        result = await cache.get("key1")

        assert result is None

    @pytest.mark.asyncio
    async def test_clear(self, cache):
        """Test clearing cache."""
        await cache.set("key1", "value1")
        await cache.set("key2", "value2")
        await cache.clear()

        assert cache.size() == 0

    @pytest.mark.asyncio
    async def test_max_size_eviction(self):
        """Test LRU eviction when max size reached."""
        cache = InMemoryCache(max_size=3, ttl_seconds=3600)

        await cache.set("key1", "value1")
        await cache.set("key2", "value2")
        await cache.set("key3", "value3")
        await cache.set("key4", "value4")  # Should evict oldest

        assert cache.size() == 3
        # Oldest key should be evicted
        result = await cache.get("key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_ttl_expiration(self):
        """Test TTL expiration."""
        cache = InMemoryCache(max_size=10, ttl_seconds=0)  # Immediate expiration

        await cache.set("key1", "value1")
        # Should expire immediately
        result = await cache.get("key1")

        # With 0 TTL, should be expired
        assert result is None

    def test_size(self, cache):
        """Test cache size."""
        assert cache.size() == 0


class TestTranslationResult:
    """Test TranslationResult dataclass."""

    def test_create_result(self):
        """Test creating translation result."""
        result = TranslationResult(
            text="Hola",
            source_lang="en",
            target_lang="es",
            provider="google",
            cached=False,
        )

        assert result.text == "Hola"
        assert result.source_lang == "en"
        assert result.target_lang == "es"
        assert result.provider == "google"
        assert result.cached is False
        assert isinstance(result.timestamp, datetime)

    def test_result_with_metadata(self):
        """Test result with metadata."""
        result = TranslationResult(
            text="Hola",
            source_lang="en",
            target_lang="es",
            provider="google",
            metadata={"confidence": 0.95},
        )

        assert result.metadata["confidence"] == 0.95


class MockTranslationProvider(TranslationProvider):
    """Mock translation provider for testing."""

    def __init__(self):
        super().__init__("mock")
        self.translate_calls = []

    async def translate(self, text: str, source: str, target: str, **kwargs) -> str:
        self.translate_calls.append((text, source, target))
        # Simple mock translation - just prefix with target language
        return f"[{target}]{text}"


class TestTranslator:
    """Test Translator class."""

    @pytest.fixture
    def translator(self):
        """Create a translator instance."""
        return Translator(provider="mock", cache_backend="memory")

    @pytest.mark.asyncio
    async def test_translate_same_language(self, translator):
        """Test translation when source equals target."""
        result = await translator.translate(
            text="Hello",
            target_lang="en",
            source_lang="en",
        )

        assert result.text == "Hello"
        assert result.provider == "none"

    @pytest.mark.asyncio
    async def test_register_provider(self, translator):
        """Test registering a provider."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        assert "mock" in translator.providers

    @pytest.mark.asyncio
    async def test_translate_with_registered_provider(self, translator):
        """Test translation with registered provider."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        result = await translator.translate(
            text="Hello",
            target_lang="es",
            source_lang="en",
            provider="mock",
        )

        assert result.text == "[es]Hello"
        assert result.provider == "mock"

    @pytest.mark.asyncio
    async def test_translate_caching(self, translator):
        """Test that translations are cached."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        # First translation
        result1 = await translator.translate(
            text="Hello",
            target_lang="es",
            source_lang="en",
            provider="mock",
        )

        # Second translation (should be cached)
        result2 = await translator.translate(
            text="Hello",
            target_lang="es",
            source_lang="en",
            provider="mock",
        )

        assert result1.cached is False
        assert result2.cached is True
        assert len(mock_provider.translate_calls) == 1  # Only called once

    @pytest.mark.asyncio
    async def test_translate_no_cache(self, translator):
        """Test translation without caching."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        await translator.translate(
            text="Hello",
            target_lang="es",
            source_lang="en",
            provider="mock",
            use_cache=False,
        )

        await translator.translate(
            text="Hello",
            target_lang="es",
            source_lang="en",
            provider="mock",
            use_cache=False,
        )

        # Should be called twice (no caching)
        assert len(mock_provider.translate_calls) == 2

    @pytest.mark.asyncio
    async def test_translate_batch(self, translator):
        """Test batch translation."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        texts = ["Hello", "World", "Test"]
        results = await translator.translate_batch(
            texts=texts,
            target_lang="es",
            source_lang="en",
            provider="mock",
        )

        assert len(results) == 3
        assert all(isinstance(r, TranslationResult) for r in results)

    @pytest.mark.asyncio
    async def test_get_stats(self, translator):
        """Test getting translation statistics."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        await translator.translate("Hello", "es", "en", provider="mock")

        stats = translator.get_stats()

        assert stats['translations'] >= 1
        assert 'cache_hit_rate' in stats

    @pytest.mark.asyncio
    async def test_clear_cache(self, translator):
        """Test clearing cache."""
        mock_provider = MockTranslationProvider()
        translator.register_provider("mock", mock_provider)

        await translator.translate("Hello", "es", "en", provider="mock")
        await translator.clear_cache()

        # After clearing, should not be cached
        result = await translator.translate("Hello", "es", "en", provider="mock")
        assert result.cached is False

    def test_make_cache_key(self, translator):
        """Test cache key generation."""
        key1 = translator._make_cache_key("Hello", "en", "es")
        key2 = translator._make_cache_key("Hello", "en", "es")
        key3 = translator._make_cache_key("Hello", "en", "fr")

        assert key1 == key2
        assert key1 != key3

    @pytest.mark.asyncio
    async def test_get_provider_not_found(self, translator):
        """Test getting non-existent provider."""
        with pytest.raises(ValueError, match="not found"):
            translator.get_provider("nonexistent")


class TestTranslationProvider:
    """Test TranslationProvider base class."""

    @pytest.mark.asyncio
    async def test_translate_batch_default(self):
        """Test default batch translation implementation."""
        provider = MockTranslationProvider()

        texts = ["Hello", "World"]
        results = await provider.translate_batch(texts, "en", "es")

        assert len(results) == 2
        assert results[0] == "[es]Hello"
        assert results[1] == "[es]World"

    def test_supports_language_pair_default(self):
        """Test default language pair support."""
        provider = MockTranslationProvider()

        assert provider.supports_language_pair("en", "es") is True

    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test health check."""
        provider = MockTranslationProvider()

        # Mock provider should pass health check
        result = await provider.health_check()
        assert result is True


class TestTranslationError:
    """Test TranslationError exception."""

    def test_create_error(self):
        """Test creating translation error."""
        error = TranslationError("Translation failed")
        assert str(error) == "Translation failed"

    def test_raise_and_catch(self):
        """Test raising and catching error."""
        with pytest.raises(TranslationError):
            raise TranslationError("Test error")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
