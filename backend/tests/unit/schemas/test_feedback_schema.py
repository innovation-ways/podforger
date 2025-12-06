"""
Unit tests for feedback schemas (F080).

TDD RED Phase: Write failing tests first.
Tests camelCase serialization and validation.
"""
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError


class TestFeedbackCreateSchema:
    """Tests for FeedbackCreate schema."""

    def test_feedback_create_valid_minimal(self):
        """Test FeedbackCreate with minimal valid data."""
        from app.schemas.feedback import FeedbackCreate

        data = FeedbackCreate(
            feedbackType="feedback",
            message="This is my feedback"
        )

        assert data.feedback_type == "feedback"
        assert data.message == "This is my feedback"
        assert data.email is None  # Optional for authenticated users
        assert data.subject is None
        assert data.product_interest is None
        assert data.source_page is None

    def test_feedback_create_with_all_fields(self):
        """Test FeedbackCreate with all fields."""
        from app.schemas.feedback import FeedbackCreate

        data = FeedbackCreate(
            feedbackType="waitlist",
            email="user@example.com",
            subject="Join Creator Tier",
            message="I want early access",
            productInterest="creator_tier",
            sourcePage="/pricing"
        )

        assert data.feedback_type == "waitlist"
        assert data.email == "user@example.com"
        assert data.subject == "Join Creator Tier"
        assert data.message == "I want early access"
        assert data.product_interest == "creator_tier"
        assert data.source_page == "/pricing"

    def test_feedback_create_email_validation(self):
        """Test email validation in FeedbackCreate."""
        from app.schemas.feedback import FeedbackCreate

        # Invalid email should fail
        with pytest.raises(ValidationError):
            FeedbackCreate(
                feedbackType="feedback",
                email="invalid-email",
                message="Test"
            )

    def test_feedback_create_message_min_length(self):
        """Test message minimum length validation."""
        from app.schemas.feedback import FeedbackCreate

        # Empty message should fail
        with pytest.raises(ValidationError):
            FeedbackCreate(
                feedbackType="feedback",
                message=""
            )

    def test_feedback_create_message_max_length(self):
        """Test message maximum length validation."""
        from app.schemas.feedback import FeedbackCreate

        # Message over 10000 chars should fail
        with pytest.raises(ValidationError):
            FeedbackCreate(
                feedbackType="feedback",
                message="x" * 10001
            )

    def test_feedback_create_subject_max_length(self):
        """Test subject maximum length validation."""
        from app.schemas.feedback import FeedbackCreate

        # Subject over 500 chars should fail
        with pytest.raises(ValidationError):
            FeedbackCreate(
                feedbackType="feedback",
                message="Test",
                subject="x" * 501
            )

    def test_feedback_create_requires_feedback_type(self):
        """Test feedbackType is required."""
        from app.schemas.feedback import FeedbackCreate

        with pytest.raises(ValidationError):
            FeedbackCreate(
                message="Test message"
            )

    def test_feedback_create_requires_message(self):
        """Test message is required."""
        from app.schemas.feedback import FeedbackCreate

        with pytest.raises(ValidationError):
            FeedbackCreate(
                feedbackType="feedback"
            )


class TestFeedbackUpdateSchema:
    """Tests for FeedbackUpdate schema."""

    def test_feedback_update_empty(self):
        """Test FeedbackUpdate with no fields (valid for partial update)."""
        from app.schemas.feedback import FeedbackUpdate

        data = FeedbackUpdate()

        assert data.status is None
        assert data.admin_notes is None

    def test_feedback_update_status_only(self):
        """Test FeedbackUpdate with status only."""
        from app.schemas.feedback import FeedbackUpdate

        data = FeedbackUpdate(status="in_review")

        assert data.status == "in_review"
        assert data.admin_notes is None

    def test_feedback_update_admin_notes_only(self):
        """Test FeedbackUpdate with admin notes only."""
        from app.schemas.feedback import FeedbackUpdate

        data = FeedbackUpdate(adminNotes="Contacted user")

        assert data.status is None
        assert data.admin_notes == "Contacted user"

    def test_feedback_update_both_fields(self):
        """Test FeedbackUpdate with both fields."""
        from app.schemas.feedback import FeedbackUpdate

        data = FeedbackUpdate(
            status="responded",
            adminNotes="Sent email response"
        )

        assert data.status == "responded"
        assert data.admin_notes == "Sent email response"


class TestFeedbackReadSchema:
    """Tests for FeedbackRead response schema."""

    def test_feedback_read_camel_case_output(self):
        """Test FeedbackRead outputs camelCase in JSON."""
        from app.schemas.feedback import FeedbackRead

        created = datetime(2025, 12, 6, 10, 0, 0, tzinfo=timezone.utc)

        data = FeedbackRead(
            feedback_id=42,
            feedback_type="feedback",
            email="user@example.com",
            subject="Test Subject",
            message="Test message",
            product_interest=None,
            status="new",
            created_date=created
        )

        # Get JSON serialization
        json_dict = data.model_dump(mode="json", by_alias=True)

        # Check camelCase keys
        assert "feedbackId" in json_dict
        assert "feedbackType" in json_dict
        assert "productInterest" in json_dict
        assert "createdDate" in json_dict

        # Check values
        assert json_dict["feedbackId"] == 42
        assert json_dict["feedbackType"] == "feedback"
        assert json_dict["email"] == "user@example.com"
        assert json_dict["status"] == "new"

    def test_feedback_read_from_attributes(self):
        """Test FeedbackRead can be created from ORM model."""
        from app.schemas.feedback import FeedbackRead
        from app.models.feedback_submission import FeedbackSubmission

        # Create model instance
        model = FeedbackSubmission(
            feedback_type="issue",
            email="test@example.com",
            message="Bug report",
            ip_address="127.0.0.1"
        )
        model.feedback_id = 1
        model.created_date = datetime(2025, 12, 6, 10, 0, 0, tzinfo=timezone.utc)

        # Convert to schema
        schema = FeedbackRead.model_validate(model)

        assert schema.feedback_id == 1
        assert schema.feedback_type == "issue"
        assert schema.email == "test@example.com"


