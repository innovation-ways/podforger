"""Password hashing and verification.

Uses bcrypt for secure password hashing with salt.
"""
from passlib.context import CryptContext

# Bcrypt context with cost factor 12 (OWASP recommended minimum)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Bcrypt hashed password string

    Example:
        >>> hashed = hash_password("MySecurePass123!")
        >>> hashed.startswith("$2b$")
        True
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Bcrypt hashed password

    Returns:
        True if password matches hash, False otherwise

    Example:
        >>> hashed = hash_password("MyPass123!")
        >>> verify_password("MyPass123!", hashed)
        True
        >>> verify_password("WrongPass", hashed)
        False
    """
    return pwd_context.verify(plain_password, hashed_password)
