"""
Example usage of Format Detection feature.

This example demonstrates:
1. Document classification
2. Field extraction
3. Field validation
"""

from decimal import Decimal
from datetime import datetime
from typing import List

from src.models.document import DocumentType
from src.models.ocr_result import OCRResult, BoundingBox, Point
from src.classification.document_classifier import DocumentClassifier
from src.extraction.field_extractor import FieldExtractor
from src.validation.rules_engine import RulesEngine, ValidationRule


def create_sample_invoice_ocr_results() -> List[OCRResult]:
    """Create sample OCR results for an invoice."""
    results = [
        OCRResult(
            original_text="INVOICE",
            confidence=0.95,
            bbox=BoundingBox(points=[
                Point(x=100, y=50),
                Point(x=300, y=50),
                Point(x=300, y=80),
                Point(x=100, y=80),
            ])
        ),
        OCRResult(
            original_text="Invoice Number: INV-2024-001",
            confidence=0.92,
            bbox=BoundingBox(points=[
                Point(x=100, y=100),
                Point(x=400, y=100),
                Point(x=400, y=120),
                Point(x=100, y=120),
            ])
        ),
        OCRResult(
            original_text="Date: 18/01/2024",
            confidence=0.90,
            bbox=BoundingBox(points=[
                Point(x=100, y=130),
                Point(x=300, y=130),
                Point(x=300, y=150),
                Point(x=100, y=150),
            ])
        ),
        OCRResult(
            original_text="Vendor: ABC Company Ltd.",
            confidence=0.88,
            bbox=BoundingBox(points=[
                Point(x=100, y=160),
                Point(x=400, y=160),
                Point(x=400, y=180),
                Point(x=100, y=180),
            ])
        ),
        OCRResult(
            original_text="Total Amount: 1,234,567 VND",
            confidence=0.93,
            bbox=BoundingBox(points=[
                Point(x=100, y=400),
                Point(x=400, y=400),
                Point(x=400, y=420),
                Point(x=100, y=420),
            ])
        ),
    ]
    return results


def create_sample_id_card_ocr_results() -> List[OCRResult]:
    """Create sample OCR results for an ID card."""
    results = [
        OCRResult(
            original_text="CCCD",
            confidence=0.95,
            bbox=BoundingBox(points=[
                Point(x=50, y=30),
                Point(x=150, y=30),
                Point(x=150, y=60),
                Point(x=50, y=60),
            ])
        ),
        OCRResult(
            original_text="Số: 001099001234",
            confidence=0.92,
            bbox=BoundingBox(points=[
                Point(x=50, y=80),
                Point(x=300, y=80),
                Point(x=300, y=100),
                Point(x=50, y=100),
            ])
        ),
        OCRResult(
            original_text="Họ và tên: NGUYEN VAN A",
            confidence=0.90,
            bbox=BoundingBox(points=[
                Point(x=50, y=120),
                Point(x=400, y=120),
                Point(x=400, y=140),
                Point(x=50, y=140),
            ])
        ),
        OCRResult(
            original_text="Ngày sinh: 15/03/1990",
            confidence=0.88,
            bbox=BoundingBox(points=[
                Point(x=50, y=150),
                Point(x=350, y=150),
                Point(x=350, y=170),
                Point(x=50, y=170),
            ])
        ),
        OCRResult(
            original_text="Giới tính: Nam",
            confidence=0.85,
            bbox=BoundingBox(points=[
                Point(x=50, y=180),
                Point(x=250, y=180),
                Point(x=250, y=200),
                Point(x=50, y=200),
            ])
        ),
        OCRResult(
            original_text="Quốc tịch: Việt Nam",
            confidence=0.87,
            bbox=BoundingBox(points=[
                Point(x=50, y=210),
                Point(x=300, y=210),
                Point(x=300, y=230),
                Point(x=50, y=230),
            ])
        ),
    ]
    return results


def example_classify_document():
    """Example: Classify a document."""
    print("=" * 60)
    print("EXAMPLE 1: Document Classification")
    print("=" * 60)

    # Create classifier
    classifier = DocumentClassifier()

    # Test with invoice OCR results
    invoice_results = create_sample_invoice_ocr_results()
    doc_type, confidence = classifier.classify_from_ocr_results(invoice_results)
    print(f"\nInvoice Classification:")
    print(f"  Document Type: {doc_type.value}")
    print(f"  Confidence: {confidence:.2%}")

    # Test with ID card OCR results
    id_card_results = create_sample_id_card_ocr_results()
    doc_type, confidence = classifier.classify_from_ocr_results(id_card_results)
    print(f"\nID Card Classification:")
    print(f"  Document Type: {doc_type.value}")
    print(f"  Confidence: {confidence:.2%}")


