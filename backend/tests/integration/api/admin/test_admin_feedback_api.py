"""
Integration tests for Admin Feedback API (F080).

Tests admin endpoints for managing feedback submissions.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission
from app.models.user import User
from app.schemas.feedback import FeedbackCreate
from app.services.feedback_service import FeedbackService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def admin_user(session: AsyncSession, factory) -> User:
    """Create an admin user for testing."""
    return await factory.create_user(
        session,
        email="admin@example.com",
        is_admin=True
    )


@pytest.fixture
async def admin_token(admin_user: User) -> str:
    """Generate JWT token for admin user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    return jwt_manager.create_access_token(user_id=admin_user.user_id)


@pytest.fixture
async def admin_client(async_client: AsyncClient, admin_token: str) -> AsyncClient:
    """Create authenticated admin client."""
    async_client.headers["Authorization"] = f"Bearer {admin_token}"
    return async_client


@pytest.fixture
async def sample_feedback(session: AsyncSession, test_user: User) -> FeedbackSubmission:
    """Create sample feedback submission for testing."""
    service = FeedbackService()
    data = FeedbackCreate(
        feedback_type="feedback",
        message="Sample feedback message",
        email=test_user.email
    )
    return await service.create_submission(
        session=session,
        data=data,
        user_id=test_user.user_id,
        ip_address="192.168.1.1",
        user_email=test_user.email
    )


