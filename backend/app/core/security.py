"""
Security utilities for PodForger.

Provides validation and sanitization functions for:
- Audio filenames and paths (FFmpeg input protection)
- Path traversal prevention
- Shell metacharacter detection
"""

import os
import re
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)

# Valid audio extensions for processing
VALID_AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".webm"}

# Pattern for safe filename characters (alphanumeric, underscore, hyphen, period, forward slash)
SAFE_FILENAME_PATTERN = re.compile(r"^[a-zA-Z0-9_\-\./]+$")

# Dangerous patterns to detect and reject
DANGEROUS_PATTERNS = [
    (r"\.\.", "path traversal (..)"),
    (r"\x00", "null byte"),
    (r"[`]", "backtick"),
    (r"[|]", "pipe"),
    (r"[;]", "semicolon"),
    (r"[$]", "dollar sign"),
    (r"[&]", "ampersand"),
    (r"[<>]", "redirect operators"),
    (r"[\n\r]", "newline characters"),
    (r"['\"]", "quote characters"),
]

# Maximum filename length
MAX_FILENAME_LENGTH = 255


def validate_audio_filename(filename: str) -> tuple[bool, str]:
    """
    Validate filename for safe audio processing with FFmpeg.

    Checks for:
    - Empty or excessively long filenames
    - Path traversal attempts (..)
    - Shell metacharacters that could cause issues
    - Valid audio file extension
    - Only safe characters (alphanumeric, underscore, hyphen, period, slash)

    Args:
        filename: The filename or path to validate

    Returns:
        Tuple of (is_valid, error_message).
        If valid, error_message is empty string.

    Example:
        >>> validate_audio_filename("episode_001.mp3")
        (True, "")
        >>> validate_audio_filename("../../../etc/passwd.mp3")
        (False, "Filename contains forbidden pattern: path traversal (..)")
    """
    if not filename:
        return False, "Filename cannot be empty"

    if len(filename) > MAX_FILENAME_LENGTH:
        return False, f"Filename exceeds maximum length of {MAX_FILENAME_LENGTH} characters"

    # Check for dangerous patterns
    for pattern, description in DANGEROUS_PATTERNS:
        if re.search(pattern, filename):
            logger.warning(
                "dangerous_filename_pattern_detected",
                filename=filename[:50],  # Truncate for logging safety
                pattern_type=description,
            )
            return False, f"Filename contains forbidden pattern: {description}"

    # Check that filename matches safe pattern
    if not SAFE_FILENAME_PATTERN.match(filename):
        # Find the offending character for better error messages
        for i, char in enumerate(filename):
            if not re.match(r"[a-zA-Z0-9_\-\./]", char):
                logger.warning(
                    "unsafe_filename_character",
                    filename=filename[:50],
                    position=i,
                    char_code=ord(char),
                )
                return False, f"Filename contains unsafe character at position {i}"
        return False, "Filename contains invalid characters"

    # Check extension for audio files
    ext = Path(filename).suffix.lower()
    if ext and ext not in VALID_AUDIO_EXTENSIONS:
        return (
            False,
            f"Invalid audio extension: {ext}. Allowed: {', '.join(sorted(VALID_AUDIO_EXTENSIONS))}",
        )

    return True, ""


def validate_audio_uri(uri: str) -> tuple[bool, str]:
    """
    Validate a URI for safe audio processing.

    Handles file://, s3://, http://, https:// schemes.
    Extracts the path component and validates it.

    Args:
        uri: The URI to validate (e.g., file:///output/audio.mp3)

    Returns:
        Tuple of (is_valid, error_message)

    Example:
        >>> validate_audio_uri("file:///output/episode_001.mp3")
        (True, "")
        >>> validate_audio_uri("file://../../../etc/passwd.mp3")
        (False, "Filename contains forbidden pattern: path traversal (..)")
    """
    if not uri:
        return False, "URI cannot be empty"

    # Extract path from URI
    if uri.startswith("file://"):
        path = uri[7:]  # Remove file://
    elif uri.startswith("s3://"):
        # For S3 URIs, extract the key part after bucket
        parts = uri[5:].split("/", 1)
        path = parts[1] if len(parts) > 1 else ""
    elif uri.startswith(("http://", "https://")):
        # For HTTP URLs, we're more restrictive - these should be pre-validated
        # Just do basic dangerous pattern checks
        for pattern, description in DANGEROUS_PATTERNS:
            if re.search(pattern, uri):
                return False, f"URI contains forbidden pattern: {description}"
        return True, ""
    else:
        # Raw path
        path = uri

    return validate_audio_filename(path)


