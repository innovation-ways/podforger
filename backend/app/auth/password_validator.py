"""Password strength validation.

Enforces password complexity requirements for security.
"""
import re
from typing import Optional, Tuple


class PasswordValidator:
    """Validates password strength and complexity."""

    MIN_LENGTH = 12
    REQUIRED_PATTERNS = [
        (r'[A-Z]', "uppercase letter"),
        (r'[a-z]', "lowercase letter"),
        (r'[0-9]', "digit"),
        (r'[!@#$%^&*(),.?":{}|<>]', "special character")
    ]

    def validate(self, password: str) -> Tuple[bool, Optional[str]]:
        """
        Validate password strength.

        Args:
            password: Plain text password to validate

        Returns:
            Tuple of (is_valid, error_message)
            - is_valid: True if password meets all requirements
            - error_message: None if valid, error description if invalid
        """
        # Check minimum length
        if len(password) < self.MIN_LENGTH:
            return False, f"Password must be at least {self.MIN_LENGTH} characters long"

        # Check required patterns
        for pattern, description in self.REQUIRED_PATTERNS:
            if not re.search(pattern, password):
                return False, f"Password must contain at least one {description}"

        return True, None
