"""
Prometheus Metrics for Observability

Provides counters, histograms, and gauges for monitoring episode generation,
article selection, and state transitions.
"""

from prometheus_client import Counter, Gauge, Histogram, Info

# Episode State Transitions
episode_state_transitions = Counter(
    "episode_state_transitions_total",
    "Total number of episode state transitions",
    labelnames=["from_state", "to_state", "podcast_id"],
)

episode_state_transition_failures = Counter(
    "episode_state_transition_failures_total",
    "Total number of failed state transitions",
    labelnames=["from_state", "to_state", "error_type"],
)

# Episode Lifecycle
episodes_created = Counter(
    "episodes_created_total",
    "Total number of episodes created",
    labelnames=["podcast_id"],
)

episodes_completed = Counter(
    "episodes_completed_total",
    "Total number of episodes completed",
    labelnames=["podcast_id"],
)

episodes_failed = Counter(
    "episodes_failed_total",
    "Total number of episodes that failed",
    labelnames=["podcast_id", "failed_state"],
)

episode_generation_duration = Histogram(
    "episode_generation_duration_seconds",
    "Time taken to generate complete episode",
    labelnames=["podcast_id"],
    buckets=(60, 120, 300, 600, 900, 1800, 3600),  # 1min to 1hour
)

# Article Selection
articles_selected = Counter(
    "articles_selected_total",
    "Total number of articles selected for episodes",
    labelnames=["podcast_id"],
)

article_selection_duration = Histogram(
    "article_selection_duration_seconds",
    "Time taken to select articles for episode",
    labelnames=["podcast_id"],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0),
)

