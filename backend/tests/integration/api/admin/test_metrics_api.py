"""
Integration tests for Admin Metrics module.

Tests cover:
- Metric definitions and registry
- Counter metrics
- Histogram metrics
- Metric helper functions

Tests follow TDD principles to ensure metrics are properly defined.
"""
import pytest
from prometheus_client import REGISTRY


@pytest.mark.asyncio
class TestMetricDefinitions:
    """Tests for Prometheus metric definitions."""

    def test_episodes_created_total_metric_exists(self):
        """Should have episodes_created_total counter metric."""
        from app.api.v1.admin.metrics import episodes_created_total

        assert episodes_created_total is not None
        assert episodes_created_total._name == "episodes_created"  # Prometheus strips _total suffix
        assert "podcast_id" in episodes_created_total._labelnames
        assert "status" in episodes_created_total._labelnames

    def test_episodes_deleted_total_metric_exists(self):
        """Should have episodes_deleted_total counter metric."""
        from app.api.v1.admin.metrics import episodes_deleted_total

        assert episodes_deleted_total is not None
        assert episodes_deleted_total._name == "episodes_deleted"  # Prometheus strips _total suffix

    def test_episodes_updated_total_metric_exists(self):
        """Should have episodes_updated_total counter metric."""
        from app.api.v1.admin.metrics import episodes_updated_total

        assert episodes_updated_total is not None
        assert episodes_updated_total._name == "episodes_updated"  # Prometheus strips _total suffix

    def test_episode_state_transitions_total_metric_exists(self):
        """Should have episode_state_transitions_total counter metric."""
        from app.api.v1.admin.metrics import episode_state_transitions_total

        assert episode_state_transitions_total is not None
        assert "from_state" in episode_state_transitions_total._labelnames
        assert "to_state" in episode_state_transitions_total._labelnames

    def test_episode_retries_total_metric_exists(self):
        """Should have episode_retries_total counter metric."""
        from app.api.v1.admin.metrics import episode_retries_total

        assert episode_retries_total is not None

    def test_episode_bulk_operations_total_metric_exists(self):
        """Should have episode_bulk_operations_total counter metric."""
        from app.api.v1.admin.metrics import episode_bulk_operations_total

        assert episode_bulk_operations_total is not None
        assert "operation_type" in episode_bulk_operations_total._labelnames


@pytest.mark.asyncio
class TestHistogramMetrics:
    """Tests for Histogram metrics."""

    def test_episode_operations_duration_seconds_metric_exists(self):
        """Should have episode_operations_duration_seconds histogram metric."""
        from app.api.v1.admin.metrics import episode_operations_duration_seconds

        assert episode_operations_duration_seconds is not None
        assert episode_operations_duration_seconds._name == "episode_operations_duration_seconds"
        assert "operation" in episode_operations_duration_seconds._labelnames

    def test_episode_list_duration_seconds_metric_exists(self):
        """Should have episode_list_duration_seconds histogram metric."""
        from app.api.v1.admin.metrics import episode_list_duration_seconds

        assert episode_list_duration_seconds is not None


@pytest.mark.asyncio
class TestHelperFunctions:
    """Tests for metric helper functions."""

    def test_get_or_create_counter_creates_new(self):
        """Should create new counter if it doesn't exist."""
        from app.api.v1.admin.metrics import _get_or_create_counter

        counter = _get_or_create_counter(
            "test_counter_new",
            "Test counter description",
            ["label1"]
        )

        assert counter is not None
        assert counter._name == "test_counter_new"

    def test_get_or_create_counter_returns_existing(self):
        """Should return existing counter if already created."""
        from app.api.v1.admin.metrics import _get_or_create_counter

        # Create first time
        counter1 = _get_or_create_counter(
            "test_counter_existing",
            "Test counter description",
            ["label1"]
        )

        # Get second time (should return same instance)
        counter2 = _get_or_create_counter(
            "test_counter_existing",
            "Test counter description",
            ["label1"]
        )

        assert counter1 is counter2

    def test_get_or_create_histogram_creates_new(self):
        """Should create new histogram if it doesn't exist."""
        from app.api.v1.admin.metrics import _get_or_create_histogram

        histogram = _get_or_create_histogram(
            "test_histogram_new",
            "Test histogram description",
            ["label1"],
            buckets=[0.1, 0.5, 1.0]
        )

        assert histogram is not None
        assert histogram._name == "test_histogram_new"