def example_extract_fields():
    """Example: Extract fields from documents."""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Field Extraction")
    print("=" * 60)

    # Extract invoice fields
    invoice_results = create_sample_invoice_ocr_results()
    extractor = FieldExtractor(DocumentType.INVOICE)
    invoice_fields = extractor.extract_invoice(invoice_results)

    print("\nExtracted Invoice Fields:")
    print(f"  Invoice Number: {invoice_fields.invoice_number}")
    print(f"  Date: {invoice_fields.date}")
    print(f"  Vendor Name: {invoice_fields.vendor_name}")
    print(f"  Total Amount: {invoice_fields.total_amount} {invoice_fields.currency}")
    print(f"  Is Valid: {invoice_fields.is_valid()}")

    # Extract ID card fields
    id_card_results = create_sample_id_card_ocr_results()
    extractor = FieldExtractor(DocumentType.ID_CARD)
    id_fields = extractor.extract_id_card(id_card_results)

    print("\nExtracted ID Card Fields:")
    print(f"  Full Name: {id_fields.full_name}")
    print(f"  ID Number: {id_fields.id_number}")
    print(f"  Date of Birth: {id_fields.date_of_birth}")
    print(f"  Gender: {id_fields.gender}")
    print(f"  Nationality: {id_fields.nationality}")
    print(f"  Card Type: {id_fields.card_type}")
    print(f"  Is Valid: {id_fields.is_valid()}")


def example_validate_fields():
    """Example: Validate extracted fields."""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Field Validation")
    print("=" * 60)

    # Create validation rules
    rules = [
        ValidationRule(
            field="invoice_number",
            rule_type="required",
            required=True
        ),
        ValidationRule(
            field="total_amount",
            rule_type="range",
            min_value=0,
            max_value=1000000000
        ),
        ValidationRule(
            field="date",
            rule_type="format",
            format_type="date"
        ),
    ]

    # Test data
    fields = {
        "invoice_number": "INV-2024-001",
        "total_amount": Decimal("1234567"),
        "date": datetime(2024, 1, 18),
    }

    # Validate
    engine = RulesEngine()
    result = engine.validate(fields, rules)

    print("\nValidation Result:")
    print(f"  Is Valid: {result.is_valid}")
    print(f"  Errors: {len(result.errors)}")
    print(f"  Warnings: {len(result.warnings)}")

    if result.errors:
        print("\n  Errors:")
        for error in result.errors:
            print(f"    - {error.field}: {error.message}")

    # Test with invalid data
    invalid_fields = {
        "invoice_number": "",  # Empty (required)
        "total_amount": Decimal("-100"),  # Negative (out of range)
        "date": "invalid-date",  # Invalid format
    }

    result = engine.validate(invalid_fields, rules)

    print("\nValidation Result (Invalid Data):")
    print(f"  Is Valid: {result.is_valid}")
    print(f"  Errors: {len(result.errors)}")

    if result.errors:
        print("\n  Errors:")
        for error in result.errors:
            print(f"    - {error.field}: {error.message}")


def example_end_to_end_workflow():
    """Example: End-to-end workflow."""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: End-to-End Workflow")
    print("=" * 60)

    # Step 1: Get OCR results (simulated)
    ocr_results = create_sample_invoice_ocr_results()
    print("\nStep 1: OCR Results obtained")
    print(f"  Number of text regions: {len(ocr_results)}")

    # Step 2: Classify document
    classifier = DocumentClassifier()
    doc_type, confidence = classifier.classify_from_ocr_results(ocr_results)
    print(f"\nStep 2: Document Classified")
    print(f"  Type: {doc_type.value}")
    print(f"  Confidence: {confidence:.2%}")

    # Step 3: Extract fields
    extractor = FieldExtractor(doc_type)
    fields_obj = extractor.extract_invoice(ocr_results)
    print(f"\nStep 3: Fields Extracted")
    print(f"  Invoice Number: {fields_obj.invoice_number}")
    print(f"  Total Amount: {fields_obj.total_amount}")

    # Step 4: Validate fields
    fields_dict = {
        "invoice_number": fields_obj.invoice_number,
        "total_amount": fields_obj.total_amount,
        "vendor_name": fields_obj.vendor_name,
    }

    rules = [
        ValidationRule(field="invoice_number", rule_type="required", required=True),
        ValidationRule(field="vendor_name", rule_type="required", required=True),
        ValidationRule(field="total_amount", rule_type="range", min_value=0),
    ]

    engine = RulesEngine()
    validation_result = engine.validate(fields_dict, rules)

    print(f"\nStep 4: Validation Complete")
    print(f"  Valid: {validation_result.is_valid}")
    print(f"  Errors: {len(validation_result.errors)}")

    print("\n" + "=" * 60)
    print("Workflow complete!")
    print("=" * 60)


if __name__ == "__main__":
    # Run all examples
    example_classify_document()
    example_extract_fields()
    example_validate_fields()
    example_end_to_end_workflow()

    print("\n\nAll examples completed successfully!")
