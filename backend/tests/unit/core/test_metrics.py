"""Unit tests for core/metrics.py - Prometheus metrics for observability.

Tests that all Prometheus metrics are correctly defined with proper
types, labels, and configurations.

Note: Due to Prometheus metric registration, we cannot re-import these
modules without causing conflicts. Tests verify metrics exist and have
correct types through careful import handling.
"""

import pytest
from prometheus_client import Counter, Histogram, Gauge, Info, REGISTRY


@pytest.fixture(scope="module")
def metrics_module():
    """Import metrics module once per test module."""
    from app.core import metrics

    return metrics


class TestEpisodeStateMetrics:
    """Tests for episode state transition metrics."""

    def test_episode_state_transitions_exists(self, metrics_module):
        """Test episode_state_transitions counter exists."""
        assert isinstance(metrics_module.episode_state_transitions, Counter)

    def test_episode_state_transitions_labels(self, metrics_module):
        """Test episode_state_transitions has correct labels."""
        assert "from_state" in metrics_module.episode_state_transitions._labelnames
        assert "to_state" in metrics_module.episode_state_transitions._labelnames
        assert "podcast_id" in metrics_module.episode_state_transitions._labelnames

    def test_episode_state_transition_failures_exists(self, metrics_module):
        """Test episode_state_transition_failures counter exists."""
        assert isinstance(metrics_module.episode_state_transition_failures, Counter)

    def test_episode_state_transition_failures_labels(self, metrics_module):
        """Test episode_state_transition_failures has correct labels."""
        assert "from_state" in metrics_module.episode_state_transition_failures._labelnames
        assert "to_state" in metrics_module.episode_state_transition_failures._labelnames
        assert "error_type" in metrics_module.episode_state_transition_failures._labelnames


class TestEpisodeLifecycleMetrics:
    """Tests for episode lifecycle metrics."""

    def test_episodes_created_exists(self, metrics_module):
        """Test episodes_created counter exists."""
        assert isinstance(metrics_module.episodes_created, Counter)

    def test_episodes_created_labels(self, metrics_module):
        """Test episodes_created has podcast_id label."""
        assert "podcast_id" in metrics_module.episodes_created._labelnames

    def test_episodes_completed_exists(self, metrics_module):
        """Test episodes_completed counter exists."""
        assert isinstance(metrics_module.episodes_completed, Counter)

    def test_episodes_failed_exists(self, metrics_module):
        """Test episodes_failed counter exists."""
        assert isinstance(metrics_module.episodes_failed, Counter)

    def test_episodes_failed_labels(self, metrics_module):
        """Test episodes_failed has correct labels."""
        assert "podcast_id" in metrics_module.episodes_failed._labelnames
        assert "failed_state" in metrics_module.episodes_failed._labelnames

    def test_episode_generation_duration_exists(self, metrics_module):
        """Test episode_generation_duration histogram exists."""
        assert isinstance(metrics_module.episode_generation_duration, Histogram)


class TestArticleSelectionMetrics:
    """Tests for article selection metrics."""

    def test_articles_selected_exists(self, metrics_module):
        """Test articles_selected counter exists."""
        assert isinstance(metrics_module.articles_selected, Counter)

    def test_article_selection_duration_exists(self, metrics_module):
        """Test article_selection_duration histogram exists."""
        assert isinstance(metrics_module.article_selection_duration, Histogram)

    def test_article_composite_score_exists(self, metrics_module):
        """Test article_composite_score histogram exists."""
        assert isinstance(metrics_module.article_composite_score, Histogram)

    def test_article_relevance_score_exists(self, metrics_module):
        """Test article_relevance_score histogram exists."""
        assert isinstance(metrics_module.article_relevance_score, Histogram)

    def test_article_freshness_score_exists(self, metrics_module):
        """Test article_freshness_score histogram exists."""
        assert isinstance(metrics_module.article_freshness_score, Histogram)

    def test_article_diversity_score_exists(self, metrics_module):
        """Test article_diversity_score histogram exists."""
        assert isinstance(metrics_module.article_diversity_score, Histogram)


class TestStateGauges:
    """Tests for state gauges."""

    def test_episodes_by_state_exists(self, metrics_module):
        """Test episodes_by_state gauge exists."""
        assert isinstance(metrics_module.episodes_by_state, Gauge)

    def test_episodes_by_state_labels(self, metrics_module):
        """Test episodes_by_state has correct labels."""
        assert "state" in metrics_module.episodes_by_state._labelnames
        assert "podcast_id" in metrics_module.episodes_by_state._labelnames


class TestApplicationInfo:
    """Tests for application info metric."""

    def test_app_info_exists(self, metrics_module):
        """Test app_info metric exists."""
        assert isinstance(metrics_module.app_info, Info)


