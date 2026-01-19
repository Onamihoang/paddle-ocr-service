"""ID Card document template (Vietnamese CCCD/CMND)."""

from datetime import date
from typing import Optional
from pydantic import BaseModel, Field, field_validator
import re


class IDCardFields(BaseModel):
    """
    Structured fields extracted from an ID card (CCCD/CMND).

    Attributes:
        full_name: Full name on the ID
        id_number: ID card number
        date_of_birth: Date of birth
        gender: Gender (Male/Female)
        nationality: Nationality
        ethnicity: Ethnicity/ethnic group
        religion: Religion (optional)
        place_of_origin: Place of origin/hometown
        address: Current residential address
        issue_date: Date when ID was issued
        expiry_date: Expiry date (optional, new cards may have no expiry)
        identifying_features: Identifying features/marks
        card_type: Type of ID card (CCCD, CMND, etc.)
    """
    full_name: Optional[str] = Field(
        None,
        min_length=1,
        description="Full name"
    )
    id_number: Optional[str] = Field(
        None,
        min_length=9,
        max_length=12,
        description="ID card number (9 or 12 digits)"
    )
    date_of_birth: Optional[date] = Field(
        None,
        description="Date of birth"
    )
    gender: Optional[str] = Field(
        None,
        description="Gender"
    )
    nationality: Optional[str] = Field(
        None,
        description="Nationality"
    )
    ethnicity: Optional[str] = Field(
        None,
        description="Ethnicity"
    )
    religion: Optional[str] = Field(
        None,
        description="Religion"
    )
    place_of_origin: Optional[str] = Field(
        None,
        description="Place of origin"
    )
    address: Optional[str] = Field(
        None,
        description="Residential address"
    )
    issue_date: Optional[date] = Field(
        None,
        description="Issue date"
    )
    expiry_date: Optional[date] = Field(
        None,
        description="Expiry date"
    )
    identifying_features: Optional[str] = Field(
        None,
        description="Identifying features"
    )
    card_type: str = Field(
        default="CCCD",
        description="Card type (CCCD, CMND)"
    )

    @field_validator('id_number')
    @classmethod
    def validate_id_number(cls, v: Optional[str]) -> Optional[str]:
        """Validate ID number format."""
        if v is None:
            return v

        # Remove spaces and dashes
        cleaned = re.sub(r'[\s-]', '', v)

        # Check if it's all digits
        if not cleaned.isdigit():
            raise ValueError("ID number must contain only digits")

        # Check length (CMND: 9 digits, CCCD: 12 digits)
        if len(cleaned) not in [9, 12]:
            raise ValueError("ID number must be 9 or 12 digits")

        return cleaned

    @field_validator('gender')
    @classmethod
    def validate_gender(cls, v: Optional[str]) -> Optional[str]:
        """Normalize gender value."""
        if v is None:
            return v

        v_lower = v.lower()
        if v_lower in ['nam', 'male', 'm']:
            return 'Male'
        elif v_lower in ['nữ', 'nu', 'female', 'f']:
            return 'Female'
        return v

    @field_validator('card_type')
    @classmethod
    def validate_card_type(cls, v: str) -> str:
        """Validate card type."""
        valid_types = ['CCCD', 'CMND', 'ID']
        v_upper = v.upper()
        if v_upper not in valid_types:
            return 'CCCD'  # Default to CCCD
        return v_upper

    @field_validator('expiry_date')
    @classmethod
    def validate_expiry_date(cls, v: Optional[date], info) -> Optional[date]:
        """Validate expiry date is after issue date."""
        if v is not None and 'issue_date' in info.data:
            issue_date = info.data.get('issue_date')
            if issue_date is not None and v <= issue_date:
                raise ValueError("Expiry date must be after issue date")
        return v

    def is_cccd(self) -> bool:
        """Check if this is a CCCD (12-digit)."""
        return self.id_number is not None and len(self.id_number) == 12

    def is_cmnd(self) -> bool:
        """Check if this is a CMND (9-digit)."""
        return self.id_number is not None and len(self.id_number) == 9

    def is_expired(self) -> bool:
        """Check if the ID card is expired."""
        if self.expiry_date is None:
            return False  # No expiry date means it doesn't expire
        from datetime import date as date_today
        return self.expiry_date < date_today.today()

    def is_valid(self) -> bool:
        """Check if required fields are present."""
        return (
            self.full_name is not None
            and self.id_number is not None
            and self.date_of_birth is not None
        )

    def calculate_age(self) -> Optional[int]:
        """Calculate age from date of birth."""
        if self.date_of_birth is None:
            return None
        from datetime import date as date_today
        today = date_today.today()
        age = today.year - self.date_of_birth.year
        if today.month < self.date_of_birth.month or (
            today.month == self.date_of_birth.month and today.day < self.date_of_birth.day
        ):
            age -= 1
        return age


__all__ = ["IDCardFields"]
