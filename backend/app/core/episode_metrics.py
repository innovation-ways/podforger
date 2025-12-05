"""
Prometheus metrics for Episode Management API.

Tracks episode operations, API performance, and business metrics.
"""

from prometheus_client import Counter, Gauge, Histogram

# Episode operation counters
episode_list_requests = Counter(
    "episode_list_requests_total",
    "Total episode list requests",
    ["podcast_id"],
)

episode_detail_requests = Counter(
    "episode_detail_requests_total",
    "Total episode detail requests",
    ["episode_id"],
)

episode_generation_requests = Counter(
    "episode_generation_requests_total",
    "Total episode generation requests",
    ["podcast_id"],
)

episode_status_requests = Counter(
    "episode_status_requests_total",
    "Total episode status check requests",
    ["episode_id"],
)

episode_retry_requests = Counter(
    "episode_retry_requests_total",
    "Total episode retry requests",
    ["episode_id"],
)

episode_delete_requests = Counter(
    "episode_delete_requests_total",
    "Total episode delete requests",
    ["episode_id"],
)

episode_download_url_requests = Counter(
    "episode_download_url_requests_total",
    "Total episode audio download URL requests",
    ["episode_id"],
)

# Access control metrics
episode_access_denied = Counter(
    "episode_access_denied_total",
    "Total episode access denied",
    ["operation", "reason"],
)

episode_access_granted = Counter(
    "episode_access_granted_total",
    "Total episode access granted",
    ["operation", "role"],
)

# API performance metrics
episode_api_latency = Histogram(
    "episode_api_latency_seconds",
    "Episode API endpoint latency",
    ["endpoint", "method"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# Business metrics
episodes_by_status = Gauge(
    "episodes_by_status",
    "Number of episodes by status",
    ["podcast_id", "status"],
)

episode_generation_duration = Histogram(
    "episode_generation_duration_seconds",
    "Episode generation duration",
    ["podcast_id"],
    buckets=(60, 300, 600, 1200, 1800, 3600),  # 1min to 1hour
)

episode_cost = Histogram(
    "episode_cost_usd",
    "Episode generation cost in USD",
    ["podcast_id"],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0),
)
