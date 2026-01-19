# Translation Service

Comprehensive translation system for the PaddleOCR project with multi-provider support, caching, and translation memory.

## Features

- **Multiple Translation Providers**
  - Google Translate (googletrans) - Free, MVP-ready
  - DeepL - High-quality translations (stub)
  - Local Models - Offline translation (stub)

- **Language Detection**
  - Automatic language detection using langdetect
  - Mixed language detection
  - Heuristic-based detection for specific scripts

- **Translation Memory**
  - SQLite-backed storage
  - TMX import/export for CAT tools
  - Fuzzy matching for similar segments

- **Glossary Management**
  - Domain-specific terminology
  - Case-sensitive/insensitive matching
  - JSON/CSV import/export

- **Advanced Features**
  - Async/await support
  - Redis or in-memory caching
  - Batch translation
  - Provider fallback

## Installation

```bash
# Core dependencies
pip install langdetect googletrans==4.0.0-rc1

# Optional: Redis caching
pip install aioredis

# Optional: DeepL provider
pip install deepl

# Optional: Local translation models
pip install transformers torch
```

## Quick Start

### Basic Translation

```python
import asyncio
from translation import Translator

async def main():
    # Initialize translator
    translator = Translator(provider="google")

    # Translate text
    result = await translator.translate(
        "Hello, world!",
        target_lang="es"
    )

    print(f"Translation: {result.text}")
    print(f"Source language: {result.source_lang}")
    print(f"Cached: {result.cached}")

asyncio.run(main())
```

### Language Detection

```python
from translation import LanguageDetector

detector = LanguageDetector()

# Detect single text
lang, confidence = detector.detect("Bonjour le monde")
print(f"Language: {lang}, Confidence: {confidence}")

# Batch detection
texts = ["Hello", "Hola", "Bonjour"]
results = detector.detect_batch(texts)

# Check for mixed languages
is_mixed = detector.is_mixed_language(
    "Hello world. Bonjour le monde."
)
```

### Translation Memory

```python
from translation import TranslationMemory

# Initialize translation memory
tm = TranslationMemory("translations.db")

# Store translation
tm.store(
    source="Hello world",
    target="Hola mundo",
    source_lang="en",
    target_lang="es",
    domain="general"
)

# Lookup exact match
translation = tm.lookup("Hello world", "en", "es")

# Fuzzy matching
matches = tm.fuzzy_match(
    "Hello there",
    "en",
    "es",
    threshold=0.8
)

# Export to TMX
tm.export_tmx("translations.tmx", source_lang="en", target_lang="es")

# Import from TMX
tm.import_tmx("external_translations.tmx")
```

### Glossary

```python
from translation import Glossary

# Initialize glossary
glossary = Glossary(domain="medical", source_lang="en", target_lang="es")

# Add terms
glossary.add_term("heart attack", "ataque cardíaco")
glossary.add_term("diabetes", "diabetes")

# Apply glossary to text
text = "Patient suffered a heart attack"
translated = glossary.apply_to_text(text)

# Export/import
glossary.export_json("medical_glossary.json")
glossary.import_csv("terms.csv")
```

### Batch Translation

```python
import asyncio
from translation import Translator

async def main():
    translator = Translator(provider="google")

    texts = [
        "Hello, world!",
        "How are you?",
        "Goodbye!"
    ]

    results = await translator.translate_batch(
        texts,
        target_lang="fr"
    )

    for result in results:
        print(f"{result.text} (cached: {result.cached})")

asyncio.run(main())
```

### With Redis Caching

```python
import asyncio
from translation import Translator

async def main():
    translator = Translator(
        provider="google",
        cache_backend="redis",
        redis_url="redis://localhost:6379",
        cache_ttl=3600  # 1 hour
    )

    result = await translator.translate("Hello", target_lang="es")

    # Get statistics
    stats = translator.get_stats()
    print(f"Cache hit rate: {stats['cache_hit_rate']:.2%}")

    # Cleanup
    await translator.close()

asyncio.run(main())
```

## Architecture

```
translation/
├── __init__.py              # Package exports
├── language_detector.py     # Language detection
├── translator.py            # Main translator + provider ABC
├── translation_memory.py    # Translation memory with TMX
├── glossary.py             # Domain-specific terminology
└── providers/
    ├── __init__.py
    ├── google.py           # Google Translate (MVP)
    ├── deepl.py            # DeepL (stub)
    └── local.py            # Local models (stub)
```

## Provider Comparison

| Provider | Cost | Quality | Speed | Offline | Languages |
|----------|------|---------|-------|---------|-----------|
| Google Translate | Free* | Good | Fast | No | 100+ |
| DeepL | Paid | Excellent | Medium | No | 31+ |
| Local (NLLB) | Free | Good | Slow** | Yes | 200 |

*Using unofficial googletrans library
**Requires GPU for reasonable performance

## Translation Memory Format (TMX)

The translation memory supports TMX 1.4 format for interoperability with CAT tools like:
- SDL Trados
- memoQ
- OmegaT
- MateCat

## Advanced Usage

### Custom Translation Provider

```python
from translation import TranslationProvider

class CustomProvider(TranslationProvider):
    def __init__(self):
        super().__init__("custom")

    async def translate(self, text, source, target, **kwargs):
        # Your translation logic here
        return translated_text

# Register and use
translator = Translator()
translator.register_provider("custom", CustomProvider())
result = await translator.translate("Hello", "es", provider="custom")
```

### Context-Aware Translation with Glossary

```python
# Combine glossary with translation
glossary = Glossary(domain="legal")
glossary.add_term("plaintiff", "demandante")
glossary.add_term("defendant", "demandado")

translator = Translator()

# First translate
result = await translator.translate(
    "The plaintiff sued the defendant",
    target_lang="es"
)

# Then apply glossary for technical terms
final_text = glossary.apply_to_text(result.text)
```

## Configuration

### Environment Variables

```bash
# Redis cache
REDIS_URL=redis://localhost:6379

# DeepL API
DEEPL_API_KEY=your-api-key-here

# Google Cloud Translation (optional)
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

## Performance Tips

1. **Use caching**: Enable Redis for production deployments
2. **Batch requests**: Use `translate_batch()` for multiple texts
3. **Translation memory**: Build TM for repetitive content
4. **Glossaries**: Pre-define technical terms
5. **Provider selection**: Choose provider based on use case

## Troubleshooting

### ImportError: No module named 'googletrans'

```bash
pip install googletrans==4.0.0-rc1
```

### langdetect not installed

```bash
pip install langdetect
```

### Redis connection failed

- Ensure Redis is running: `redis-server`
- Check Redis URL configuration
- Falls back to in-memory cache automatically

## Testing

```python
# Test language detection
detector = LanguageDetector()
assert detector.detect("Hello")[0] == "en"

# Test translation
translator = Translator()
result = await translator.translate("Hello", "es")
assert result.text == "Hola"

# Test translation memory
tm = TranslationMemory(":memory:")
tm.store("test", "prueba", "en", "es")
assert tm.lookup("test", "en", "es") == "prueba"
```

## Future Enhancements

- [ ] Support for document translation (DOCX, PDF)
- [ ] Context-aware neural translation
- [ ] Multi-sentence context handling
- [ ] Terminology extraction from corpus
- [ ] Integration with MT quality estimation
- [ ] Post-editing workflow support
- [ ] Translation project management

## License

Part of the PaddleOCR project.
