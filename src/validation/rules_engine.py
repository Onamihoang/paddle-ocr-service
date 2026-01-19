"""Rules engine for field validation."""

import re
from decimal import Decimal
from datetime import datetime, date
from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field

from src.validation.validators.date_validator import DateValidator
from src.validation.validators.id_validator import IDValidator


class ValidationRule(BaseModel):
    """
    Validation rule for a field.

    Attributes:
        field: Field name to validate
        rule_type: Type of validation (regex, range, checksum, format, required)
        pattern: Regex pattern for regex validation
        min_value: Minimum value for range validation
        max_value: Maximum value for range validation
        format_type: Format type for format validation (date, email, phone, etc.)
        required: Whether the field is required
        custom_message: Custom error message
    """
    field: str = Field(..., min_length=1, description="Field name")
    rule_type: str = Field(
        ...,
        description="Validation type: regex, range, checksum, format, required"
    )
    pattern: Optional[str] = Field(None, description="Regex pattern")
    min_value: Optional[Union[int, float, Decimal]] = Field(None, description="Minimum value")
    max_value: Optional[Union[int, float, Decimal]] = Field(None, description="Maximum value")
    format_type: Optional[str] = Field(None, description="Format type")
    required: bool = Field(default=False, description="Is field required")
    custom_message: Optional[str] = Field(None, description="Custom error message")


class ValidationError(BaseModel):
    """
    Validation error details.

    Attributes:
        field: Field name that failed validation
        rule_type: Type of validation that failed
        message: Error message
        value: Value that failed validation
    """
    field: str
    rule_type: str
    message: str
    value: Any


class ValidationResult(BaseModel):
    """
    Result of validation.

    Attributes:
        is_valid: Whether all validations passed
        errors: List of validation errors
        warnings: List of validation warnings
    """
    is_valid: bool = Field(default=True, description="All validations passed")
    errors: List[ValidationError] = Field(default_factory=list, description="Validation errors")
    warnings: List[ValidationError] = Field(default_factory=list, description="Validation warnings")

    def add_error(
        self,
        field: str,
        rule_type: str,
        message: str,
        value: Any = None
    ) -> None:
        """Add a validation error."""
        self.errors.append(
            ValidationError(
                field=field,
                rule_type=rule_type,
                message=message,
                value=value
            )
        )
        self.is_valid = False

    def add_warning(
        self,
        field: str,
        rule_type: str,
        message: str,
        value: Any = None
    ) -> None:
        """Add a validation warning."""
        self.warnings.append(
            ValidationError(
                field=field,
                rule_type=rule_type,
                message=message,
                value=value
            )
        )


