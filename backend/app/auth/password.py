"""Password hashing and verification.

Uses Argon2 (recommended) for secure password hashing with salt.
Supports Bcrypt for backward compatibility with existing users.

Migration from passlib to pwdlib (2025-12):
pwdlib is the modern password hashing library used by fastapi-users 13.x.
It provides better compatibility with Python 3.13+ and bcrypt 4.x.
"""

from typing import cast

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

# Password hash context with Argon2 (primary) and Bcrypt (legacy support)
# Argon2 is the recommended algorithm for new passwords
# Bcrypt hashes from existing users will continue to work
password_hash = PasswordHash(
    (
        Argon2Hasher(),
        BcryptHasher(),
    )
)


def hash_password(password: str) -> str:
    """
    Hash a password using Argon2 (recommended algorithm).

    Args:
        password: Plain text password

    Returns:
        Argon2 hashed password string

    Example:
        >>> hashed = hash_password("MySecurePass123!")
        >>> hashed.startswith("$argon2")
        True
    """
    return cast(str, password_hash.hash(password))


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against its hash.

    Supports both Argon2 and Bcrypt hashes for backward compatibility.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Argon2 or Bcrypt hashed password

    Returns:
        True if password matches hash, False otherwise

    Example:
        >>> hashed = hash_password("MyPass123!")
        >>> verify_password("MyPass123!", hashed)
        True
        >>> verify_password("WrongPass", hashed)
        False
    """
    return cast(bool, password_hash.verify(plain_password, hashed_password))
