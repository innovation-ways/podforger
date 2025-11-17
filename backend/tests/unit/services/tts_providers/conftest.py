"""
Pytest configuration for TTS provider tests.

Minimal conftest to avoid loading full app dependencies for unit tests.
"""

import pytest

# No database or app imports needed for TTS provider base class tests
# These are pure unit tests that don't require database or app context