class RulesEngine:
    """
    Engine for validating fields against rules.

    Supports multiple validation types:
    - regex: Pattern matching
    - range: Numeric range validation
    - checksum: Checksum validation (e.g., ID numbers)
    - format: Format validation (date, email, phone, etc.)
    - required: Required field validation
    """

    def __init__(self):
        """Initialize rules engine with validators."""
        self.date_validator = DateValidator()
        self.id_validator = IDValidator()

    def validate(
        self,
        fields: Dict[str, Any],
        rules: List[ValidationRule]
    ) -> ValidationResult:
        """
        Validate fields against rules.

        Args:
            fields: Dictionary of field values
            rules: List of validation rules

        Returns:
            ValidationResult with errors and warnings
        """
        result = ValidationResult()

        for rule in rules:
            field_value = fields.get(rule.field)

            # Check required fields
            if rule.required and (field_value is None or field_value == ''):
                result.add_error(
                    field=rule.field,
                    rule_type='required',
                    message=rule.custom_message or f"Field '{rule.field}' is required",
                    value=field_value
                )
                continue

            # Skip validation if field is None and not required
            if field_value is None:
                continue

            # Apply validation based on rule type
            if rule.rule_type == 'regex':
                self._validate_regex(rule, field_value, result)
            elif rule.rule_type == 'range':
                self._validate_range(rule, field_value, result)
            elif rule.rule_type == 'checksum':
                self._validate_checksum(rule, field_value, result)
            elif rule.rule_type == 'format':
                self._validate_format(rule, field_value, result)

        return result

    def _validate_regex(
        self,
        rule: ValidationRule,
        value: Any,
        result: ValidationResult
    ) -> None:
        """Validate using regex pattern."""
        if not rule.pattern:
            result.add_error(
                field=rule.field,
                rule_type='regex',
                message="Regex pattern is required for regex validation",
                value=value
            )
            return

        value_str = str(value)
        if not re.match(rule.pattern, value_str):
            result.add_error(
                field=rule.field,
                rule_type='regex',
                message=rule.custom_message or f"Field '{rule.field}' does not match pattern",
                value=value
            )

    def _validate_range(
        self,
        rule: ValidationRule,
        value: Any,
        result: ValidationResult
    ) -> None:
        """Validate numeric range."""
        try:
            numeric_value = Decimal(str(value))
        except (ValueError, TypeError):
            result.add_error(
                field=rule.field,
                rule_type='range',
                message=f"Field '{rule.field}' must be numeric",
                value=value
            )
            return

        if rule.min_value is not None and numeric_value < Decimal(str(rule.min_value)):
            result.add_error(
                field=rule.field,
                rule_type='range',
                message=rule.custom_message or f"Field '{rule.field}' must be >= {rule.min_value}",
                value=value
            )

        if rule.max_value is not None and numeric_value > Decimal(str(rule.max_value)):
            result.add_error(
                field=rule.field,
                rule_type='range',
                message=rule.custom_message or f"Field '{rule.field}' must be <= {rule.max_value}",
                value=value
            )

    def _validate_checksum(
        self,
        rule: ValidationRule,
        value: Any,
        result: ValidationResult
    ) -> None:
        """Validate using checksum (e.g., ID numbers)."""
        value_str = str(value)

        # Check if it's a Vietnamese ID number
        if rule.format_type in ['cccd', 'cmnd', 'id_card']:
            is_valid, message = self.id_validator.validate(value_str)
            if not is_valid:
                result.add_error(
                    field=rule.field,
                    rule_type='checksum',
                    message=rule.custom_message or message,
                    value=value
                )

    def _validate_format(
        self,
        rule: ValidationRule,
        value: Any,
        result: ValidationResult
    ) -> None:
        """Validate specific formats."""
        if not rule.format_type:
            result.add_error(
                field=rule.field,
                rule_type='format',
                message="Format type is required for format validation",
                value=value
            )
            return

        format_type = rule.format_type.lower()

        if format_type == 'date':
            is_valid, message = self.date_validator.validate(value)
            if not is_valid:
                result.add_error(
                    field=rule.field,
                    rule_type='format',
                    message=rule.custom_message or message,
                    value=value
                )

        elif format_type == 'email':
            self._validate_email(rule, value, result)

        elif format_type == 'phone':
            self._validate_phone(rule, value, result)

    def _validate_email(
        self,
        rule: ValidationRule,
        value: Any,
        result: ValidationResult
    ) -> None:
        """Validate email format."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, str(value)):
            result.add_error(
                field=rule.field,
                rule_type='format',
                message=rule.custom_message or f"Field '{rule.field}' is not a valid email",
                value=value
            )

    def _validate_phone(
        self,
        rule: ValidationRule,
        value: Any,
        result: ValidationResult
    ) -> None:
        """Validate phone number format."""
        # Vietnamese phone number pattern
        phone_pattern = r'^(\+84|84|0)[0-9]{9,10}$'
        cleaned_value = re.sub(r'[\s\-()]', '', str(value))
        if not re.match(phone_pattern, cleaned_value):
            result.add_error(
                field=rule.field,
                rule_type='format',
                message=rule.custom_message or f"Field '{rule.field}' is not a valid phone number",
                value=value
            )


__all__ = ["ValidationRule", "ValidationError", "ValidationResult", "RulesEngine"]