class TestTTSGenerationMetrics:
    """Tests for TTS generation metrics (DD-08)."""

    def test_tts_generation_total_exists(self, metrics_module):
        """Test tts_generation_total counter exists."""
        assert isinstance(metrics_module.tts_generation_total, Counter)

    def test_tts_generation_total_labels(self, metrics_module):
        """Test tts_generation_total has correct labels."""
        assert "segment_type" in metrics_module.tts_generation_total._labelnames
        assert "status" in metrics_module.tts_generation_total._labelnames

    def test_tts_generation_duration_exists(self, metrics_module):
        """Test tts_generation_duration_seconds histogram exists."""
        assert isinstance(metrics_module.tts_generation_duration_seconds, Histogram)

    def test_tts_generation_bytes_exists(self, metrics_module):
        """Test tts_generation_bytes histogram exists."""
        assert isinstance(metrics_module.tts_generation_bytes, Histogram)

    def test_tts_retry_total_exists(self, metrics_module):
        """Test tts_retry_total counter exists."""
        assert isinstance(metrics_module.tts_retry_total, Counter)


class TestAudioProcessingMetrics:
    """Tests for audio processing metrics (DD-08)."""

    def test_audio_processing_total_exists(self, metrics_module):
        """Test audio_processing_total counter exists."""
        assert isinstance(metrics_module.audio_processing_total, Counter)

    def test_audio_processing_duration_exists(self, metrics_module):
        """Test audio_processing_duration_seconds histogram exists."""
        assert isinstance(metrics_module.audio_processing_duration_seconds, Histogram)

    def test_audio_normalization_lufs_exists(self, metrics_module):
        """Test audio_normalization_lufs histogram exists."""
        assert isinstance(metrics_module.audio_normalization_lufs, Histogram)

    def test_audio_peak_db_exists(self, metrics_module):
        """Test audio_peak_db histogram exists."""
        assert isinstance(metrics_module.audio_peak_db, Histogram)


class TestConcatenationMetrics:
    """Tests for audio concatenation metrics (DD-08)."""

    def test_concatenation_total_exists(self, metrics_module):
        """Test concatenation_total counter exists."""
        assert isinstance(metrics_module.concatenation_total, Counter)

    def test_concatenation_duration_exists(self, metrics_module):
        """Test concatenation_duration_seconds histogram exists."""
        assert isinstance(metrics_module.concatenation_duration_seconds, Histogram)

    def test_concatenation_segments_count_exists(self, metrics_module):
        """Test concatenation_segments_count histogram exists."""
        assert isinstance(metrics_module.concatenation_segments_count, Histogram)

    def test_concatenation_final_size_exists(self, metrics_module):
        """Test concatenation_final_size_bytes histogram exists."""
        assert isinstance(metrics_module.concatenation_final_size_bytes, Histogram)


class TestStorageMetrics:
    """Tests for storage metrics (DD-08)."""

    def test_storage_upload_total_exists(self, metrics_module):
        """Test storage_upload_total counter exists."""
        assert isinstance(metrics_module.storage_upload_total, Counter)

    def test_storage_upload_duration_exists(self, metrics_module):
        """Test storage_upload_duration_seconds histogram exists."""
        assert isinstance(metrics_module.storage_upload_duration_seconds, Histogram)

    def test_storage_download_total_exists(self, metrics_module):
        """Test storage_download_total counter exists."""
        assert isinstance(metrics_module.storage_download_total, Counter)

    def test_storage_download_duration_exists(self, metrics_module):
        """Test storage_download_duration_seconds histogram exists."""
        assert isinstance(metrics_module.storage_download_duration_seconds, Histogram)


class TestPipelineMetrics:
    """Tests for episode audio pipeline metrics (DD-08)."""

    def test_episode_audio_pipeline_total_exists(self, metrics_module):
        """Test episode_audio_pipeline_total counter exists."""
        assert isinstance(metrics_module.episode_audio_pipeline_total, Counter)

    def test_episode_audio_pipeline_duration_exists(self, metrics_module):
        """Test episode_audio_pipeline_duration_seconds histogram exists."""
        assert isinstance(metrics_module.episode_audio_pipeline_duration_seconds, Histogram)


class TestActiveGauges:
    """Tests for active processing gauges."""

    def test_active_tts_requests_exists(self, metrics_module):
        """Test active_tts_requests gauge exists."""
        assert isinstance(metrics_module.active_tts_requests, Gauge)

    def test_active_processing_jobs_exists(self, metrics_module):
        """Test active_processing_jobs gauge exists."""
        assert isinstance(metrics_module.active_processing_jobs, Gauge)

    def test_active_concatenation_jobs_exists(self, metrics_module):
        """Test active_concatenation_jobs gauge exists."""
        assert isinstance(metrics_module.active_concatenation_jobs, Gauge)