article_composite_score = Histogram(
    "article_composite_score",
    "Distribution of article composite scores",
    labelnames=["podcast_id"],
    buckets=(0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
)

article_relevance_score = Histogram(
    "article_relevance_score",
    "Distribution of article relevance scores",
    labelnames=["podcast_id"],
    buckets=(0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
)

article_freshness_score = Histogram(
    "article_freshness_score",
    "Distribution of article freshness scores",
    labelnames=["podcast_id"],
    buckets=(0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
)

article_diversity_score = Histogram(
    "article_diversity_score",
    "Distribution of article diversity scores",
    labelnames=["podcast_id"],
    buckets=(0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
)

# Current State Gauges
episodes_by_state = Gauge(
    "episodes_by_state",
    "Number of episodes in each state",
    labelnames=["state", "podcast_id"],
)

# Application Info
app_info = Info("podforger", "PodForger application information")
app_info.info({"version": "0.1.0", "component": "episode_management"})

# ============================================================================
# AUDIO GENERATION & PROCESSING METRICS (DD-08)
# ============================================================================

# TTS Generation Metrics
tts_generation_total = Counter(
    "tts_generation_total",
    "Total TTS audio generations",
    labelnames=["segment_type", "status"],
)

tts_generation_duration_seconds = Histogram(
    "tts_generation_duration_seconds",
    "TTS generation duration in seconds",
    labelnames=["segment_type"],
    buckets=[5, 10, 30, 60, 120, 300, 600],  # Up to 10 minutes
)

tts_generation_bytes = Histogram(
    "tts_generation_bytes",
    "TTS generated audio size in bytes",
    labelnames=["segment_type"],
    buckets=[100_000, 500_000, 1_000_000, 5_000_000, 10_000_000],  # Up to 10MB
)

tts_retry_total = Counter(
    "tts_retry_total",
    "Total TTS retry attempts",
    labelnames=["reason"],
)

# Audio Processing Metrics
audio_processing_total = Counter(
    "audio_processing_total",
    "Total audio processing operations",
    labelnames=["operation", "status"],
)

audio_processing_duration_seconds = Histogram(
    "audio_processing_duration_seconds",
    "Audio processing duration in seconds",
    labelnames=["operation"],
    buckets=[1, 5, 10, 30, 60, 120, 300],
)

audio_normalization_lufs = Histogram(
    "audio_normalization_lufs",
    "Audio LUFS after normalization",
    buckets=[-20, -18, -16, -14, -12, -10],
)

audio_peak_db = Histogram(
    "audio_peak_db",
    "Audio peak level in dB",
    buckets=[-6, -3, -1, 0],
)

# Audio Concatenation Metrics
concatenation_total = Counter(
    "concatenation_total",
    "Total episode concatenations",
    labelnames=["status"],
)

concatenation_duration_seconds = Histogram(
    "concatenation_duration_seconds",
    "Episode concatenation duration in seconds",
    buckets=[10, 30, 60, 120, 300],
)

concatenation_segments_count = Histogram(
    "concatenation_segments_count",
    "Number of segments concatenated per episode",
    buckets=[2, 5, 10, 15, 20],
)

concatenation_final_size_bytes = Histogram(
    "concatenation_final_size_bytes",
    "Final episode audio size in bytes",
    buckets=[10_000_000, 50_000_000, 100_000_000, 200_000_000],  # Up to 200MB
)

# Storage Metrics
storage_upload_total = Counter(
    "storage_upload_total",
    "Total S3 uploads",
    labelnames=["status"],
)

storage_upload_duration_seconds = Histogram(
    "storage_upload_duration_seconds",
    "S3 upload duration in seconds",
    buckets=[0.1, 0.5, 1, 5, 10, 30],
)

storage_download_total = Counter(
    "storage_download_total",
    "Total S3 downloads",
    labelnames=["status"],
)

storage_download_duration_seconds = Histogram(
    "storage_download_duration_seconds",
    "S3 download duration in seconds",
    buckets=[0.1, 0.5, 1, 5, 10, 30],
)

# Episode Pipeline Metrics
episode_audio_pipeline_total = Counter(
    "episode_audio_pipeline_total",
    "Total episode audio pipelines executed",
    labelnames=["status"],
)

episode_audio_pipeline_duration_seconds = Histogram(
    "episode_audio_pipeline_duration_seconds",
    "Full episode audio pipeline duration in seconds",
    buckets=[300, 600, 900, 1200, 1800, 2400],  # Up to 40 minutes
)

# Active Processing Gauges
active_tts_requests = Gauge(
    "active_tts_requests",
    "Number of active TTS requests",
)

active_processing_jobs = Gauge(
    "active_processing_jobs",
    "Number of active audio processing jobs",
)

active_concatenation_jobs = Gauge(
    "active_concatenation_jobs",
    "Number of active concatenation jobs",
)

# Queue Metrics
audio_task_queue_size = Gauge(
    "audio_task_queue_size",
    "Number of queued audio tasks",
    labelnames=["task_type"],
)

audio_task_queue_age_seconds = Histogram(
    "audio_task_queue_age_seconds",
    "Age of oldest task in queue",
    labelnames=["task_type"],
    buckets=[10, 30, 60, 300, 600, 1800],
)

# ============================================================================
# RSS SOURCE & CASTER MANAGEMENT METRICS (DD-09)
# ============================================================================

# RSS Source Operations
rss_source_operations_total = Counter(
    "rss_source_operations_total",
    "Total RSS source operations",
    labelnames=["operation", "status"],  # operation: create, update, delete, list, fetch
)

rss_source_fetch_triggered_total = Counter(
    "rss_source_fetch_triggered_total",
    "Total manual RSS feed fetch operations triggered",
    labelnames=["status"],
)

rss_sources_active = Gauge(
    "rss_sources_active",
    "Number of active RSS sources",
)

# Caster Operations
caster_operations_total = Counter(
    "caster_operations_total",
    "Total caster operations",
    labelnames=["operation", "status"],  # operation: create, update, delete, list
)

casters_by_role = Gauge(
    "casters_by_role",
    "Number of casters by role",
    labelnames=["role"],  # role: host, guest
)

casters_by_language = Gauge(
    "casters_by_language",
    "Number of casters by language",
    labelnames=["language_code"],
)

# Voice File Operations
voice_file_uploads_total = Counter(
    "voice_file_uploads_total",
    "Total voice file uploads",
    labelnames=["status"],  # status: success, failure
)

voice_file_upload_duration_seconds = Histogram(
    "voice_file_upload_duration_seconds",
    "Voice file upload duration in seconds",
    buckets=[0.5, 1, 2, 5, 10, 30],
)

voice_file_size_bytes = Histogram(
    "voice_file_size_bytes",
    "Voice file size in bytes",
    buckets=[100_000, 500_000, 1_000_000, 5_000_000, 10_000_000],  # Up to 10MB
)

voice_file_deletes_total = Counter(
    "voice_file_deletes_total",
    "Total voice file deletions",
    labelnames=["status"],
)

# ============================================================================
# LLM CONFIGURATION MANAGEMENT METRICS (DD-10)
# ============================================================================

# LLM Configuration Operations
llm_config_operations_total = Counter(
    "llm_config_operations_total",
    "Total LLM configuration operations",
    labelnames=["operation", "status"],  # operation: create, update, delete, list, get
)

llm_configs_active = Gauge(
    "llm_configs_active",
    "Number of active LLM configurations",
    labelnames=["provider_name", "usage_context"],
)

llm_config_api_duration_seconds = Histogram(
    "llm_config_api_duration_seconds",
    "LLM config API response time",
    labelnames=["endpoint", "method"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

# ============================================================================
# PODCAST MANAGEMENT METRICS (DD-11)
# ============================================================================

# Podcast Operations
podcast_operations_total = Counter(
    "podcast_operations_total",
    "Total podcast operations",
    labelnames=["operation", "status"],  # operation: create, update, delete, list, get
)

podcasts_active = Gauge(
    "podcasts_active",
    "Number of active podcasts",
)

podcasts_by_language = Gauge(
    "podcasts_by_language",
    "Number of podcasts by language",
    labelnames=["language_code"],
)

podcast_collaborators_total = Counter(
    "podcast_collaborators_total",
    "Total podcast collaborator additions",
    labelnames=["role"],  # role: owner, editor, viewer
)

podcast_api_duration_seconds = Histogram(
    "podcast_api_duration_seconds",
    "Podcast API response time",
    labelnames=["endpoint", "method"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

# ============================================================================
# DD-17 API ENHANCEMENTS METRICS
# ============================================================================

# Public Podcast Discovery Metrics
public_podcast_list_requests_total = Counter(
    "public_podcast_list_requests_total",
    "Total public podcast list requests",
    labelnames=["status"],
)

public_podcast_search_requests_total = Counter(
    "public_podcast_search_requests_total",
    "Total public podcast search requests",
    labelnames=["status"],
)

public_podcast_detail_requests_total = Counter(
    "public_podcast_detail_requests_total",
    "Total public podcast detail requests",
    labelnames=["status"],
)

public_podcast_list_duration_seconds = Histogram(
    "public_podcast_list_duration_seconds",
    "Public podcast list request duration",
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

# User Podcast Management Metrics
user_podcast_operations_total = Counter(
    "user_podcast_operations_total",
    "Total user podcast operations",
    labelnames=[
        "operation",
        "status",
    ],  # operation: list, get, update_details, update_settings, archive, restore
)

user_podcast_list_duration_seconds = Histogram(
    "user_podcast_list_duration_seconds",
    "User podcast list request duration",
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

user_dashboard_requests_total = Counter(
    "user_dashboard_requests_total",
    "Total user dashboard requests",
    labelnames=["status"],
)

user_dashboard_duration_seconds = Histogram(
    "user_dashboard_duration_seconds",
    "User dashboard request duration",
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

# Caster Reference Browsing Metrics
caster_reference_list_requests_total = Counter(
    "caster_reference_list_requests_total",
    "Total caster reference list requests",
    labelnames=["status"],
)

caster_reference_search_requests_total = Counter(
    "caster_reference_search_requests_total",
    "Total caster reference search requests",
    labelnames=["status"],
)

caster_reference_detail_requests_total = Counter(
    "caster_reference_detail_requests_total",
    "Total caster reference detail requests",
    labelnames=["status"],
)

caster_reference_statistics_requests_total = Counter(
    "caster_reference_statistics_requests_total",
    "Total caster statistics requests",
    labelnames=["status"],
)

caster_reference_api_duration_seconds = Histogram(
    "caster_reference_api_duration_seconds",
    "Caster reference API response time",
    labelnames=["endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

# User Profile Management Metrics
user_profile_operations_total = Counter(
    "user_profile_operations_total",
    "Total user profile operations",
    labelnames=[
        "operation",
        "status",
    ],  # operation: get_profile, update_profile, get_activity, get_preferences, update_preferences
)

user_profile_update_fields_total = Counter(
    "user_profile_update_fields_total",
    "Total user profile field updates",
    labelnames=["field"],  # field: email, full_name
)

user_profile_api_duration_seconds = Histogram(
    "user_profile_api_duration_seconds",
    "User profile API response time",
    labelnames=["endpoint", "method"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
)

# ============================================================================
# DD-F005 AUDIT & SECURITY METRICS
# ============================================================================

# Audit Log Operations
audit_log_operations_total = Counter(
    "audit_log_operations_total",
    "Total audit log operations",
    labelnames=["operation", "status"],  # operation: list, get, export
)

audit_log_filter_usage_total = Counter(
    "audit_log_filter_usage_total",
    "Filter usage patterns in audit log queries",
    labelnames=[
        "filter_type"
    ],  # filter_type: user_id, action_type, resource_type, resource_id, date_range, search
)

audit_log_api_duration_seconds = Histogram(
    "audit_log_api_duration_seconds",
    "Audit log API response time",
    labelnames=["endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0],
)

audit_log_export_total = Counter(
    "audit_log_export_total",
    "Total audit log export operations",
    labelnames=["format", "status"],  # format: csv, json
)

audit_log_export_records_total = Counter(
    "audit_log_export_records_total",
    "Total records exported from audit logs",
    labelnames=["format"],
)

# Security Event Operations
security_event_operations_total = Counter(
    "security_event_operations_total",
    "Total security event operations",
    labelnames=["operation", "status"],  # operation: list, get, resolve
)

security_events_by_severity = Gauge(
    "security_events_by_severity",
    "Number of security events by severity level",
    labelnames=["severity"],  # severity: low, medium, high, critical
)

security_events_unresolved_total = Gauge(
    "security_events_unresolved_total",
    "Total number of unresolved security events",
)

security_event_resolution_duration_seconds = Histogram(
    "security_event_resolution_duration_seconds",
    "Time from security event detection to resolution",
    buckets=[60, 300, 600, 1800, 3600, 7200, 86400],  # 1min to 1day
)

security_event_api_duration_seconds = Histogram(
    "security_event_api_duration_seconds",
    "Security event API response time",
    labelnames=["endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0],
)

# ADMIN DASHBOARD METRICS (DD-F005)
# ============================================================================

# Admin Dashboard Request Metrics
admin_dashboard_requests_total = Counter(
    "admin_dashboard_requests_total",
    "Total requests to admin dashboard endpoints",
    labelnames=["endpoint", "method", "status_code"],
)

admin_dashboard_latency_seconds = Histogram(
    "admin_dashboard_latency_seconds",
    "Admin dashboard endpoint latency in seconds",
    labelnames=["endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0],
)

# Admin Quick Actions
admin_actions_total = Counter(
    "admin_actions_total",
    "Total admin quick actions executed",
    labelnames=["action_type", "success"],
)