class TestListFeedback:
    """Tests for GET /api/v1/admin/feedback endpoint."""

    async def test_list_feedback_success(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test admin can list all feedback."""
        response = await admin_client.get("/api/v1/admin/feedback")

        assert response.status_code == 200
        data = response.json()

        assert "submissions" in data
        assert "total" in data
        assert "stats" in data
        assert data["total"] >= 1

    async def test_list_feedback_pagination(
        self, admin_client: AsyncClient, session: AsyncSession, test_user: User
    ):
        """Test feedback list pagination."""
        service = FeedbackService()

        # Create 5 feedback submissions
        for i in range(5):
            data = FeedbackCreate(
                feedback_type="feedback",
                message=f"Feedback {i}",
                email=test_user.email
            )
            await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address=f"192.168.1.{i}",
                user_email=test_user.email
            )

        # Get first page
        response = await admin_client.get(
            "/api/v1/admin/feedback",
            params={"limit": 2, "offset": 0}
        )

        assert response.status_code == 200
        data = response.json()

        assert len(data["submissions"]) == 2
        assert data["total"] == 5

    async def test_list_feedback_filter_by_status(
        self, admin_client: AsyncClient, session: AsyncSession, test_user: User
    ):
        """Test filtering feedback by status."""
        service = FeedbackService()

        # Create feedback with different statuses
        fb1 = await service.create_submission(
            session=session,
            data=FeedbackCreate(
                feedback_type="feedback",
                message="New feedback",
                email=test_user.email
            ),
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        fb2 = await service.create_submission(
            session=session,
            data=FeedbackCreate(
                feedback_type="feedback",
                message="Another feedback",
                email=test_user.email
            ),
            user_id=test_user.user_id,
            ip_address="192.168.1.2",
            user_email=test_user.email
        )

        # Update second to in_review
        await service.update_submission(
            session=session,
            feedback_id=fb2.feedback_id,
            status="in_review"
        )

        # Filter by status
        response = await admin_client.get(
            "/api/v1/admin/feedback",
            params={"status": "new"}
        )

        assert response.status_code == 200
        data = response.json()

        for sub in data["submissions"]:
            assert sub["status"] == "new"

    async def test_list_feedback_filter_by_type(
        self, admin_client: AsyncClient, session: AsyncSession, test_user: User
    ):
        """Test filtering feedback by type."""
        service = FeedbackService()

        # Create feedback of different types
        for fb_type in ["feedback", "newsletter", "issue"]:
            await service.create_submission(
                session=session,
                data=FeedbackCreate(
                    feedback_type=fb_type,
                    message=f"Type: {fb_type}",
                    email=test_user.email
                ),
                user_id=test_user.user_id,
                ip_address="192.168.1.1",
                user_email=test_user.email
            )

        # Filter by type
        response = await admin_client.get(
            "/api/v1/admin/feedback",
            params={"feedbackType": "newsletter"}
        )

        assert response.status_code == 200
        data = response.json()

        for sub in data["submissions"]:
            assert sub["feedbackType"] == "newsletter"

    async def test_list_feedback_requires_admin(
        self, authenticated_client: AsyncClient
    ):
        """Test non-admin cannot access admin feedback list."""
        response = await authenticated_client.get("/api/v1/admin/feedback")

        assert response.status_code == 403

    async def test_list_feedback_requires_auth(
        self, async_client: AsyncClient
    ):
        """Test unauthenticated request is rejected."""
        response = await async_client.get("/api/v1/admin/feedback")

        assert response.status_code == 401


class TestGetFeedbackStats:
    """Tests for GET /api/v1/admin/feedback/stats endpoint."""

    async def test_get_feedback_stats(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test getting feedback statistics."""
        response = await admin_client.get("/api/v1/admin/feedback/stats")

        assert response.status_code == 200
        data = response.json()

        assert "byType" in data
        assert "byStatus" in data

    async def test_get_feedback_stats_requires_admin(
        self, authenticated_client: AsyncClient
    ):
        """Test non-admin cannot access stats."""
        response = await authenticated_client.get("/api/v1/admin/feedback/stats")

        assert response.status_code == 403


class TestGetFeedbackDetail:
    """Tests for GET /api/v1/admin/feedback/{feedback_id} endpoint."""

    async def test_get_feedback_detail(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test getting feedback detail."""
        response = await admin_client.get(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}"
        )

        assert response.status_code == 200
        data = response.json()

        assert data["feedbackId"] == sample_feedback.feedback_id
        assert data["message"] == sample_feedback.message
        # Admin fields should be present
        assert "ipAddress" in data
        assert "userAgent" in data

    async def test_get_feedback_detail_not_found(
        self, admin_client: AsyncClient
    ):
        """Test getting non-existent feedback returns 404."""
        response = await admin_client.get("/api/v1/admin/feedback/99999")

        assert response.status_code == 404

    async def test_get_feedback_detail_requires_admin(
        self, authenticated_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test non-admin cannot access feedback detail."""
        response = await authenticated_client.get(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}"
        )

        assert response.status_code == 403


class TestUpdateFeedback:
    """Tests for PATCH /api/v1/admin/feedback/{feedback_id} endpoint."""

    async def test_update_feedback_status(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test updating feedback status."""
        response = await admin_client.patch(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}",
            json={"status": "in_review"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "in_review"

    async def test_update_feedback_admin_notes(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test updating admin notes."""
        response = await admin_client.patch(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}",
            json={"adminNotes": "Investigated, issue resolved."}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["adminNotes"] == "Investigated, issue resolved."

    async def test_update_feedback_status_and_notes(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test updating both status and admin notes."""
        response = await admin_client.patch(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}",
            json={
                "status": "resolved",
                "adminNotes": "Issue fixed in v2.0"
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "resolved"
        assert data["adminNotes"] == "Issue fixed in v2.0"

    async def test_update_feedback_invalid_status(
        self, admin_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test updating with invalid status returns 422."""
        response = await admin_client.patch(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}",
            json={"status": "invalid_status"}
        )

        assert response.status_code == 422

    async def test_update_feedback_not_found(
        self, admin_client: AsyncClient
    ):
        """Test updating non-existent feedback returns 404."""
        response = await admin_client.patch(
            "/api/v1/admin/feedback/99999",
            json={"status": "in_review"}
        )

        assert response.status_code == 404

    async def test_update_feedback_requires_admin(
        self, authenticated_client: AsyncClient, sample_feedback: FeedbackSubmission
    ):
        """Test non-admin cannot update feedback."""
        response = await authenticated_client.patch(
            f"/api/v1/admin/feedback/{sample_feedback.feedback_id}",
            json={"status": "in_review"}
        )

        assert response.status_code == 403


class TestFeedbackWorkflow:
    """Tests for complete feedback admin workflow."""

    async def test_feedback_lifecycle(
        self, admin_client: AsyncClient, session: AsyncSession, test_user: User
    ):
        """Test complete feedback lifecycle: new -> in_review -> resolved."""
        service = FeedbackService()

        # Create feedback
        feedback = await service.create_submission(
            session=session,
            data=FeedbackCreate(
                feedback_type="issue",
                message="Bug report: page not loading",
                email=test_user.email
            ),
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        # Verify it appears in list
        list_response = await admin_client.get("/api/v1/admin/feedback")
        assert list_response.status_code == 200

        # Move to in_review
        review_response = await admin_client.patch(
            f"/api/v1/admin/feedback/{feedback.feedback_id}",
            json={
                "status": "in_review",
                "adminNotes": "Investigating the issue"
            }
        )
        assert review_response.status_code == 200
        assert review_response.json()["status"] == "in_review"

        # Mark as resolved
        resolve_response = await admin_client.patch(
            f"/api/v1/admin/feedback/{feedback.feedback_id}",
            json={
                "status": "resolved",
                "adminNotes": "Fixed in commit abc123"
            }
        )
        assert resolve_response.status_code == 200
        assert resolve_response.json()["status"] == "resolved"

        # Verify final state
        detail_response = await admin_client.get(
            f"/api/v1/admin/feedback/{feedback.feedback_id}"
        )
        assert detail_response.status_code == 200
        final_data = detail_response.json()
        assert final_data["status"] == "resolved"
        assert "Fixed in commit abc123" in final_data["adminNotes"]
