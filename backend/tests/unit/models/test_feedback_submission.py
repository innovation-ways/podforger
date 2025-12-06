"""
Unit tests for FeedbackSubmission model (F080).

TDD RED Phase: Write failing tests first.
"""
from datetime import datetime, timezone

import pytest


class TestFeedbackSubmissionModel:
    """Tests for FeedbackSubmission model creation and attributes."""

    def test_feedback_submission_create(self):
        """Test creating a FeedbackSubmission instance with required fields."""
        from app.models.feedback_submission import FeedbackSubmission

        feedback = FeedbackSubmission(
            feedback_type="feedback",
            email="test@example.com",
            message="This is test feedback",
            ip_address="127.0.0.1"
        )

        assert feedback.feedback_type == "feedback"
        assert feedback.email == "test@example.com"
        assert feedback.message == "This is test feedback"
        assert feedback.ip_address == "127.0.0.1"
        assert feedback.status == "new"  # Default value
        assert feedback.user_id is None  # Optional
        assert feedback.subject is None  # Optional
        assert feedback.product_interest is None  # Optional
        assert feedback.admin_notes is None  # Optional
        assert feedback.user_agent is None  # Optional
        assert feedback.source_page is None  # Optional

    def test_feedback_submission_create_with_optional_fields(self):
        """Test creating a FeedbackSubmission with all optional fields."""
        from app.models.feedback_submission import FeedbackSubmission

        feedback = FeedbackSubmission(
            user_id=123,
            feedback_type="waitlist",
            email="user@example.com",
            subject="Join Creator Tier Waitlist",
            message="I want early access to Creator tier",
            product_interest="creator_tier",
            status="in_review",
            admin_notes="Contacted via email",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            source_page="/pricing"
        )

        assert feedback.user_id == 123
        assert feedback.feedback_type == "waitlist"
        assert feedback.email == "user@example.com"
        assert feedback.subject == "Join Creator Tier Waitlist"
        assert feedback.message == "I want early access to Creator tier"
        assert feedback.product_interest == "creator_tier"
        assert feedback.status == "in_review"
        assert feedback.admin_notes == "Contacted via email"
        assert feedback.ip_address == "192.168.1.1"
        assert feedback.user_agent == "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        assert feedback.source_page == "/pricing"


class TestFeedbackSubmissionConstants:
    """Tests for FeedbackSubmission type and status constants."""

    def test_feedback_type_constants(self):
        """Test type constants are defined correctly."""
        from app.models.feedback_submission import FeedbackSubmission

        assert FeedbackSubmission.TYPE_FEEDBACK == "feedback"
        assert FeedbackSubmission.TYPE_NEWSLETTER == "newsletter"
        assert FeedbackSubmission.TYPE_WAITLIST == "waitlist"
        assert FeedbackSubmission.TYPE_CONTACT == "contact"
        assert FeedbackSubmission.TYPE_ISSUE == "issue"

    def test_status_constants(self):
        """Test status constants are defined correctly."""
        from app.models.feedback_submission import FeedbackSubmission

        assert FeedbackSubmission.STATUS_NEW == "new"
        assert FeedbackSubmission.STATUS_IN_REVIEW == "in_review"
        assert FeedbackSubmission.STATUS_RESPONDED == "responded"
        assert FeedbackSubmission.STATUS_RESOLVED == "resolved"
        assert FeedbackSubmission.STATUS_ARCHIVED == "archived"
        assert FeedbackSubmission.STATUS_SPAM == "spam"

    def test_valid_statuses_list(self):
        """Test VALID_STATUSES list contains all status constants."""
        from app.models.feedback_submission import FeedbackSubmission

        expected_statuses = [
            "new",
            "in_review",
            "responded",
            "resolved",
            "archived",
            "spam"
        ]
        assert FeedbackSubmission.VALID_STATUSES == expected_statuses
        assert len(FeedbackSubmission.VALID_STATUSES) == 6


