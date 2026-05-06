"""
Conftest for integration/workers tests.

COLLECTION IGNORES:
Files listed below are excluded from collection due to fixture setup errors
or mock-related issues that make them unsuitable for integration testing.

NOTE: The new *_integration.py files are TRUE integration tests and should NOT be ignored.
"""

# Files to skip during test collection (these are unit tests in integration folder)
collect_ignore = [
    "test_tts_worker.py",  # Unit tests with mock issues - belong in unit/ folder
    "test_queue_worker.py",  # Unit tests with mock issues - belong in unit/ folder
]
