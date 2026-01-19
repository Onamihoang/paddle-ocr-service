"""Date validator for validating date formats and ranges."""

from datetime import datetime, date
from typing import Tuple, Union, Any
from dateutil import parser as date_parser


class DateValidator:
    """
    Validator for date fields.

    Supports:
    - Date format validation
    - Date range validation
    - Future/past date validation
    """

    def validate(
        self,
        value: Any,
        min_date: Union[datetime, date, None] = None,
        max_date: Union[datetime, date, None] = None,
        allow_future: bool = True,
        allow_past: bool = True
    ) -> Tuple[bool, str]:
        """
        Validate a date value.

        Args:
            value: Date value to validate (datetime, date, or string)
            min_date: Minimum allowed date
            max_date: Maximum allowed date
            allow_future: Whether future dates are allowed
            allow_past: Whether past dates are allowed

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Parse date if it's a string
        if isinstance(value, str):
            try:
                parsed_date = date_parser.parse(value, dayfirst=True)
            except (ValueError, TypeError) as e:
                return False, f"Invalid date format: {str(e)}"
        elif isinstance(value, datetime):
            parsed_date = value
        elif isinstance(value, date):
            parsed_date = datetime.combine(value, datetime.min.time())
        else:
            return False, f"Unsupported date type: {type(value)}"

        # Check future/past
        now = datetime.now()
        if not allow_future and parsed_date > now:
            return False, "Future dates are not allowed"
        if not allow_past and parsed_date < now:
            return False, "Past dates are not allowed"

        # Check min/max range
        if min_date is not None:
            min_dt = min_date if isinstance(min_date, datetime) else datetime.combine(min_date, datetime.min.time())
            if parsed_date < min_dt:
                return False, f"Date must be on or after {min_date}"

        if max_date is not None:
            max_dt = max_date if isinstance(max_date, datetime) else datetime.combine(max_date, datetime.min.time())
            if parsed_date > max_dt:
                return False, f"Date must be on or before {max_date}"

        return True, ""

    def validate_date_of_birth(self, value: Any, max_age: int = 150) -> Tuple[bool, str]:
        """
        Validate date of birth.

        Args:
            value: Date of birth value
            max_age: Maximum age in years

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Date of birth must be in the past
        is_valid, message = self.validate(value, allow_future=False)
        if not is_valid:
            return is_valid, message

        # Parse the date
        if isinstance(value, str):
            try:
                parsed_date = date_parser.parse(value, dayfirst=True).date()
            except (ValueError, TypeError) as e:
                return False, f"Invalid date format: {str(e)}"
        elif isinstance(value, datetime):
            parsed_date = value.date()
        elif isinstance(value, date):
            parsed_date = value
        else:
            return False, f"Unsupported date type: {type(value)}"

        # Check age
        today = date.today()
        age = today.year - parsed_date.year - (
            (today.month, today.day) < (parsed_date.month, parsed_date.day)
        )

        if age > max_age:
            return False, f"Age cannot be more than {max_age} years"

        if age < 0:
            return False, "Date of birth cannot be in the future"

        return True, ""

    def validate_expiry_date(self, value: Any, issue_date: Any = None) -> Tuple[bool, str]:
        """
        Validate expiry date.

        Args:
            value: Expiry date value
            issue_date: Issue date (expiry must be after this)

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Parse expiry date
        if isinstance(value, str):
            try:
                expiry = date_parser.parse(value, dayfirst=True).date()
            except (ValueError, TypeError) as e:
                return False, f"Invalid date format: {str(e)}"
        elif isinstance(value, datetime):
            expiry = value.date()
        elif isinstance(value, date):
            expiry = value
        else:
            return False, f"Unsupported date type: {type(value)}"

        # Check if expiry is after issue date
        if issue_date is not None:
            if isinstance(issue_date, str):
                try:
                    issue = date_parser.parse(issue_date, dayfirst=True).date()
                except (ValueError, TypeError) as e:
                    return False, f"Invalid issue date format: {str(e)}"
            elif isinstance(issue_date, datetime):
                issue = issue_date.date()
            elif isinstance(issue_date, date):
                issue = issue_date
            else:
                return False, f"Unsupported issue date type: {type(issue_date)}"

            if expiry <= issue:
                return False, "Expiry date must be after issue date"

        return True, ""

    def is_expired(self, expiry_date: Union[datetime, date, str]) -> bool:
        """
        Check if a date has expired.

        Args:
            expiry_date: Expiry date to check

        Returns:
            True if expired
        """
        # Parse date
        if isinstance(expiry_date, str):
            try:
                expiry = date_parser.parse(expiry_date, dayfirst=True).date()
            except (ValueError, TypeError):
                return False  # Can't determine, assume not expired
        elif isinstance(expiry_date, datetime):
            expiry = expiry_date.date()
        elif isinstance(expiry_date, date):
            expiry = expiry_date
        else:
            return False

        return expiry < date.today()


__all__ = ["DateValidator"]
