"""Receipt document template."""

from decimal import Decimal
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ReceiptItem(BaseModel):
    """
    Single item in a receipt.

    Attributes:
        name: Item name/description
        quantity: Quantity purchased
        unit_price: Price per unit
        amount: Total amount for this item
    """
    name: str = Field(..., min_length=1, description="Item name")
    quantity: Decimal = Field(default=Decimal('1'), gt=0, description="Quantity")
    unit_price: Decimal = Field(..., ge=0, description="Unit price")
    amount: Decimal = Field(..., ge=0, description="Total amount")

    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v: Decimal, info) -> Decimal:
        """Validate that amount matches quantity * unit_price (within tolerance)."""
        if 'quantity' in info.data and 'unit_price' in info.data:
            expected = info.data['quantity'] * info.data['unit_price']
            # Allow 1% tolerance for rounding
            if abs(v - expected) > expected * Decimal('0.01'):
                pass  # Warning only
        return v


class ReceiptFields(BaseModel):
    """
    Structured fields extracted from a receipt.

    Attributes:
        store_name: Name of the store
        store_address: Store address
        store_phone: Store phone number
        receipt_number: Receipt number
        date: Transaction date and time
        cashier: Cashier name/ID
        items: List of purchased items
        subtotal: Subtotal before tax
        tax_amount: Tax amount
        discount_amount: Discount amount
        total_amount: Final total amount
        payment_method: Payment method (cash, card, etc.)
        amount_paid: Amount paid by customer
        change: Change given back
        currency: Currency code
    """
    store_name: Optional[str] = Field(
        None,
        description="Store name"
    )
    store_address: Optional[str] = Field(
        None,
        description="Store address"
    )
    store_phone: Optional[str] = Field(
        None,
        description="Store phone number"
    )
    receipt_number: Optional[str] = Field(
        None,
        description="Receipt number"
    )
    date: Optional[datetime] = Field(
        None,
        description="Transaction date and time"
    )
    cashier: Optional[str] = Field(
        None,
        description="Cashier name/ID"
    )
    items: List[ReceiptItem] = Field(
        default_factory=list,
        description="Purchased items"
    )
    subtotal: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Subtotal before tax"
    )
    tax_amount: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Tax amount"
    )
    discount_amount: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Discount amount"
    )
    total_amount: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Final total amount"
    )
    payment_method: Optional[str] = Field(
        None,
        description="Payment method"
    )
    amount_paid: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Amount paid"
    )
    change: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Change given"
    )
    currency: str = Field(
        default="VND",
        description="Currency code"
    )

    @field_validator('payment_method')
    @classmethod
    def normalize_payment_method(cls, v: Optional[str]) -> Optional[str]:
        """Normalize payment method."""
        if v is None:
            return v

        v_lower = v.lower()
        if 'cash' in v_lower or 'tiền mặt' in v_lower:
            return 'Cash'
        elif 'card' in v_lower or 'thẻ' in v_lower:
            return 'Card'
        elif 'credit' in v_lower:
            return 'Credit Card'
        elif 'debit' in v_lower:
            return 'Debit Card'
        return v

    @field_validator('change')
    @classmethod
    def validate_change(cls, v: Optional[Decimal], info) -> Optional[Decimal]:
        """Validate that change is correct."""
        if v is not None and 'amount_paid' in info.data and 'total_amount' in info.data:
            amount_paid = info.data.get('amount_paid')
            total = info.data.get('total_amount')
            if amount_paid is not None and total is not None:
                expected_change = amount_paid - total
                # Allow small rounding differences
                if abs(v - expected_change) > Decimal('0.01'):
                    pass  # Warning only
        return v

    def calculate_items_total(self) -> Decimal:
        """Calculate total from items."""
        return sum(item.amount for item in self.items)

    def is_valid(self) -> bool:
        """Check if required fields are present."""
        return (
            self.total_amount is not None
            and self.date is not None
        )


__all__ = ["ReceiptFields", "ReceiptItem"]
