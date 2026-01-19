"""
Test script for data models and services.

This script demonstrates and tests the functionality of the OCR models and services.
"""

from datetime import datetime
from src.models.ocr_result import Point, BoundingBox, OCRResult
from src.models.document import DocumentType, Page, Document
from src.models.edit_history import EditAction, EditHistory
from src.services.edit_service import EditService
from src.services.suggestion_service import SuggestionService


def test_ocr_result():
    """Test OCR result model."""
    print("=" * 60)
    print("Testing OCR Result Model")
    print("=" * 60)

    # Create a bounding box
    bbox = BoundingBox(points=[
        Point(x=100, y=200),
        Point(x=400, y=200),
        Point(x=400, y=250),
        Point(x=100, y=250),
    ])

    print(f"Bounding box center: {bbox.get_center()}")
    print(f"Bounding box area: {bbox.get_area()}")

    # Create an OCR result
    result = OCRResult(
        original_text="Invoice Total: $1,234.56",
        confidence=0.95,
        bbox=bbox,
        language="en"
    )

    print(f"\nOCR Result ID: {result.id}")
    print(f"Original text: {result.original_text}")
    print(f"Current text: {result.current_text}")
    print(f"Confidence: {result.confidence}")
    print(f"Needs review: {result.needs_review}")
    print(f"Is verified: {result.is_verified}")
    print()


def test_document():
    """Test document model."""
    print("=" * 60)
    print("Testing Document Model")
    print("=" * 60)

    # Create a page with OCR results
    bbox1 = BoundingBox(points=[
        Point(x=100, y=100),
        Point(x=300, y=100),
        Point(x=300, y=150),
        Point(x=100, y=150),
    ])

    result1 = OCRResult(
        original_text="INVOICE",
        confidence=0.98,
        bbox=bbox1,
    )

    page = Page(
        page_number=1,
        width=1200,
        height=1600,
        ocr_results=[result1]
    )

    print(f"Page {page.page_number}: {page.width}x{page.height}")
    print(f"Total text length: {page.total_text_length}")
    print(f"Average confidence: {page.average_confidence:.2%}")

    # Create a document
    document = Document(
        filename="invoice_2024_001.pdf",
        document_type=DocumentType.INVOICE,
        pages=[page],
        extracted_fields={
            "invoice_number": "INV-2024-001",
            "total_amount": "1234.56"
        }
    )

    print(f"\nDocument ID: {document.id}")
    print(f"Filename: {document.filename}")
    print(f"Type: {document.document_type.value}")
    print(f"Total pages: {document.total_pages}")
    print(f"Processing status: {document.processing_status}")
    print(f"Full text: {document.get_full_text()}")
    print()


def test_edit_service():
    """Test edit service."""
    print("=" * 60)
    print("Testing Edit Service")
    print("=" * 60)

    service = EditService()

    # Create an OCR result
    bbox = BoundingBox(points=[
        Point(x=100, y=200),
        Point(x=400, y=200),
        Point(x=400, y=250),
        Point(x=100, y=250),
    ])

    result = OCRResult(
        original_text="Invoice Total: $1,234.56",
        confidence=0.85,
        bbox=bbox,
    )

    # Register the result
    service.register_result(result)
    print(f"Registered result: {result.id}")

    # Update text
    print("\n1. Updating text...")
    updated = service.update_text(
        result_id=result.id,
        new_text="Invoice Total: $1,234.50",
        user="john.doe",
        notes="Corrected the decimal value"
    )
    print(f"   Old text: {result.original_text}")
    print(f"   New text: {updated.current_text}")
    print(f"   Edited by: {updated.edited_by}")

    # Verify the result
    print("\n2. Verifying result...")
    verified = service.verify(
        result_id=result.id,
        user="jane.smith",
        notes="Reviewed and verified"
    )
    print(f"   Is verified: {verified.is_verified}")

    # Get history
    print("\n3. Getting edit history...")
    history = service.get_history(result.id)
    for i, entry in enumerate(history, 1):
        print(f"   {i}. {entry.action.value} by {entry.username} at {entry.timestamp}")
        print(f"      {entry.get_change_summary()}")

    # Get statistics
    print("\n4. Edit statistics...")
    stats = service.get_edit_statistics(result.id)
    print(f"   Total edits: {stats['total_edits']}")
    print(f"   Text edits: {stats['text_edits']}")
    print(f"   Verifications: {stats['verifications']}")
    print(f"   Unique editors: {stats['unique_editors']}")
    print()


def test_suggestion_service():
    """Test suggestion service."""
    print("=" * 60)
    print("Testing Suggestion Service")
    print("=" * 60)

    service = SuggestionService()

    # Test various OCR errors
    test_cases = [
        ("Invoice  Total:  $1,234.56", "Multiple spaces"),
        ("INVOICE NUMBER", "All caps"),
        ("Total: $1 234.56", "Currency formatting"),
        ("Date: 01-15-2024", "Date format"),
        ("Subtotal: $1,234,56", "Decimal punctuation"),
        ("Phone: I23-456-789O", "Number/letter confusion"),
    ]

    for text, description in test_cases:
        bbox = BoundingBox(points=[
            Point(x=100, y=100),
            Point(x=300, y=100),
            Point(x=300, y=150),
            Point(x=100, y=150),
        ])

        result = OCRResult(
            original_text=text,
            confidence=0.75,
            bbox=bbox,
        )

        suggestions = service.get_suggestions(result, min_confidence=0.5)

        print(f"\n{description}:")
        print(f"  Original: {text}")

        if suggestions:
            print(f"  Found {len(suggestions)} suggestion(s):")
            for i, sugg in enumerate(suggestions[:3], 1):  # Show top 3
                print(f"    {i}. {sugg.suggested_text}")
                print(f"       Confidence: {sugg.confidence:.2%}")
                print(f"       Reason: {sugg.reason}")
                print(f"       Auto-apply: {sugg.auto_apply}")
        else:
            print("  No suggestions found")

    print()


def main():
    """Run all tests."""
    try:
        test_ocr_result()
        test_document()
        test_edit_service()
        test_suggestion_service()

        print("=" * 60)
        print("All tests completed successfully!")
        print("=" * 60)

    except Exception as e:
        print(f"\nError during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
