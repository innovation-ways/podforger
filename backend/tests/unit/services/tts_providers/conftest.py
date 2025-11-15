"""
Pytest configuration for TTS provider tests.

These are pure unit tests that don't require database access.
"""

import pytest

# Override parent conftest to prevent model imports
# These tests are isolated unit tests with mocked dependencies
