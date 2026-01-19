"""Document template models for structured field extraction."""

from src.extraction.templates.invoice import InvoiceFields, LineItem
from src.extraction.templates.id_card import IDCardFields
from src.extraction.templates.receipt import ReceiptFields, ReceiptItem

__all__ = [
    "InvoiceFields",
    "LineItem",
    "IDCardFields",
    "ReceiptFields",
    "ReceiptItem",
]
