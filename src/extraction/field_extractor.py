"""Field extractor for extracting structured data from OCR results."""

import re
from decimal import Decimal, InvalidOperation
from datetime import datetime
from typing import List, Dict, Any, Optional
from dateutil import parser as date_parser

from src.models.document import DocumentType
from src.models.ocr_result import OCRResult
from src.extraction.templates.invoice import InvoiceFields, LineItem
from src.extraction.templates.id_card import IDCardFields
from src.extraction.templates.receipt import ReceiptFields, ReceiptItem


class FieldExtractor:
    """
    Extract structured fields from OCR results based on document type.

    This MVP implementation uses pattern matching and heuristics.
    """

    def __init__(self, document_type: DocumentType):
        """
        Initialize field extractor.

        Args:
            document_type: Type of document to extract fields from
        """
        self.document_type = document_type

    def extract(self, ocr_results: List[OCRResult]) -> Dict[str, Any]:
        """
        Extract fields from OCR results.

        Args:
            ocr_results: List of OCR results

        Returns:
            Dictionary of extracted fields
        """
        if self.document_type == DocumentType.INVOICE:
            return self.extract_invoice(ocr_results).model_dump()
        elif self.document_type == DocumentType.ID_CARD:
            return self.extract_id_card(ocr_results).model_dump()
        elif self.document_type == DocumentType.RECEIPT:
            return self.extract_receipt(ocr_results).model_dump()
        else:
            return {}

    def extract_invoice(self, results: List[OCRResult]) -> InvoiceFields:
        """
        Extract invoice fields from OCR results.

        Args:
            results: List of OCR results

        Returns:
            InvoiceFields model
        """
        fields = InvoiceFields()
        text_blocks = [r.current_text for r in results]
        full_text = '\n'.join(text_blocks)

        # Extract invoice number
        invoice_num = self._extract_pattern(
            full_text,
            [
                r'invoice\s*(?:number|no|#)[\s:]*(\S+)',
                r'số\s*hóa\s*đơn[\s:]*(\S+)',
                r'inv[\s#-]*(\d+)',
            ],
            case_insensitive=True
        )
        if invoice_num:
            fields.invoice_number = invoice_num

        # Extract dates
        date_match = self._extract_date(full_text, ['date', 'ngày'])
        if date_match:
            fields.date = date_match

        due_date = self._extract_date(full_text, ['due date', 'ngày đến hạn'])
        if due_date:
            fields.due_date = due_date

        # Extract vendor name
        vendor = self._extract_pattern(
            full_text,
            [
                r'(?:from|vendor|seller)[\s:]+([^\n]+)',
                r'(?:công ty|cty)[\s:]+([^\n]+)',
            ],
            case_insensitive=True
        )
        if vendor:
            fields.vendor_name = vendor.strip()

        # Extract customer name
        customer = self._extract_pattern(
            full_text,
            [
                r'(?:to|bill to|customer|buyer)[\s:]+([^\n]+)',
                r'(?:khách hàng|người mua)[\s:]+([^\n]+)',
            ],
            case_insensitive=True
        )
        if customer:
            fields.customer_name = customer.strip()

        # Extract amounts
        total = self._extract_amount(full_text, ['total', 'tổng cộng', 'thành tiền'])
        if total:
            fields.total_amount = total

        tax = self._extract_amount(full_text, ['tax', 'vat', 'thuế'])
        if tax:
            fields.tax_amount = tax

        subtotal = self._extract_amount(full_text, ['subtotal', 'tổng phụ'])
        if subtotal:
            fields.subtotal = subtotal

        # Extract line items (basic implementation)
        fields.line_items = self._extract_line_items(results)

        return fields

    def extract_id_card(self, results: List[OCRResult]) -> IDCardFields:
        """
        Extract ID card fields from OCR results.

        Args:
            results: List of OCR results

        Returns:
            IDCardFields model
        """
        fields = IDCardFields()
        text_blocks = [r.current_text for r in results]
        full_text = '\n'.join(text_blocks)

        # Extract full name
        name = self._extract_pattern(
            full_text,
            [
                r'(?:họ và tên|họ tên|full name|name)[\s:]+([^\n]+)',
                r'(?:tên|name)[\s:]+([^\n]+)',
            ],
            case_insensitive=True
        )
        if name:
            fields.full_name = name.strip()

        # Extract ID number
        id_num = self._extract_pattern(
            full_text,
            [
                r'(?:số|no)[\s:]*(\d{9,12})',
                r'(?:cccd|cmnd)[\s:]*(\d{9,12})',
                r'\b(\d{12})\b',  # 12-digit CCCD
                r'\b(\d{9})\b',   # 9-digit CMND
            ],
            case_insensitive=True
        )
        if id_num:
            # Clean and validate
            id_num_clean = re.sub(r'\D', '', id_num)
            if len(id_num_clean) in [9, 12]:
                fields.id_number = id_num_clean
                fields.card_type = 'CCCD' if len(id_num_clean) == 12 else 'CMND'

        # Extract date of birth
        dob = self._extract_date(
            full_text,
            ['date of birth', 'dob', 'ngày sinh', 'sinh ngày']
        )
        if dob:
            fields.date_of_birth = dob.date()

        # Extract gender
        gender = self._extract_pattern(
            full_text,
            [
                r'(?:giới tính|sex|gender)[\s:]+(\w+)',
            ],
            case_insensitive=True
        )
        if gender:
            fields.gender = gender

        # Extract nationality
        nationality = self._extract_pattern(
            full_text,
            [
                r'(?:quốc tịch|nationality)[\s:]+([^\n]+)',
            ],
            case_insensitive=True
        )
        if nationality:
            fields.nationality = nationality.strip()

        # Extract address
        address = self._extract_pattern(
            full_text,
            [
                r'(?:nơi thường trú|địa chỉ|address)[\s:]+([^\n]+)',
            ],
            case_insensitive=True
        )
        if address:
            fields.address = address.strip()

        # Extract issue date
        issue_date = self._extract_date(
            full_text,
            ['issue date', 'ngày cấp', 'cấp ngày']
        )
        if issue_date:
            fields.issue_date = issue_date.date()

        return fields

    def extract_receipt(self, results: List[OCRResult]) -> ReceiptFields:
        """
        Extract receipt fields from OCR results.

        Args:
            results: List of OCR results

        Returns:
            ReceiptFields model
        """
        fields = ReceiptFields()
        text_blocks = [r.current_text for r in results]
        full_text = '\n'.join(text_blocks)

        # Extract store name (usually at the top)
        if text_blocks:
            fields.store_name = text_blocks[0].strip()

        # Extract receipt number
        receipt_num = self._extract_pattern(
            full_text,
            [
                r'receipt\s*(?:no|#)[\s:]*(\S+)',
                r'bill\s*(?:no|#)[\s:]*(\S+)',
            ],
            case_insensitive=True
        )
        if receipt_num:
            fields.receipt_number = receipt_num

        # Extract date
        date_match = self._extract_date(full_text, ['date', 'time', 'ngày'])
        if date_match:
            fields.date = date_match

        # Extract total
        total = self._extract_amount(full_text, ['total', 'tổng', 'sum'])
        if total:
            fields.total_amount = total

        # Extract payment method
        payment = self._extract_pattern(
            full_text,
            [
                r'(?:payment|thanh toán)[\s:]+(\w+)',
            ],
            case_insensitive=True
        )
        if payment:
            fields.payment_method = payment

        return fields

    def _extract_pattern(
        self,
        text: str,
        patterns: List[str],
        case_insensitive: bool = False
    ) -> Optional[str]:
        """
        Extract text matching any of the given patterns.

        Args:
            text: Text to search
            patterns: List of regex patterns
            case_insensitive: Whether to use case-insensitive matching

        Returns:
            Matched text or None
        """
        flags = re.IGNORECASE if case_insensitive else 0
        for pattern in patterns:
            match = re.search(pattern, text, flags)
            if match:
                return match.group(1).strip()
        return None

    def _extract_date(
        self,
        text: str,
        keywords: List[str]
    ) -> Optional[datetime]:
        """
        Extract date from text near keywords.

        Args:
            text: Text to search
            keywords: Keywords to look for near dates

        Returns:
            Parsed datetime or None
        """
        # Common date patterns
        date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # DD/MM/YYYY or MM/DD/YYYY
            r'\d{2,4}[/-]\d{1,2}[/-]\d{1,2}',  # YYYY/MM/DD
            r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4}',
        ]

        for keyword in keywords:
            # Look for date near keyword
            pattern = rf'{keyword}[\s:]+({"|".join(date_patterns)})'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                date_str = match.group(1)
                try:
                    return date_parser.parse(date_str, dayfirst=True)
                except (ValueError, TypeError):
                    pass

        # Fallback: try to find any date in the text
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return date_parser.parse(match.group(0), dayfirst=True)
                except (ValueError, TypeError):
                    pass

        return None

    def _extract_amount(
        self,
        text: str,
        keywords: List[str]
    ) -> Optional[Decimal]:
        """
        Extract monetary amount from text near keywords.

        Args:
            text: Text to search
            keywords: Keywords to look for near amounts

        Returns:
            Decimal amount or None
        """
        # Common amount patterns
        amount_patterns = [
            r'[\$₫€£¥]\s*[\d,]+\.?\d*',  # With currency symbol
            r'[\d,]+\.?\d*\s*(?:USD|VND|EUR|GBP)',  # With currency code
            r'[\d,]+\.?\d+',  # Just numbers
        ]

        for keyword in keywords:
            # Look for amount near keyword
            pattern = rf'{keyword}[\s:]+({"|".join(amount_patterns)})'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1)
                # Clean amount string
                amount_str = re.sub(r'[^\d.]', '', amount_str)
                try:
                    return Decimal(amount_str)
                except InvalidOperation:
                    pass

        return None

    def _extract_line_items(self, results: List[OCRResult]) -> List[LineItem]:
        """
        Extract line items from OCR results (basic implementation).

        Args:
            results: List of OCR results

        Returns:
            List of LineItem objects
        """
        # This is a simplified implementation
        # A more sophisticated version would analyze table structure
        items = []

        for result in results:
            text = result.current_text
            # Look for patterns like: Description [Qty] [Price] [Amount]
            # Example: "Product A 2 10.00 20.00"
            pattern = r'(.+?)\s+(\d+)\s+([\d,.]+)\s+([\d,.]+)'
            match = re.match(pattern, text)
            if match:
                try:
                    item = LineItem(
                        description=match.group(1).strip(),
                        quantity=Decimal(match.group(2)),
                        unit_price=Decimal(match.group(3).replace(',', '')),
                        amount=Decimal(match.group(4).replace(',', ''))
                    )
                    items.append(item)
                except (InvalidOperation, ValueError):
                    pass

        return items


__all__ = ["FieldExtractor"]
