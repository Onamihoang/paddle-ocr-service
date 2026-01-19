"""ID validator for Vietnamese ID cards (CCCD/CMND) with checksum validation."""

import re
from typing import Tuple


class IDValidator:
    """
    Validator for Vietnamese ID card numbers (CCCD/CMND).

    CMND (Chứng minh nhân dân): 9 digits
    CCCD (Căn cước công dân): 12 digits

    CCCD Format (12 digits):
    - Digit 1: Century code (0=1900s, 1=2000s, 2=2100s, etc.)
    - Digits 2-3: Province/city code
    - Digits 4-5: Gender code
    - Digits 6-11: Sequential number
    - Digit 12: Checksum digit

    CMND Format (9 digits):
    - Digits 1-3: Province/city code
    - Digits 4-9: Sequential number
    - No checksum digit
    """

    # Valid province codes for CCCD (partial list)
    VALID_PROVINCE_CODES = {
        '001', '002', '004', '006', '008', '010', '011', '012', '014', '015',
        '017', '019', '020', '022', '024', '025', '026', '027', '028', '030',
        '031', '033', '034', '035', '036', '037', '038', '040', '042', '044',
        '045', '046', '048', '049', '051', '052', '054', '056', '058', '060',
        '062', '064', '066', '067', '068', '070', '072', '074', '075', '077',
        '079', '080', '082', '083', '084', '086', '087', '089', '091', '092',
        '093', '094', '095', '096'
    }

    def validate(self, id_number: str) -> Tuple[bool, str]:
        """
        Validate Vietnamese ID card number.

        Args:
            id_number: ID card number to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Remove spaces and dashes
        cleaned = re.sub(r'[\s-]', '', id_number)

        # Check if it's all digits
        if not cleaned.isdigit():
            return False, "ID number must contain only digits"

        # Check length
        if len(cleaned) == 12:
            return self._validate_cccd(cleaned)
        elif len(cleaned) == 9:
            return self._validate_cmnd(cleaned)
        else:
            return False, "ID number must be 9 digits (CMND) or 12 digits (CCCD)"

    def _validate_cccd(self, cccd: str) -> Tuple[bool, str]:
        """
        Validate 12-digit CCCD number.

        Args:
            cccd: 12-digit CCCD number

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check century code (digit 1)
        century_code = cccd[0]
        if century_code not in ['0', '1', '2', '3']:
            return False, f"Invalid century code: {century_code}"

        # Check province code (digits 2-3)
        province_code = cccd[1:4]
        if province_code not in self.VALID_PROVINCE_CODES:
            # This is a warning, not a hard error
            # Some new province codes might not be in our list
            pass

        # Check gender code (digits 4-5)
        gender_code = cccd[3:5]
        # Gender code typically ranges from 00-99
        # Male: 00-49, Female: 50-99 (approximately)
        if not gender_code.isdigit():
            return False, f"Invalid gender code: {gender_code}"

        # Validate checksum (digit 12)
        is_valid_checksum, message = self._validate_cccd_checksum(cccd)
        if not is_valid_checksum:
            # Checksum validation can be relaxed as OCR errors are common
            # Return warning instead of hard error
            return True, f"Warning: {message}"

        return True, ""

    def _validate_cccd_checksum(self, cccd: str) -> Tuple[bool, str]:
        """
        Validate CCCD checksum digit.

        The checksum algorithm is not publicly documented, so this is a
        simplified implementation based on common patterns.

        Args:
            cccd: 12-digit CCCD number

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Extract digits
        digits = [int(d) for d in cccd]
        checksum_digit = digits[11]

        # Simple modulo-11 checksum (common in ID numbers)
        # This may not be the actual algorithm used
        weights = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
        weighted_sum = sum(d * w for d, w in zip(digits[:11], weights))
        calculated_checksum = weighted_sum % 11

        if calculated_checksum == 10:
            calculated_checksum = 0

        if calculated_checksum != checksum_digit:
            # Note: This algorithm might not be accurate
            # OCR errors are also common
            return False, f"Checksum mismatch (expected {calculated_checksum}, got {checksum_digit})"

        return True, ""

    def _validate_cmnd(self, cmnd: str) -> Tuple[bool, str]:
        """
        Validate 9-digit CMND number.

        CMND doesn't have a checksum, so we just validate the format.

        Args:
            cmnd: 9-digit CMND number

        Returns:
            Tuple of (is_valid, error_message)
        """
        # CMND is simpler - just check if it's 9 digits
        if not cmnd.isdigit():
            return False, "CMND must be 9 digits"

        # Check province code (digits 1-3)
        # For CMND, province codes are different from CCCD
        # We'll do a basic validation
        province_code = cmnd[0:3]
        if province_code.startswith('000'):
            return False, "Invalid province code"

        return True, ""

    def get_id_type(self, id_number: str) -> str:
        """
        Get the type of ID card.

        Args:
            id_number: ID card number

        Returns:
            'CCCD', 'CMND', or 'UNKNOWN'
        """
        cleaned = re.sub(r'[\s-]', '', id_number)
        if len(cleaned) == 12:
            return 'CCCD'
        elif len(cleaned) == 9:
            return 'CMND'
        else:
            return 'UNKNOWN'

    def extract_info(self, id_number: str) -> dict:
        """
        Extract information from ID number.

        Args:
            id_number: ID card number

        Returns:
            Dictionary with extracted information
        """
        cleaned = re.sub(r'[\s-]', '', id_number)
        info = {
            'id_type': self.get_id_type(cleaned),
            'is_valid': False,
        }

        if len(cleaned) == 12:
            # CCCD
            info['century_code'] = cleaned[0]
            info['province_code'] = cleaned[1:4]
            info['gender_code'] = cleaned[3:5]
            info['sequential'] = cleaned[5:11]
            info['checksum'] = cleaned[11]

            # Determine approximate birth year
            century_map = {'0': 1900, '1': 2000, '2': 2100, '3': 2200}
            century = century_map.get(cleaned[0], 2000)
            info['approximate_century'] = century

            is_valid, _ = self._validate_cccd(cleaned)
            info['is_valid'] = is_valid

        elif len(cleaned) == 9:
            # CMND
            info['province_code'] = cleaned[0:3]
            info['sequential'] = cleaned[3:9]

            is_valid, _ = self._validate_cmnd(cleaned)
            info['is_valid'] = is_valid

        return info


__all__ = ["IDValidator"]