class TestQueueMetrics:
    """Tests for queue metrics."""

    def test_audio_task_queue_size_exists(self, metrics_module):
        """Test audio_task_queue_size gauge exists."""
        assert isinstance(metrics_module.audio_task_queue_size, Gauge)

    def test_audio_task_queue_age_exists(self, metrics_module):
        """Test audio_task_queue_age_seconds histogram exists."""
        assert isinstance(metrics_module.audio_task_queue_age_seconds, Histogram)


class TestRSSSourceMetrics:
    """Tests for RSS source management metrics (DD-09)."""

    def test_rss_source_operations_total_exists(self, metrics_module):
        """Test rss_source_operations_total counter exists."""
        assert isinstance(metrics_module.rss_source_operations_total, Counter)

    def test_rss_source_fetch_triggered_total_exists(self, metrics_module):
        """Test rss_source_fetch_triggered_total counter exists."""
        assert isinstance(metrics_module.rss_source_fetch_triggered_total, Counter)

    def test_rss_sources_active_exists(self, metrics_module):
        """Test rss_sources_active gauge exists."""
        assert isinstance(metrics_module.rss_sources_active, Gauge)


class TestCasterMetrics:
    """Tests for caster management metrics (DD-09)."""

    def test_caster_operations_total_exists(self, metrics_module):
        """Test caster_operations_total counter exists."""
        assert isinstance(metrics_module.caster_operations_total, Counter)

    def test_casters_by_role_exists(self, metrics_module):
        """Test casters_by_role gauge exists."""
        assert isinstance(metrics_module.casters_by_role, Gauge)

    def test_casters_by_language_exists(self, metrics_module):
        """Test casters_by_language gauge exists."""
        assert isinstance(metrics_module.casters_by_language, Gauge)


class TestVoiceFileMetrics:
    """Tests for voice file metrics (DD-09)."""

    def test_voice_file_uploads_total_exists(self, metrics_module):
        """Test voice_file_uploads_total counter exists."""
        assert isinstance(metrics_module.voice_file_uploads_total, Counter)

    def test_voice_file_upload_duration_exists(self, metrics_module):
        """Test voice_file_upload_duration_seconds histogram exists."""
        assert isinstance(metrics_module.voice_file_upload_duration_seconds, Histogram)

    def test_voice_file_size_bytes_exists(self, metrics_module):
        """Test voice_file_size_bytes histogram exists."""
        assert isinstance(metrics_module.voice_file_size_bytes, Histogram)

    def test_voice_file_deletes_total_exists(self, metrics_module):
        """Test voice_file_deletes_total counter exists."""
        assert isinstance(metrics_module.voice_file_deletes_total, Counter)


class TestLLMConfigMetrics:
    """Tests for LLM configuration metrics (DD-10)."""

    def test_llm_config_operations_total_exists(self, metrics_module):
        """Test llm_config_operations_total counter exists."""
        assert isinstance(metrics_module.llm_config_operations_total, Counter)

    def test_llm_configs_active_exists(self, metrics_module):
        """Test llm_configs_active gauge exists."""
        assert isinstance(metrics_module.llm_configs_active, Gauge)

    def test_llm_config_api_duration_exists(self, metrics_module):
        """Test llm_config_api_duration_seconds histogram exists."""
        assert isinstance(metrics_module.llm_config_api_duration_seconds, Histogram)


class TestPodcastManagementMetrics:
    """Tests for podcast management metrics (DD-11)."""

    def test_podcast_operations_total_exists(self, metrics_module):
        """Test podcast_operations_total counter exists."""
        assert isinstance(metrics_module.podcast_operations_total, Counter)

    def test_podcasts_active_exists(self, metrics_module):
        """Test podcasts_active gauge exists."""
        assert isinstance(metrics_module.podcasts_active, Gauge)

    def test_podcasts_by_language_exists(self, metrics_module):
        """Test podcasts_by_language gauge exists."""
        assert isinstance(metrics_module.podcasts_by_language, Gauge)

    def test_podcast_collaborators_total_exists(self, metrics_module):
        """Test podcast_collaborators_total counter exists."""
        assert isinstance(metrics_module.podcast_collaborators_total, Counter)

    def test_podcast_api_duration_exists(self, metrics_module):
        """Test podcast_api_duration_seconds histogram exists."""
        assert isinstance(metrics_module.podcast_api_duration_seconds, Histogram)


