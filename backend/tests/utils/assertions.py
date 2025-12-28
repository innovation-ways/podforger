"""
Custom assertions for tests.

Provides domain-specific assertion helpers.
"""

from datetime import datetime, timedelta


def assert_recent_timestamp(timestamp: datetime, seconds=5):
    """Assert timestamp is within last N seconds."""
    now = datetime.now()
    diff = (now - timestamp).total_seconds()
    assert 0 <= diff <= seconds, f"Timestamp {timestamp} is not recent (diff: {diff}s)"


def assert_valid_uuid(value: str):
    """Assert value is a valid UUID."""
    import uuid

    try:
        uuid.UUID(value)
    except (ValueError, AttributeError):
        raise AssertionError(f"'{value}' is not a valid UUID")


def assert_valid_url(url: str):
    """Assert value is a valid URL."""
    import re

    # Simple URL validation pattern
    url_pattern = re.compile(
        r"^https?://"  # http:// or https://
        r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"  # domain
        r"localhost|"  # localhost
        r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"  # IP
        r"(?::\d+)?"  # optional port
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE,
    )

    if not url_pattern.match(url):
        raise AssertionError(f"'{url}' is not a valid URL")


def assert_audio_data(data: bytes):
    """Assert data looks like audio (WAV/MP3)."""
    assert len(data) > 0, "Audio data is empty"

    # Check for WAV header
    if data.startswith(b"RIFF"):
        assert b"WAVE" in data[:12], "Invalid WAV header"
    # Check for MP3 header
    elif data.startswith(b"\xff\xfb") or data.startswith(b"ID3"):
        pass  # Valid MP3
    else:
        raise AssertionError("Data does not appear to be valid audio")


def assert_dict_contains(actual: dict, expected: dict):
    """Assert actual dict contains all keys/values from expected dict."""
    for key, expected_value in expected.items():
        assert key in actual, f"Key '{key}' not found in actual dict"
        assert actual[key] == expected_value, (
            f"Value mismatch for key '{key}': expected {expected_value}, got {actual[key]}"
        )


def assert_list_contains_subset(actual: list, expected_subset: list):
    """Assert actual list contains all items from expected subset."""
    for item in expected_subset:
        assert item in actual, f"Item {item} not found in actual list"
