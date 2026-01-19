"""Document classifier using heuristics and keyword matching."""

import re
from typing import List, Optional, Tuple, Union
from pathlib import Path
import numpy as np
from PIL import Image

from src.models.document import DocumentType
from src.models.ocr_result import OCRResult


class DocumentClassifier:
    """
    Classifier for document types using simple heuristics and keyword matching.

    This MVP implementation uses rule-based classification instead of ML models.
    Supports: Invoice, Receipt, ID Card, Contract, Form, Table
    """

    # Keyword patterns for each document type
    INVOICE_KEYWORDS = {
        'invoice', 'invoice number', 'inv no', 'bill to', 'ship to',
        'subtotal', 'tax', 'total amount', 'amount due', 'payment terms',
        'hóa đơn', 'số hóa đơn', 'thuế', 'tổng cộng', 'thành tiền'
    }

    RECEIPT_KEYWORDS = {
        'receipt', 'total', 'cash', 'credit', 'change', 'thank you',
        'store', 'purchase', 'payment method', 'transaction',
        'biên lai', 'tiền mặt', 'cảm ơn', 'tổng tiền'
    }

    ID_CARD_KEYWORDS = {
        'identity card', 'id card', 'id no', 'date of birth', 'dob',
        'nationality', 'sex', 'address', 'issue date', 'expiry date',
        'cccd', 'cmnd', 'căn cước', 'chứng minh', 'ngày sinh',
        'quốc t적', 'giới tính', 'địa chỉ', 'ngày cấp', 'có giá trị'
    }

    CONTRACT_KEYWORDS = {
        'contract', 'agreement', 'party', 'parties', 'whereas',
        'terms and conditions', 'signature', 'witness', 'effective date',
        'hợp đồng', 'thỏa thuận', 'bên a', 'bên b', 'điều khoản',
        'ký kết', 'nhân chứng', 'hiệu lực'
    }

    FORM_KEYWORDS = {
        'form', 'application', 'please fill', 'section', 'applicant',
        'name', 'phone', 'email', 'check one', 'yes/no',
        'đơn', 'mẫu', 'họ tên', 'điện thoại', 'phần'
    }

    TABLE_KEYWORDS = {
        'no.', 'description', 'quantity', 'qty', 'price', 'amount',
        'total', 'item', 'product', 'unit', 'sum',
        'stt', 'mô tả', 'số lượng', 'đơn giá', 'thành tiền'
    }

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize document classifier.

        Args:
            model_path: Path to ML model (not used in MVP, reserved for future)
        """
        self.model_path = model_path
        self._keyword_patterns = self._compile_patterns()

    def _compile_patterns(self) -> dict:
        """Compile regex patterns for faster matching."""
        patterns = {}
        for doc_type, keywords in [
            (DocumentType.INVOICE, self.INVOICE_KEYWORDS),
            (DocumentType.RECEIPT, self.RECEIPT_KEYWORDS),
            (DocumentType.ID_CARD, self.ID_CARD_KEYWORDS),
            (DocumentType.CONTRACT, self.CONTRACT_KEYWORDS),
            (DocumentType.FORM, self.FORM_KEYWORDS),
            (DocumentType.TABLE, self.TABLE_KEYWORDS),
        ]:
            # Create case-insensitive pattern
            pattern = '|'.join(re.escape(kw) for kw in keywords)
            patterns[doc_type] = re.compile(pattern, re.IGNORECASE)
        return patterns

    def classify(
        self,
        image: Union[str, Path, Image.Image, np.ndarray]
    ) -> Tuple[DocumentType, float]:
        """
        Classify a single document image.

        Args:
            image: Image as file path, PIL Image, or numpy array

        Returns:
            Tuple of (DocumentType, confidence_score)
        """
        # For MVP, we'll need OCR results to classify
        # This method is a placeholder that returns UNKNOWN
        # In practice, you'd run OCR first then use classify_from_text
        return DocumentType.UNKNOWN, 0.0

    def classify_from_text(
        self,
        text: str,
        ocr_results: Optional[List[OCRResult]] = None
    ) -> Tuple[DocumentType, float]:
        """
        Classify document based on extracted text.

        Args:
            text: Full text content
            ocr_results: Optional OCR results with bounding boxes

        Returns:
            Tuple of (DocumentType, confidence_score)
        """
        text_lower = text.lower()
        scores = {}

        # Count keyword matches for each document type
        for doc_type, pattern in self._keyword_patterns.items():
            matches = pattern.findall(text_lower)
            scores[doc_type] = len(matches)

        # Apply heuristics based on structure if OCR results available
        if ocr_results:
            structure_scores = self._analyze_structure(ocr_results)
            # Combine keyword and structure scores
            for doc_type in scores:
                if doc_type in structure_scores:
                    scores[doc_type] += structure_scores[doc_type]

        # Get document type with highest score
        if not scores or max(scores.values()) == 0:
            return DocumentType.UNKNOWN, 0.0

        best_type = max(scores.items(), key=lambda x: x[1])
        total_score = sum(scores.values())
        confidence = best_type[1] / total_score if total_score > 0 else 0.0

        return best_type[0], min(confidence, 1.0)

    def _analyze_structure(self, ocr_results: List[OCRResult]) -> dict:
        """
        Analyze document structure to improve classification.

        Args:
            ocr_results: List of OCR results with bounding boxes

        Returns:
            Dictionary of structural scores for each document type
        """
        scores = {doc_type: 0 for doc_type in DocumentType}

        if not ocr_results:
            return scores

        # Extract bounding box positions
        y_positions = [result.bbox.get_center().y for result in ocr_results]
        x_positions = [result.bbox.get_center().x for result in ocr_results]

        # ID Cards tend to have text in specific regions
        if len(ocr_results) < 20:  # ID cards typically have fewer text regions
            scores[DocumentType.ID_CARD] += 2

        # Tables have more regular structure
        if self._has_table_structure(ocr_results):
            scores[DocumentType.TABLE] += 3

        # Receipts tend to be vertically aligned
        if self._is_vertically_aligned(x_positions):
            scores[DocumentType.RECEIPT] += 2

        # Contracts tend to have longer text blocks
        avg_text_length = np.mean([len(r.current_text) for r in ocr_results])
        if avg_text_length > 30:
            scores[DocumentType.CONTRACT] += 2

        return scores

    def _has_table_structure(self, ocr_results: List[OCRResult]) -> bool:
        """Check if OCR results suggest a table structure."""
        if len(ocr_results) < 10:
            return False

        # Check for alignment in rows and columns
        y_positions = [result.bbox.get_center().y for result in ocr_results]
        x_positions = [result.bbox.get_center().x for result in ocr_results]

        # Group by approximate y-position (rows)
        y_tolerance = 10
        rows = []
        sorted_results = sorted(ocr_results, key=lambda r: r.bbox.get_center().y)

        current_row = [sorted_results[0]]
        for result in sorted_results[1:]:
            if abs(result.bbox.get_center().y - current_row[-1].bbox.get_center().y) <= y_tolerance:
                current_row.append(result)
            else:
                if len(current_row) >= 3:  # At least 3 cells per row
                    rows.append(current_row)
                current_row = [result]

        # Table should have at least 3 rows
        return len(rows) >= 3

    def _is_vertically_aligned(self, x_positions: List[float]) -> bool:
        """Check if text is mostly vertically aligned (like receipts)."""
        if len(x_positions) < 3:
            return False

        # Calculate standard deviation of x positions
        std = np.std(x_positions)
        # Low standard deviation indicates vertical alignment
        return std < 50

    def classify_batch(
        self,
        images: List[Union[str, Path, Image.Image, np.ndarray]]
    ) -> List[Tuple[DocumentType, float]]:
        """
        Classify multiple documents.

        Args:
            images: List of images

        Returns:
            List of (DocumentType, confidence_score) tuples
        """
        results = []
        for image in images:
            result = self.classify(image)
            results.append(result)
        return results

    def classify_from_ocr_results(
        self,
        ocr_results: List[OCRResult]
    ) -> Tuple[DocumentType, float]:
        """
        Classify document from OCR results.

        Args:
            ocr_results: List of OCR results

        Returns:
            Tuple of (DocumentType, confidence_score)
        """
        # Combine all text
        full_text = ' '.join(result.current_text for result in ocr_results)
        return self.classify_from_text(full_text, ocr_results)


__all__ = ["DocumentClassifier"]