class TestPublicPodcastMetrics:
    """Tests for public podcast discovery metrics (DD-17)."""

    def test_public_podcast_list_requests_total_exists(self, metrics_module):
        """Test public_podcast_list_requests_total counter exists."""
        assert isinstance(metrics_module.public_podcast_list_requests_total, Counter)

    def test_public_podcast_search_requests_total_exists(self, metrics_module):
        """Test public_podcast_search_requests_total counter exists."""
        assert isinstance(metrics_module.public_podcast_search_requests_total, Counter)

    def test_public_podcast_detail_requests_total_exists(self, metrics_module):
        """Test public_podcast_detail_requests_total counter exists."""
        assert isinstance(metrics_module.public_podcast_detail_requests_total, Counter)

    def test_public_podcast_list_duration_exists(self, metrics_module):
        """Test public_podcast_list_duration_seconds histogram exists."""
        assert isinstance(metrics_module.public_podcast_list_duration_seconds, Histogram)


class TestUserPodcastMetrics:
    """Tests for user podcast management metrics (DD-17)."""

    def test_user_podcast_operations_total_exists(self, metrics_module):
        """Test user_podcast_operations_total counter exists."""
        assert isinstance(metrics_module.user_podcast_operations_total, Counter)

    def test_user_podcast_list_duration_exists(self, metrics_module):
        """Test user_podcast_list_duration_seconds histogram exists."""
        assert isinstance(metrics_module.user_podcast_list_duration_seconds, Histogram)

    def test_user_dashboard_requests_total_exists(self, metrics_module):
        """Test user_dashboard_requests_total counter exists."""
        assert isinstance(metrics_module.user_dashboard_requests_total, Counter)

    def test_user_dashboard_duration_exists(self, metrics_module):
        """Test user_dashboard_duration_seconds histogram exists."""
        assert isinstance(metrics_module.user_dashboard_duration_seconds, Histogram)


class TestAuditSecurityMetrics:
    """Tests for audit and security metrics (DD-F005)."""

    def test_audit_log_operations_total_exists(self, metrics_module):
        """Test audit_log_operations_total counter exists."""
        assert isinstance(metrics_module.audit_log_operations_total, Counter)

    def test_audit_log_filter_usage_total_exists(self, metrics_module):
        """Test audit_log_filter_usage_total counter exists."""
        assert isinstance(metrics_module.audit_log_filter_usage_total, Counter)

    def test_audit_log_api_duration_exists(self, metrics_module):
        """Test audit_log_api_duration_seconds histogram exists."""
        assert isinstance(metrics_module.audit_log_api_duration_seconds, Histogram)

    def test_security_event_operations_total_exists(self, metrics_module):
        """Test security_event_operations_total counter exists."""
        assert isinstance(metrics_module.security_event_operations_total, Counter)

    def test_security_events_by_severity_exists(self, metrics_module):
        """Test security_events_by_severity gauge exists."""
        assert isinstance(metrics_module.security_events_by_severity, Gauge)

    def test_security_events_unresolved_total_exists(self, metrics_module):
        """Test security_events_unresolved_total gauge exists."""
        assert isinstance(metrics_module.security_events_unresolved_total, Gauge)


class TestAdminDashboardMetrics:
    """Tests for admin dashboard metrics (DD-F005)."""

    def test_admin_dashboard_requests_total_exists(self, metrics_module):
        """Test admin_dashboard_requests_total counter exists."""
        assert isinstance(metrics_module.admin_dashboard_requests_total, Counter)

    def test_admin_dashboard_latency_exists(self, metrics_module):
        """Test admin_dashboard_latency_seconds histogram exists."""
        assert isinstance(metrics_module.admin_dashboard_latency_seconds, Histogram)

    def test_admin_actions_total_exists(self, metrics_module):
        """Test admin_actions_total counter exists."""
        assert isinstance(metrics_module.admin_actions_total, Counter)


class TestMetricsCanBeUsed:
    """Tests that metrics can be incremented/observed."""

    def test_can_increment_counter(self, metrics_module):
        """Test counters can be incremented."""
        initial = metrics_module.episodes_created.labels(podcast_id="test-metrics")._value.get()
        metrics_module.episodes_created.labels(podcast_id="test-metrics").inc()
        new_value = metrics_module.episodes_created.labels(podcast_id="test-metrics")._value.get()
        assert new_value == initial + 1

    def test_can_observe_histogram(self, metrics_module):
        """Test histograms can be observed."""
        metrics_module.episode_generation_duration.labels(podcast_id="test-metrics").observe(100)

    def test_can_set_gauge(self, metrics_module):
        """Test gauges can be set."""
        metrics_module.episodes_by_state.labels(state="completed", podcast_id="test-metrics").set(5)
        value = metrics_module.episodes_by_state.labels(
            state="completed", podcast_id="test-metrics"
        )._value.get()
        assert value == 5