class TestFeedbackSubmissionMethods:
    """Tests for FeedbackSubmission model methods."""

    def test_to_dict_basic(self):
        """Test to_dict() returns correct structure for basic fields."""
        from app.models.feedback_submission import FeedbackSubmission

        feedback = FeedbackSubmission(
            feedback_type="feedback",
            email="test@example.com",
            message="Test message",
            ip_address="127.0.0.1"
        )

        result = feedback.to_dict()

        assert isinstance(result, dict)
        assert result["feedback_type"] == "feedback"
        assert result["email"] == "test@example.com"
        assert result["message"] == "Test message"
        assert result["ip_address"] == "127.0.0.1"
        assert result["status"] == "new"
        assert result["user_id"] is None
        assert result["subject"] is None
        assert result["product_interest"] is None
        assert result["admin_notes"] is None

    def test_to_dict_with_all_fields(self):
        """Test to_dict() includes all fields when set."""
        from app.models.feedback_submission import FeedbackSubmission

        created = datetime(2025, 12, 6, 10, 0, 0, tzinfo=timezone.utc)
        updated = datetime(2025, 12, 6, 12, 0, 0, tzinfo=timezone.utc)

        feedback = FeedbackSubmission(
            feedback_id=42,
            user_id=123,
            feedback_type="issue",
            email="user@example.com",
            subject="Bug Report",
            message="Found a bug",
            product_interest=None,
            status="in_review",
            admin_notes="Investigating",
            ip_address="192.168.1.1",
            user_agent="Chrome/120.0",
            source_page="/dashboard",
            created_date=created,
            updated_date=updated
        )

        result = feedback.to_dict()

        assert result["feedback_id"] == 42
        assert result["user_id"] == 123
        assert result["feedback_type"] == "issue"
        assert result["email"] == "user@example.com"
        assert result["subject"] == "Bug Report"
        assert result["message"] == "Found a bug"
        assert result["product_interest"] is None
        assert result["status"] == "in_review"
        assert result["admin_notes"] == "Investigating"
        assert result["ip_address"] == "192.168.1.1"
        assert result["user_agent"] == "Chrome/120.0"
        assert result["source_page"] == "/dashboard"
        assert result["created_date"] == "2025-12-06T10:00:00+00:00"
        assert result["updated_date"] == "2025-12-06T12:00:00+00:00"

    def test_to_dict_with_none_dates(self):
        """Test to_dict() handles None dates correctly."""
        from app.models.feedback_submission import FeedbackSubmission

        feedback = FeedbackSubmission(
            feedback_type="contact",
            email="test@example.com",
            message="Test",
            ip_address="127.0.0.1",
            created_date=None,
            updated_date=None
        )

        result = feedback.to_dict()

        assert result["created_date"] is None
        assert result["updated_date"] is None

    def test_repr(self):
        """Test __repr__ returns readable string representation."""
        from app.models.feedback_submission import FeedbackSubmission

        feedback = FeedbackSubmission(
            feedback_id=42,
            feedback_type="feedback",
            email="test@example.com",
            message="Test",
            ip_address="127.0.0.1",
            status="new"
        )

        repr_str = repr(feedback)

        assert "FeedbackSubmission" in repr_str
        assert "id=42" in repr_str
        assert "type='feedback'" in repr_str
        assert "status='new'" in repr_str


class TestFeedbackSubmissionTableConfig:
    """Tests for FeedbackSubmission SQLAlchemy table configuration."""

    def test_tablename(self):
        """Test the table name is correct."""
        from app.models.feedback_submission import FeedbackSubmission

        assert FeedbackSubmission.__tablename__ == "feedback_submissions"

    def test_model_columns_exist(self):
        """Test all required columns are defined."""
        from app.models.feedback_submission import FeedbackSubmission

        # Get column names from the model
        columns = {c.name for c in FeedbackSubmission.__table__.columns}

        expected_columns = {
            "feedback_id",
            "user_id",
            "feedback_type",
            "email",
            "subject",
            "message",
            "product_interest",
            "status",
            "admin_notes",
            "ip_address",
            "user_agent",
            "source_page",
            "created_date",
            "updated_date"
        }

        assert columns == expected_columns
