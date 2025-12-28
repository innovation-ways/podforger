"""
Sample unit test to verify infrastructure works without database.
"""

import pytest


def test_simple_unit_test():
    """Simple test that should pass without database."""
    assert 1 + 1 == 2


def test_mock_db_session_fixture(mock_db_session):
    """Test that mock_db_session fixture works."""
    assert mock_db_session is not None
    assert hasattr(mock_db_session, "add")
    assert hasattr(mock_db_session, "commit")


def test_podcast_factory_fixture(podcast_factory):
    """Test that podcast_factory fixture works."""
    podcast = podcast_factory(title="Test Podcast")
    assert podcast["title"] == "Test Podcast"
    assert podcast["podcast_id"] == 1


@pytest.mark.unit
def test_unit_marker_works():
    """Test with unit marker."""
    assert True
