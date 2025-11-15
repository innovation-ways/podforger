"""
Local conftest for TTS provider unit tests.

This provides minimal fixtures for testing TTS providers in isolation,
without requiring full database setup.
"""

import pytest
import sys
from pathlib import Path

# Add backend directory to Python path so we can import app modules
backend_dir = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(backend_dir))
