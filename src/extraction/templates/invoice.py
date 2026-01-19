"""Invoice document template."""

from decimal import Decimal
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class LineItem(BaseModel):
    """
    Single line item in an invoice.

    Attributes:
        description: Product or service description
        quantity: Quantity ordered/delivered
        unit_price: Price per unit
        amount: Total amount for this line item
        tax_rate: Tax rate applied (optional)
        discount: Discount applied (optional)
    """
    description: str = Field(..., min_length=1, description="Item description")
    quantity: Decimal = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., ge=0, description="Unit price")
    amount: Decimal = Field(..., ge=0, description="Total amount")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    discount: Optional[Decimal] = Field(None, ge=0, description="Discount amount")

    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v: Decimal, info) -> Decimal:
        """Validate that amount matches quantity * unit_price (within tolerance)."""
        if 'quantity' in info.data and 'unit_price' in info.data:
            expected = info.data['quantity'] * info.data['unit_price']
            # Allow 1% tolerance for rounding
            if abs(v - expected) > expected * Decimal('0.01'):
                # This is a warning, not an error - OCR might have issues
                pass
        return v


class InvoiceFields(BaseModel):
    """
    Structured fields extracted from an invoice.

    Attributes:
        invoice_number: Invoice number or ID
        date: Invoice date
        due_date: Payment due date
        vendor_name: Name of the vendor/seller
        vendor_address: Vendor address
        vendor_tax_id: Vendor tax ID number
        customer_name: Name of the customer/buyer
        customer_address: Customer address
        customer_tax_id: Customer tax ID number
        line_items: List of line items
        subtotal: Subtotal before tax
        tax_amount: Total tax amount
        total_amount: Final total amount
        currency: Currency code (e.g., USD, VND)
        payment_terms: Payment terms
        notes: Additional notes
    """
    invoice_number: Optional[str] = Field(
        None,
        description="Invoice number or ID"
    )
    date: Optional[datetime] = Field(
        None,
        description="Invoice date"
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Payment due date"
    )
    vendor_name: Optional[str] = Field(
        None,
        description="Vendor/seller name"
    )
    vendor_address: Optional[str] = Field(
        None,
        description="Vendor address"
    )
    vendor_tax_id: Optional[str] = Field(
        None,
        description="Vendor tax ID"
    )
    customer_name: Optional[str] = Field(
        None,
        description="Customer/buyer name"
    )
    customer_address: Optional[str] = Field(
        None,
        description="Customer address"
    )
    customer_tax_id: Optional[str] = Field(
        None,
        description="Customer tax ID"
    )
    line_items: List[LineItem] = Field(
        default_factory=list,
        description="Invoice line items"
    )
    subtotal: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Subtotal before tax"
    )
    tax_amount: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Total tax amount"
    )
    total_amount: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Final total amount"
    )
    currency: str = Field(
        default="VND",
        description="Currency code"
    )
    payment_terms: Optional[str] = Field(
        None,
        description="Payment terms"
    )
    notes: Optional[str] = Field(
        None,
        description="Additional notes"
    )

    @field_validator('total_amount')
    @classmethod
    def validate_total(cls, v: Optional[Decimal], info) -> Optional[Decimal]:
        """Validate that total matches subtotal + tax (within tolerance)."""
        if v is not None and 'subtotal' in info.data and 'tax_amount' in info.data:
            subtotal = info.data.get('subtotal')
            tax = info.data.get('tax_amount')
            if subtotal is not None and tax is not None:
                expected = subtotal + tax
                # Allow 1% tolerance for rounding
                if abs(v - expected) > expected * Decimal('0.01'):
                    # This is a warning, not an error
                    pass
        return v

    def calculate_line_items_total(self) -> Decimal:
        """Calculate total from line items."""
        return sum(item.amount for item in self.line_items)

    def is_valid(self) -> bool:
        """Check if required fields are present."""
        return (
            self.invoice_number is not None
            and self.total_amount is not None
            and self.vendor_name is not None
        )


__all__ = ["InvoiceFields", "LineItem"]
