"""
Integration tests for Admin Quota API endpoints.

Tests manual quota grants and usage analytics endpoints.
"""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock, AsyncMock
from httpx import AsyncClient, ASGITransport

from fastapi import status

from app.main import app
from app.models.billing import UsageRecord
from app.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAdminQuotaAPI:
    """Tests for Admin Quota API endpoints."""

    @pytest.fixture
    def admin_headers(self, admin_jwt_token) -> dict:
        """Create admin authentication headers."""
        return {"Authorization": f"Bearer {admin_jwt_token}"}

    @pytest.fixture
    def user_headers(self, jwt_token) -> dict:
        """Create regular user authentication headers."""
        return {"Authorization": f"Bearer {jwt_token}"}

    @pytest.fixture
    async def target_user(self, session, user_factory) -> User:
        """Create a target user for granting minutes."""
        user = await user_factory(email="target@example.com")
        return user

    @pytest.fixture
    async def usage_records(self, session, target_user: User) -> list[UsageRecord]:
        """Create sample usage records for analytics."""
        records = []
        now = datetime.now(timezone.utc)

        # Consumption records
        for i in range(5):
            record = UsageRecord(
                user_id=target_user.user_id,
                record_type="consumption",
                minutes=-30,
                episode_id=100 + i,
                description=f"Episode generation {i + 1}",
                created_at=now - timedelta(days=i),
            )
            session.add(record)
            records.append(record)

        # Purchase record (a la carte)
        purchase = UsageRecord(
            user_id=target_user.user_id,
            record_type="purchase",
            minutes=60,
            description="A la carte purchase",
            created_at=now - timedelta(days=2),
        )
        session.add(purchase)
        records.append(purchase)

        await session.commit()
        for r in records:
            await session.refresh(r)
        return records

    # =========================================================================
    # POST /api/v1/admin/users/{user_id}/grant-minutes Tests
    # =========================================================================

    async def test_grant_minutes_success(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test successful manual minute grant."""
        with patch("app.api.v1.admin.quota.UsageService") as mock_usage_service:
            mock_usage_record = MagicMock()
            mock_usage_record.usage_record_id = 12345

            mock_instance = MagicMock()
            mock_instance.grant_manual_minutes = AsyncMock(return_value=mock_usage_record)
            mock_usage_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post(
                    f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                    json={
                        "minutes": 60,
                        "reason": "Compensation for downtime",
                    },
                    headers=admin_headers,
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["usageRecordId"] == 12345
        assert data["userId"] == target_user.user_id
        assert data["minutes"] == 60
        assert data["recordType"] == "manual_grant"
        assert "grantedBy" in data

    async def test_grant_minutes_with_expiry(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test granting minutes with expiration date (a la carte style)."""
        expires_at = datetime.now(timezone.utc) + timedelta(days=30)

        with patch("app.api.v1.admin.quota.UsageService") as mock_usage_service:
            mock_usage_record = MagicMock()
            mock_usage_record.usage_record_id = 12346

            mock_instance = MagicMock()
            mock_instance.grant_manual_minutes = AsyncMock(return_value=mock_usage_record)
            mock_usage_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post(
                    f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                    json={
                        "minutes": 120,
                        "reason": "Bonus allocation",
                        "expires_at": expires_at.isoformat(),
                    },
                    headers=admin_headers,
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["minutes"] == 120
        assert data["expiresAt"] is not None

    async def test_grant_minutes_user_not_found(
        self, session, admin_headers: dict
    ):
        """Test granting minutes to non-existent user."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/admin/users/999999/grant-minutes",
                json={
                    "minutes": 60,
                    "reason": "Test grant",
                },
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    async def test_grant_minutes_unauthorized(
        self, session, target_user: User
    ):
        """Test granting minutes requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                json={
                    "minutes": 60,
                    "reason": "Test grant",
                },
            )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_grant_minutes_non_admin(
        self, session, user_headers: dict, target_user: User
    ):
        """Test granting minutes requires admin role."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                json={
                    "minutes": 60,
                    "reason": "Test grant",
                },
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    async def test_grant_minutes_missing_required_fields(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test granting minutes with missing required fields."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Missing minutes
            response = await client.post(
                f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                json={
                    "reason": "Test grant",
                },
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # =========================================================================
    # GET /api/v1/admin/users/usage/analytics Tests
    # =========================================================================

    async def test_get_usage_analytics_success(
        self, session, admin_headers: dict, usage_records: list[UsageRecord]
    ):
        """Test getting usage analytics."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "topConsumers" in data
        assert "quotaExhaustionRate" in data
        assert "totalTtsCostEstimateCents" in data
        assert "alacartePurchaseCount" in data
        assert "alacarteRevenueCents" in data

    async def test_get_usage_analytics_top_consumers(
        self, session, admin_headers: dict, usage_records: list[UsageRecord]
    ):
        """Test that top consumers are returned correctly."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        if len(data["topConsumers"]) > 0:
            consumer = data["topConsumers"][0]
            assert "userId" in consumer
            assert "email" in consumer
            assert "totalConsumedMinutes" in consumer
            assert "episodesGenerated" in consumer

    async def test_get_usage_analytics_unauthorized(self, session):
        """Test analytics requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/users/usage/analytics")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_get_usage_analytics_non_admin(
        self, session, user_headers: dict
    ):
        """Test analytics requires admin role."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    async def test_get_usage_analytics_empty(
        self, session, admin_headers: dict
    ):
        """Test analytics when no usage data exists."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["topConsumers"] == []
        assert data["totalTtsCostEstimateCents"] == 0
        assert data["alacartePurchaseCount"] == 0

    async def test_get_usage_analytics_cost_calculation(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test that TTS cost is calculated correctly."""
        # Create consumption records totaling 100 minutes
        now = datetime.now(timezone.utc)
        for i in range(5):
            record = UsageRecord(
                user_id=target_user.user_id,
                record_type="consumption",
                minutes=-20,  # 5 * 20 = 100 minutes
                episode_id=200 + i,
                created_at=now - timedelta(hours=i),
            )
            session.add(record)
        await session.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # 100 minutes * 2 cents = 200 cents
        assert data["totalTtsCostEstimateCents"] == 200

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_grant_zero_minutes(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test granting zero minutes (should be allowed or rejected based on validation)."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                json={
                    "minutes": 0,
                    "reason": "Test zero grant",
                },
                headers=admin_headers,
            )

        # Depending on validation, this could be 200 or 422
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]

    async def test_grant_negative_minutes(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test granting negative minutes (deduction)."""
        # This might be allowed for corrections
        with patch("app.api.v1.admin.quota.UsageService") as mock_usage_service:
            mock_usage_record = MagicMock()
            mock_usage_record.usage_record_id = 12347

            mock_instance = MagicMock()
            mock_instance.grant_manual_minutes = AsyncMock(return_value=mock_usage_record)
            mock_usage_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post(
                    f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                    json={
                        "minutes": -30,
                        "reason": "Correction for overallocation",
                    },
                    headers=admin_headers,
                )

        # Could be valid or validation error depending on business rules
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]

    async def test_grant_minutes_long_reason(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test granting with a long reason string."""
        long_reason = "A" * 1000  # 1000 character reason

        with patch("app.api.v1.admin.quota.UsageService") as mock_usage_service:
            mock_usage_record = MagicMock()
            mock_usage_record.usage_record_id = 12348

            mock_instance = MagicMock()
            mock_instance.grant_manual_minutes = AsyncMock(return_value=mock_usage_record)
            mock_usage_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post(
                    f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                    json={
                        "minutes": 60,
                        "reason": long_reason,
                    },
                    headers=admin_headers,
                )

        # Should either succeed or fail validation
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]

    async def test_analytics_with_multiple_users(
        self, session, admin_headers: dict, user_factory
    ):
        """Test analytics with multiple users consuming minutes."""
        now = datetime.now(timezone.utc)

        # Create multiple users with different consumption levels
        for i in range(3):
            user = await user_factory(email=f"consumer{i}@example.com")
            for j in range(i + 1):  # User 0 has 1 record, user 1 has 2, user 2 has 3
                record = UsageRecord(
                    user_id=user.user_id,
                    record_type="consumption",
                    minutes=-50,
                    episode_id=300 + (i * 10) + j,
                    created_at=now - timedelta(hours=j),
                )
                session.add(record)
        await session.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Should have top consumers
        assert len(data["topConsumers"]) > 0
        # Top consumers should be sorted by consumption (descending)
        if len(data["topConsumers"]) >= 2:
            assert (
                data["topConsumers"][0]["totalConsumedMinutes"]
                >= data["topConsumers"][1]["totalConsumedMinutes"]
            )

    async def test_grant_response_schema(
        self, session, admin_headers: dict, target_user: User
    ):
        """Test that grant response matches expected schema."""
        with patch("app.api.v1.admin.quota.UsageService") as mock_usage_service:
            mock_usage_record = MagicMock()
            mock_usage_record.usage_record_id = 12349

            mock_instance = MagicMock()
            mock_instance.grant_manual_minutes = AsyncMock(return_value=mock_usage_record)
            mock_usage_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post(
                    f"/api/v1/admin/users/{target_user.user_id}/grant-minutes",
                    json={
                        "minutes": 60,
                        "reason": "Test grant",
                    },
                    headers=admin_headers,
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify all expected fields (camelCase)
        assert "usageRecordId" in data
        assert "userId" in data
        assert "minutes" in data
        assert "recordType" in data
        assert "grantedBy" in data
        assert "reason" in data

    async def test_analytics_response_schema(
        self, session, admin_headers: dict
    ):
        """Test that analytics response matches expected schema."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/users/usage/analytics",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify all expected fields (camelCase)
        assert "topConsumers" in data
        assert "quotaExhaustionRate" in data
        assert "totalTtsCostEstimateCents" in data
        assert "alacartePurchaseCount" in data
        assert "alacarteRevenueCents" in data

        # Verify types
        assert isinstance(data["topConsumers"], list)
        assert isinstance(data["quotaExhaustionRate"], (int, float))
        assert isinstance(data["totalTtsCostEstimateCents"], int)
        assert isinstance(data["alacartePurchaseCount"], int)
        assert isinstance(data["alacarteRevenueCents"], int)

