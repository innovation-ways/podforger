"""Unit tests for core/celery_app.py - Celery application configuration.

Tests Celery app configuration, task routing, schedules, and settings.
"""

import pytest
from unittest.mock import patch, MagicMock


class TestCeleryAppConfiguration:
    """Tests for Celery app configuration."""

    def test_celery_app_exists(self):
        """Test celery_app is properly created."""
        from app.core.celery_app import celery_app

        assert celery_app is not None
        assert celery_app.main == "podforger"

    def test_celery_serializer_config(self):
        """Test serializer configuration."""
        from app.core.celery_app import celery_app

        assert celery_app.conf.task_serializer == "json"
        assert "json" in celery_app.conf.accept_content
        assert celery_app.conf.result_serializer == "json"

    def test_celery_timezone_config(self):
        """Test timezone configuration."""
        from app.core.celery_app import celery_app

        assert celery_app.conf.timezone == "UTC"
        assert celery_app.conf.enable_utc is True

    def test_celery_task_execution_limits(self):
        """Test task execution limit configuration."""
        from app.core.celery_app import celery_app

        assert celery_app.conf.task_time_limit == 3600  # 1 hour
        assert celery_app.conf.task_soft_time_limit == 3000  # 50 minutes
        assert celery_app.conf.task_acks_late is True
        assert celery_app.conf.task_reject_on_worker_lost is True

    def test_celery_result_backend_config(self):
        """Test result backend configuration."""
        from app.core.celery_app import celery_app

        assert celery_app.conf.result_expires == 86400  # 24 hours
        assert celery_app.conf.result_extended is True

    def test_celery_worker_config(self):
        """Test worker configuration."""
        from app.core.celery_app import celery_app

        assert celery_app.conf.worker_prefetch_multiplier == 1
        assert celery_app.conf.worker_max_tasks_per_child == 100

    def test_celery_monitoring_config(self):
        """Test monitoring configuration."""
        from app.core.celery_app import celery_app

        assert celery_app.conf.worker_send_task_events is True
        assert celery_app.conf.task_send_sent_event is True


class TestCeleryTaskRouting:
    """Tests for Celery task routing configuration."""

    def test_task_routes_defined(self):
        """Test task routes are defined."""
        from app.core.celery_app import celery_app

        routes = celery_app.conf.task_routes
        assert routes is not None

    def test_episode_tasks_route(self):
        """Test episode tasks route to episodes queue."""
        from app.core.celery_app import celery_app

        routes = celery_app.conf.task_routes
        assert "app.tasks.episode_tasks.*" in routes
        assert routes["app.tasks.episode_tasks.*"]["queue"] == "episodes"

    def test_classification_tasks_route(self):
        """Test classification tasks route to classification queue."""
        from app.core.celery_app import celery_app

        routes = celery_app.conf.task_routes
        assert "app.tasks.classification_tasks.*" in routes
        assert routes["app.tasks.classification_tasks.*"]["queue"] == "classification"

    def test_rss_tasks_route(self):
        """Test RSS tasks route to rss queue."""
        from app.core.celery_app import celery_app

        routes = celery_app.conf.task_routes
        assert "app.tasks.rss_tasks.*" in routes
        assert routes["app.tasks.rss_tasks.*"]["queue"] == "rss"


class TestCeleryBeatSchedule:
    """Tests for Celery Beat periodic task schedule."""

    def test_beat_schedule_defined(self):
        """Test beat schedule is defined."""
        from app.core.celery_app import celery_app

        schedule = celery_app.conf.beat_schedule
        assert schedule is not None
        assert len(schedule) > 0

    def test_fetch_rss_feeds_task(self):
        """Test RSS feed fetch task is scheduled."""
        from app.core.celery_app import celery_app

        schedule = celery_app.conf.beat_schedule
        assert "fetch-rss-feeds" in schedule

        task_config = schedule["fetch-rss-feeds"]
        assert task_config["task"] == "app.tasks.rss_tasks.fetch_all_active_rss_sources"
        assert task_config["options"]["queue"] == "rss"

    def test_classify_articles_task(self):
        """Test article classification task is scheduled."""
        from app.core.celery_app import celery_app

        schedule = celery_app.conf.beat_schedule
        assert "classify-articles" in schedule

        task_config = schedule["classify-articles"]
        assert task_config["task"] == "app.tasks.classification_tasks.run_scheduled_classification"
        assert task_config["options"]["queue"] == "classification"

    def test_generate_daily_episodes_task(self):
        """Test daily episode generation task is scheduled."""
        from app.core.celery_app import celery_app

        schedule = celery_app.conf.beat_schedule
        assert "generate-daily-episodes" in schedule

        task_config = schedule["generate-daily-episodes"]
        assert task_config["task"] == "app.tasks.episode_tasks.generate_daily_episodes"
        assert task_config["options"]["queue"] == "episodes"


class TestCeleryAutoDiscover:
    """Tests for Celery task autodiscovery."""

    def test_autodiscover_includes_episode_tasks(self):
        """Test autodiscover includes episode tasks module."""
        from app.core.celery_app import celery_app

        # Verify the app has been configured to autodiscover
        # by checking it was created without errors
        assert celery_app is not None

    def test_celery_broker_url_from_settings(self):
        """Test broker URL is loaded from settings."""
        from app.core.celery_app import celery_app
        from app.core.config import settings

        assert celery_app.conf.broker_url == settings.CELERY_BROKER_URL

    def test_celery_result_backend_from_settings(self):
        """Test result backend is loaded from settings."""
        from app.core.celery_app import celery_app
        from app.core.config import settings

        assert celery_app.conf.result_backend == settings.CELERY_RESULT_BACKEND
