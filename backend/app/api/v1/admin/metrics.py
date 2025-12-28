"""
Prometheus metrics for admin API endpoints.

Tracks episode CRUD operations, state transitions, and performance metrics.
"""

from prometheus_client import REGISTRY, Counter, Histogram


def _get_or_create_counter(name: str, description: str, labelnames: list[str]) -> Counter:
    """Get existing counter or create new one if it doesn't exist."""
    try:
        existing = REGISTRY._names_to_collectors[name]
        # Check if label names match
        if hasattr(existing, "_labelnames") and existing._labelnames == tuple(labelnames):
            return existing
        # Label mismatch - unregister and recreate
        REGISTRY.unregister(existing)
        return Counter(name, description, labelnames)
    except KeyError:
        return Counter(name, description, labelnames)


def _get_or_create_histogram(name: str, description: str, labelnames: list[str], buckets: list[float]) -> Histogram:
    """Get existing histogram or create new one if it doesn't exist."""
    try:
        existing = REGISTRY._names_to_collectors[name]
        # Check if label names match
        if hasattr(existing, "_labelnames") and existing._labelnames == tuple(labelnames):
            return existing
        # Label mismatch - unregister and recreate
        REGISTRY.unregister(existing)
        return Histogram(name, description, labelnames, buckets=buckets)
    except KeyError:
        return Histogram(name, description, labelnames, buckets=buckets)


# Episode operation counters
episodes_created_total = _get_or_create_counter(
    "episodes_created_total", "Total number of episodes created", ["podcast_id", "status"]
)

episodes_deleted_total = _get_or_create_counter(
    "episodes_deleted_total", "Total number of episodes deleted", ["podcast_id"]
)

episodes_updated_total = _get_or_create_counter(
    "episodes_updated_total", "Total number of episodes updated", ["podcast_id"]
)

# State transition tracking
episode_state_transitions_total = _get_or_create_counter(
    "episode_state_transitions_total",
    "Total number of episode state transitions",
    ["from_state", "to_state", "success"],
)

# Retry operations
episode_retries_total = _get_or_create_counter(
    "episode_retries_total", "Total number of episode retry attempts", ["podcast_id", "success"]
)

# Bulk operations
episode_bulk_operations_total = _get_or_create_counter(
    "episode_bulk_operations_total",
    "Total number of bulk operations",
    ["operation_type", "success"],
)

# Operation duration histograms
episode_operations_duration_seconds = _get_or_create_histogram(
    "episode_operations_duration_seconds",
    "Duration of episode operations in seconds",
    ["operation", "status"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0],
)

# List/query operations
episode_list_operations_total = _get_or_create_counter(
    "episode_list_operations_total", "Total number of episode list operations", ["has_filters"]
)

episode_list_duration_seconds = _get_or_create_histogram(
    "episode_list_duration_seconds",
    "Duration of episode list operations in seconds",
    [],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0],
)