class TestFeedbackDetailResponseSchema:
    """Tests for FeedbackDetailResponse admin schema."""

    def test_feedback_detail_includes_admin_fields(self):
        """Test FeedbackDetailResponse includes admin-only fields."""
        from app.schemas.feedback import FeedbackDetailResponse

        created = datetime(2025, 12, 6, 10, 0, 0, tzinfo=timezone.utc)
        updated = datetime(2025, 12, 6, 12, 0, 0, tzinfo=timezone.utc)

        data = FeedbackDetailResponse(
            feedback_id=42,
            feedback_type="issue",
            email="user@example.com",
            subject="Bug",
            message="Found a bug",
            product_interest=None,
            status="in_review",
            admin_notes="Investigating",
            user_id=123,
            ip_address="192.168.1.1",
            user_agent="Chrome/120.0",
            source_page="/dashboard",
            created_date=created,
            updated_date=updated
        )

        json_dict = data.model_dump(mode="json", by_alias=True)

        # Check admin-specific fields
        assert "adminNotes" in json_dict
        assert "userId" in json_dict
        assert "ipAddress" in json_dict
        assert "userAgent" in json_dict
        assert "sourcePage" in json_dict
        assert "updatedDate" in json_dict

        # Check values
        assert json_dict["adminNotes"] == "Investigating"
        assert json_dict["userId"] == 123
        assert json_dict["ipAddress"] == "192.168.1.1"


class TestFeedbackSubmitResponseSchema:
    """Tests for FeedbackSubmitResponse schema."""

    def test_feedback_submit_response(self):
        """Test FeedbackSubmitResponse structure."""
        from app.schemas.feedback import FeedbackSubmitResponse

        data = FeedbackSubmitResponse(
            feedback_id=42,
            message="Thank you for your feedback!"
        )

        json_dict = data.model_dump(mode="json", by_alias=True)

        assert json_dict["feedbackId"] == 42
        assert json_dict["message"] == "Thank you for your feedback!"


class TestFeedbackListResponseSchema:
    """Tests for FeedbackListResponse pagination schema."""

    def test_feedback_list_response_structure(self):
        """Test FeedbackListResponse has pagination fields."""
        from app.schemas.feedback import FeedbackListResponse, FeedbackRead

        created = datetime(2025, 12, 6, 10, 0, 0, tzinfo=timezone.utc)

        submissions = [
            FeedbackRead(
                feedback_id=1,
                feedback_type="feedback",
                email="user1@example.com",
                subject=None,
                message="Message 1",
                product_interest=None,
                status="new",
                created_date=created
            ),
            FeedbackRead(
                feedback_id=2,
                feedback_type="issue",
                email="user2@example.com",
                subject="Bug",
                message="Message 2",
                product_interest=None,
                status="in_review",
                created_date=created
            )
        ]

        data = FeedbackListResponse(
            submissions=submissions,
            total=100,
            offset=20,
            limit=10
        )

        assert len(data.submissions) == 2
        assert data.total == 100
        assert data.offset == 20
        assert data.limit == 10


class TestAdminFeedbackListResponseSchema:
    """Tests for AdminFeedbackListResponse with stats."""

    def test_admin_feedback_list_response_with_stats(self):
        """Test AdminFeedbackListResponse includes stats."""
        from app.schemas.feedback import AdminFeedbackListResponse, FeedbackDetailResponse

        created = datetime(2025, 12, 6, 10, 0, 0, tzinfo=timezone.utc)
        updated = datetime(2025, 12, 6, 12, 0, 0, tzinfo=timezone.utc)

        submissions = [
            FeedbackDetailResponse(
                feedback_id=1,
                feedback_type="feedback",
                email="user@example.com",
                subject=None,
                message="Test",
                product_interest=None,
                status="new",
                admin_notes=None,
                user_id=None,
                ip_address="127.0.0.1",
                user_agent=None,
                source_page=None,
                created_date=created,
                updated_date=updated
            )
        ]

        stats = {
            "byType": {"feedback": 10, "issue": 5},
            "byStatus": {"new": 8, "in_review": 5, "resolved": 2}
        }

        data = AdminFeedbackListResponse(
            submissions=submissions,
            total=15,
            offset=0,
            limit=25,
            stats=stats
        )

        assert len(data.submissions) == 1
        assert data.total == 15
        assert data.stats["byType"]["feedback"] == 10
        assert data.stats["byStatus"]["new"] == 8
