"""
Translation Service Example

Demonstrates the usage of the translation service including:
- Language detection
- Translation with multiple providers
- Translation memory
- Glossary management
- Spell checking
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from translation import (
    LanguageDetector,
    Translator,
    TranslationMemory,
    Glossary,
)
from nlp import SpellChecker


async def example_basic_translation():
    """Example: Basic translation with Google Translate."""
    print("\n" + "="*60)
    print("Example 1: Basic Translation")
    print("="*60)

    translator = Translator(provider="google")

    # Single translation
    result = await translator.translate(
        "Hello, world! How are you today?",
        target_lang="es"
    )

    print(f"Original: Hello, world! How are you today?")
    print(f"Translated: {result.text}")
    print(f"Source language: {result.source_lang}")
    print(f"Target language: {result.target_lang}")
    print(f"Provider: {result.provider}")
    print(f"Cached: {result.cached}")


async def example_language_detection():
    """Example: Language detection."""
    print("\n" + "="*60)
    print("Example 2: Language Detection")
    print("="*60)

    detector = LanguageDetector()

    # Single detection
    texts = [
        "Hello, how are you?",
        "Bonjour, comment allez-vous?",
        "Hola, ¿cómo estás?",
        "Guten Tag, wie geht es Ihnen?",
        "こんにちは、元気ですか？",
    ]

    print("\nSingle text detection:")
    for text in texts:
        lang, confidence = detector.detect(text)
        print(f"  '{text[:30]}...' -> {lang} (confidence: {confidence:.2%})")

    # Batch detection
    print("\nBatch detection:")
    batch_results = detector.detect_batch(texts)
    for text, (lang, conf) in zip(texts, batch_results):
        print(f"  {lang}: {text[:40]}...")

    # Mixed language detection
    mixed_text = "Hello world. Bonjour le monde. Hola mundo."
    is_mixed = detector.is_mixed_language(mixed_text)
    print(f"\nMixed language text: {mixed_text}")
    print(f"Is mixed: {is_mixed}")


async def example_batch_translation():
    """Example: Batch translation."""
    print("\n" + "="*60)
    print("Example 3: Batch Translation")
    print("="*60)

    translator = Translator(provider="google")

    texts = [
        "Good morning!",
        "How are you?",
        "Thank you very much.",
        "Have a great day!",
        "See you later.",
    ]

    print(f"\nTranslating {len(texts)} texts to Spanish...")

    results = await translator.translate_batch(texts, target_lang="es")

    print("\nResults:")
    for original, result in zip(texts, results):
        cached_marker = "[CACHED]" if result.cached else ""
        print(f"  EN: {original}")
        print(f"  ES: {result.text} {cached_marker}")
        print()


async def example_translation_memory():
    """Example: Translation memory with fuzzy matching."""
    print("\n" + "="*60)
    print("Example 4: Translation Memory")
    print("="*60)

    # Use in-memory database for demo
    tm = TranslationMemory(":memory:")

    # Store some translations
    print("\nStoring translations...")
    translations = [
        ("Hello world", "Hola mundo"),
        ("Good morning", "Buenos días"),
        ("Thank you", "Gracias"),
        ("How are you?", "¿Cómo estás?"),
        ("See you later", "Hasta luego"),
    ]

    for source, target in translations:
        tm.store(source, target, "en", "es", domain="general")
        print(f"  Stored: '{source}' -> '{target}'")

    # Exact lookup
    print("\nExact lookup:")
    result = tm.lookup("Hello world", "en", "es")
    print(f"  'Hello world' -> '{result}'")

    # Fuzzy matching
    print("\nFuzzy matching for 'Hello there':")
    matches = tm.fuzzy_match("Hello there", "en", "es", threshold=0.5, max_results=3)
    for match in matches:
        print(f"  Similarity: {match.similarity:.1%}")
        print(f"    '{match.source}' -> '{match.target}'")

    # Statistics
    stats = tm.get_stats()
    print(f"\nTranslation Memory Stats:")
    print(f"  Total segments: {stats['total_segments']}")
    print(f"  Language pairs: {stats['language_pairs']}")


def example_glossary():
    """Example: Domain-specific glossary."""
    print("\n" + "="*60)
    print("Example 5: Glossary Management")
    print("="*60)

    # Create medical glossary
    glossary = Glossary(domain="medical", source_lang="en", target_lang="es")

    # Add medical terms
    print("\nAdding medical terms...")
    terms = [
        ("heart attack", "ataque cardíaco"),
        ("stroke", "accidente cerebrovascular"),
        ("diabetes", "diabetes"),
        ("blood pressure", "presión arterial"),
        ("emergency room", "sala de emergencias"),
    ]

    for source, target in terms:
        glossary.add_term(source, target)
        print(f"  Added: '{source}' -> '{target}'")

    # Apply to text
    print("\nApplying glossary to text:")
    text = "Patient suffered a heart attack and was taken to the emergency room."
    print(f"  Original: {text}")

    # Note: This won't translate, just replace glossary terms
    # In real usage, you'd translate first, then apply glossary
    result = glossary.apply_to_text(text)
    print(f"  With glossary: {result}")

    # Lookup individual term
    print("\nLookup individual terms:")
    for source, _ in terms[:3]:
        target = glossary.lookup(source)
        print(f"  '{source}' -> '{target}'")

    # Statistics
    stats = glossary.get_stats()
    print(f"\nGlossary Stats:")
    print(f"  Total terms: {stats['total_terms']}")
    print(f"  Domains: {stats['domains']}")


def example_spell_checking():
    """Example: Spell checking and correction."""
    print("\n" + "="*60)
    print("Example 6: Spell Checking")
    print("="*60)

    try:
        checker = SpellChecker(language="en")

        # Text with spelling errors
        text = "Ths is a tesst text with speling errrors."
        print(f"\nOriginal text: {text}")

        # Check for errors
        errors = checker.check(text)
        print(f"\nFound {len(errors)} spelling errors:")
        for error in errors:
            print(f"  '{error.word}' at position {error.position}")
            print(f"    Suggestions: {', '.join(error.suggestions[:3])}")
            print(f"    Confidence: {error.confidence:.2%}")

        # Auto-correct
        corrected = checker.correct(text, confidence_threshold=0.5)
        print(f"\nCorrected text: {corrected}")

        # Add custom words
        checker.add_word("OCR")
        checker.add_word("PaddleOCR")
        print("\nAdded custom words: OCR, PaddleOCR")

    except ImportError as e:
        print(f"\nSpell checking not available: {e}")
        print("Install with: pip install pyspellchecker")


async def example_complete_workflow():
    """Example: Complete OCR translation workflow."""
    print("\n" + "="*60)
    print("Example 7: Complete OCR Translation Workflow")
    print("="*60)

    # Simulated OCR output
    ocr_text = "Hello wrld! Ths is a tesst of OCR translaton."
    print(f"\nOCR Output: {ocr_text}")

    # Step 1: Spell check (optional)
    try:
        checker = SpellChecker(language="en")
        corrected_text = checker.correct(ocr_text, confidence_threshold=0.7)
        print(f"After spell check: {corrected_text}")
    except ImportError:
        corrected_text = ocr_text
        print("Spell checking skipped (not installed)")

    # Step 2: Detect language
    detector = LanguageDetector()
    detected_lang, confidence = detector.detect(corrected_text)
    print(f"Detected language: {detected_lang} (confidence: {confidence:.2%})")

    # Step 3: Check translation memory
    tm = TranslationMemory(":memory:")
    tm_result = tm.lookup(corrected_text, detected_lang, "es")
    if tm_result:
        print(f"Found in translation memory: {tm_result}")
        translated_text = tm_result
    else:
        # Step 4: Translate
        translator = Translator(provider="google")
        result = await translator.translate(
            corrected_text,
            target_lang="es",
            source_lang=detected_lang
        )
        translated_text = result.text
        print(f"Translated: {translated_text}")

        # Store in translation memory
        tm.store(corrected_text, translated_text, detected_lang, "es")
        print("Stored in translation memory")

    # Step 5: Apply glossary (if applicable)
    glossary = Glossary(domain="technical")
    glossary.add_term("OCR", "Reconocimiento Óptico de Caracteres")
    final_text = glossary.apply_to_text(translated_text)
    print(f"Final with glossary: {final_text}")


async def main():
    """Run all examples."""
    print("\n" + "="*60)
    print("TRANSLATION SERVICE EXAMPLES")
    print("="*60)

    try:
        # Run examples
        await example_basic_translation()
        await example_language_detection()
        await example_batch_translation()
        await example_translation_memory()
        example_glossary()
        example_spell_checking()
        await example_complete_workflow()

        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60 + "\n")

    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Check dependencies
    print("\nChecking dependencies...")
    try:
        import langdetect
        print("✓ langdetect")
    except ImportError:
        print("✗ langdetect (install: pip install langdetect)")

    try:
        import googletrans
        print("✓ googletrans")
    except ImportError:
        print("✗ googletrans (install: pip install googletrans==4.0.0-rc1)")

    try:
        from spellchecker import SpellChecker as PySpellChecker
        print("✓ pyspellchecker")
    except ImportError:
        print("✗ pyspellchecker (optional, install: pip install pyspellchecker)")

    print()

    # Run examples
    asyncio.run(main())
