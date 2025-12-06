"""
Integration tests for Feedback API (F080).

Tests complete HTTP workflows for feedback submission and retrieval.
Tests both anonymous and authenticated endpoints.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission
from app.models.user import User


class TestFeedbackSubmit:
    """Test feedback submission via HTTP API."""

    @pytest.mark.asyncio
    async def test_submit_feedback_anonymous(self, client: AsyncClient):
        """Test anonymous feedback submission."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "feedback",
                "email": "anon@example.com",
                "message": "This is anonymous feedback"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "feedbackId" in data
        assert data["message"] == "Thank you for your feedback!"

    @pytest.mark.asyncio
    async def test_submit_feedback_authenticated(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test authenticated feedback submission."""
        response = await client.post(
            "/api/v1/feedback",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "feedbackType": "feedback",
                "message": "Feedback from logged in user"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "feedbackId" in data

    @pytest.mark.asyncio
    async def test_submit_feedback_all_fields(self, client: AsyncClient):
        """Test submission with all optional fields."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "waitlist",
                "email": "user@example.com",
                "subject": "Join Creator Tier",
                "message": "I want early access to creator features",
                "productInterest": "creator_tier",
                "sourcePage": "/pricing"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "feedbackId" in data

    @pytest.mark.asyncio
    async def test_submit_feedback_types(self, client: AsyncClient):
        """Test different feedback types."""
        types = ["feedback", "newsletter", "waitlist", "contact", "issue"]

        for feedback_type in types:
            response = await client.post(
                "/api/v1/feedback",
                json={
                    "feedbackType": feedback_type,
                    "email": f"{feedback_type}@example.com",
                    "message": f"Test message for {feedback_type}"
                }
            )

            assert response.status_code == 201, f"Failed for type: {feedback_type}"

    @pytest.mark.asyncio
    async def test_submit_feedback_missing_email_anonymous(self, client: AsyncClient):
        """Test anonymous submission requires email."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "feedback",
                "message": "Missing email"
            }
        )

        # Should fail - email required for anonymous
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_submit_feedback_invalid_email(self, client: AsyncClient):
        """Test email validation."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "feedback",
                "email": "invalid-email",
                "message": "Test message"
            }
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_submit_feedback_empty_message(self, client: AsyncClient):
        """Test message is required."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "feedback",
                "email": "user@example.com",
                "message": ""
            }
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_submit_feedback_message_too_long(self, client: AsyncClient):
        """Test message max length validation."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "feedback",
                "email": "user@example.com",
                "message": "x" * 10001
            }
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_submit_feedback_missing_type(self, client: AsyncClient):
        """Test feedbackType is required."""
        response = await client.post(
            "/api/v1/feedback",
            json={
                "email": "user@example.com",
                "message": "Missing feedback type"
            }
        )

        assert response.status_code == 422


class TestFeedbackRateLimiting:
    """Test rate limiting for feedback submissions."""

    @pytest.mark.asyncio
    async def test_rate_limit_enforced(self, client: AsyncClient, session: AsyncSession):
        """Test rate limit of 5 submissions per hour is enforced."""
        # Submit 5 feedbacks (at limit)
        for i in range(5):
            response = await client.post(
                "/api/v1/feedback",
                json={
                    "feedbackType": "feedback",
                    "email": f"test{i}@example.com",
                    "message": f"Feedback {i + 1}"
                }
            )
            assert response.status_code == 201, f"Submission {i + 1} failed"

        # 6th submission should be rate limited
        response = await client.post(
            "/api/v1/feedback",
            json={
                "feedbackType": "feedback",
                "email": "test6@example.com",
                "message": "Feedback 6 - should be blocked"
            }
        )

        assert response.status_code == 429
        data = response.json()
        assert "rate limit" in data["detail"].lower()


class TestUserFeedback:
    """Test user's own feedback retrieval."""

    @pytest.mark.asyncio
    async def test_get_my_feedback_empty(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test getting user's feedback when none exist."""
        response = await client.get(
            "/api/v1/feedback/my",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "submissions" in data
        assert "total" in data
        assert data["submissions"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_my_feedback_with_data(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test getting user's feedback with existing data."""
        # Create test feedback
        feedback = FeedbackSubmission(
            feedback_type="feedback",
            email=regular_user.email,
            message="User's feedback",
            ip_address="127.0.0.1",
            user_id=regular_user.user_id
        )
        session.add(feedback)
        await session.commit()

        response = await client.get(
            "/api/v1/feedback/my",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert len(data["submissions"]) >= 1

    @pytest.mark.asyncio
    async def test_get_my_feedback_pagination(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test pagination for user's feedback."""
        # Create 15 feedbacks
        for i in range(15):
            feedback = FeedbackSubmission(
                feedback_type="feedback",
                email=regular_user.email,
                message=f"Feedback {i + 1}",
                ip_address="127.0.0.1",
                user_id=regular_user.user_id
            )
            session.add(feedback)
        await session.commit()

        # Get first page
        response = await client.get(
            "/api/v1/feedback/my?limit=10&offset=0",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["submissions"]) == 10
        assert data["total"] >= 15

        # Get second page
        response = await client.get(
            "/api/v1/feedback/my?limit=10&offset=10",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["submissions"]) >= 5

    @pytest.mark.asyncio
    async def test_get_my_feedback_requires_auth(self, client: AsyncClient):
        """Test that /my endpoint requires authentication."""
        response = await client.get("/api/v1/feedback/my")

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_my_feedback_camelcase_response(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test response uses camelCase keys."""
        # Create test feedback
        feedback = FeedbackSubmission(
            feedback_type="issue",
            email=regular_user.email,
            message="Testing camelCase",
            ip_address="127.0.0.1",
            user_id=regular_user.user_id,
            product_interest="test_product"
        )
        session.add(feedback)
        await session.commit()

        response = await client.get(
            "/api/v1/feedback/my",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Check for camelCase keys in submission
        if data["submissions"]:
            submission = data["submissions"][0]
            assert "feedbackId" in submission
            assert "feedbackType" in submission
            assert "createdDate" in submission
            # Should NOT have snake_case keys in response
            assert "feedback_id" not in submission
            assert "feedback_type" not in submission

    @pytest.mark.asyncio
    async def test_get_my_feedback_isolation(
        self, client: AsyncClient, regular_user: User, user_token: str,
        admin_user: User, admin_token: str, session: AsyncSession
    ):
        """Test users only see their own feedback."""
        # Create feedback for regular user
        user_feedback = FeedbackSubmission(
            feedback_type="feedback",
            email=regular_user.email,
            message="User's feedback",
            ip_address="127.0.0.1",
            user_id=regular_user.user_id
        )
        session.add(user_feedback)

        # Create feedback for admin user
        admin_feedback = FeedbackSubmission(
            feedback_type="feedback",
            email=admin_user.email,
            message="Admin's feedback",
            ip_address="127.0.0.1",
            user_id=admin_user.user_id
        )
        session.add(admin_feedback)
        await session.commit()

        # Regular user should only see their own
        response = await client.get(
            "/api/v1/feedback/my",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        for submission in data["submissions"]:
            # All submissions should belong to user (no userId exposed in regular view)
            assert "Admin's feedback" not in submission.get("message", "")