def sanitize_audio_filename(filename: str) -> str:
    """
    Sanitize filename by removing or replacing unsafe characters.

    This is a fallback for when you need to make a filename safe rather than
    rejecting it outright. Use validate_audio_filename() for strict validation.

    Args:
        filename: The filename to sanitize

    Returns:
        Sanitized filename with unsafe characters replaced

    Example:
        >>> sanitize_audio_filename("file;rm -rf /.mp3")
        "file_rm_-rf_.mp3"
        >>> sanitize_audio_filename("../../../etc/passwd.mp3")
        "etc/passwd.mp3"
    """
    if not filename:
        return "unnamed_audio"

    # Remove path traversal attempts
    sanitized = filename.replace("..", "")

    # Remove null bytes
    sanitized = sanitized.replace("\x00", "")

    # Replace dangerous characters with underscores
    sanitized = re.sub(r"[`|;&$<>\n\r'\"]", "_", sanitized)

    # Replace any remaining non-safe characters
    sanitized = re.sub(r"[^a-zA-Z0-9_\-\./]", "_", sanitized)

    # Collapse multiple underscores
    sanitized = re.sub(r"_+", "_", sanitized)

    # Remove leading/trailing underscores from path components
    parts = sanitized.split("/")
    parts = [p.strip("_") for p in parts]
    sanitized = "/".join(p for p in parts if p)

    # Ensure filename isn't empty after sanitization
    if not sanitized:
        return "unnamed_audio"

    return sanitized


def is_safe_audio_path(base_dir: str, filepath: str) -> bool:
    """
    Ensure filepath doesn't escape base_dir via path traversal.

    Uses os.path.realpath to resolve any symlinks and relative paths,
    then verifies the resolved path stays within the base directory.

    Args:
        base_dir: The base directory that should contain the file
        filepath: The filepath to validate (can be relative or absolute)

    Returns:
        True if the resolved filepath is within base_dir, False otherwise

    Example:
        >>> is_safe_audio_path("/output", "/output/podcasts/ep1.mp3")
        True
        >>> is_safe_audio_path("/output", "/output/../etc/passwd")
        False
    """
    try:
        # Resolve to absolute paths
        real_base = os.path.realpath(base_dir)
        real_path = os.path.realpath(os.path.join(base_dir, filepath))

        # Check if path is within base directory
        # Must start with base + separator, or be exactly base
        return real_path.startswith(real_base + os.sep) or real_path == real_base

    except (ValueError, OSError) as e:
        logger.warning(
            "path_validation_error",
            base_dir=base_dir,
            filepath=filepath[:50] if filepath else "",
            error=str(e),
        )
        return False


def validate_ffmpeg_input_files(
    input_files: list[str], base_dir: str | None = None
) -> tuple[bool, str]:
    """
    Validate a list of input files for FFmpeg processing.

    Performs comprehensive validation on all files:
    - Filename safety checks
    - Path traversal prevention (if base_dir provided)
    - Audio extension validation

    Args:
        input_files: List of file paths or URIs to validate
        base_dir: Optional base directory for path traversal checks

    Returns:
        Tuple of (all_valid, first_error_message)

    Example:
        >>> validate_ffmpeg_input_files(["ep1.mp3", "ep2.mp3"])
        (True, "")
        >>> validate_ffmpeg_input_files(["../../../etc/passwd.mp3"])
        (False, "File 0: Filename contains forbidden pattern: path traversal (..)")
    """
    for i, filepath in enumerate(input_files):
        # Check if it's a URI
        if filepath.startswith(("file://", "s3://", "http://", "https://")):
            is_valid, error = validate_audio_uri(filepath)
        else:
            is_valid, error = validate_audio_filename(filepath)

        if not is_valid:
            return False, f"File {i}: {error}"

        # If base_dir provided, check for path traversal
        if base_dir and not filepath.startswith(("s3://", "http://", "https://")):
            # Extract path from file:// URI if present
            path_to_check = filepath[7:] if filepath.startswith("file://") else filepath

            if not is_safe_audio_path(base_dir, path_to_check):
                return False, f"File {i}: Path traversal detected - file escapes base directory"

    return True, ""
