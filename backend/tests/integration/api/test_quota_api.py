"""
Integration tests for Quota API endpoints.

Tests quota checking, usage tracking, and balance endpoints.
"""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock, AsyncMock
from httpx import AsyncClient, ASGITransport

from fastapi import status

from app.main import app
from app.models.billing import UsageRecord

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestQuotaAPI:
    """Tests for Quota API endpoints."""

    @pytest.fixture
    def auth_headers(self, jwt_token) -> dict:
        """Create authentication headers."""
        return {"Authorization": f"Bearer {jwt_token}"}

    @pytest.fixture
    def mock_quota_balance(self) -> dict:
        """Create mock quota balance data."""
        return {
            "monthly_quota": 240,
            "monthly_used": 120,
            "monthly_remaining": 120,
            "alacarte_balance": 60,
            "total_available": 180,
            "billing_period_start": datetime.now(timezone.utc).replace(day=1),
            "billing_period_end": datetime.now(timezone.utc).replace(day=1) + timedelta(days=30),
        }

    @pytest.fixture
    async def usage_records(self, session, authenticated_user) -> list[UsageRecord]:
        """Create sample usage records for testing."""
        records = []
        for i in range(5):
            record = UsageRecord(
                user_id=authenticated_user.user_id,
                record_type="consumption",
                minutes=-30,
                episode_id=100 + i,
                description=f"Episode generation: Test Episode {i + 1}",
                created_at=datetime.now(timezone.utc) - timedelta(days=i),
            )
            session.add(record)
            records.append(record)
        await session.commit()
        for r in records:
            await session.refresh(r)
        return records

    @pytest.fixture
    async def expiring_records(self, session, authenticated_user) -> list[UsageRecord]:
        """Create sample expiring alacarte records."""
        records = []
        now = datetime.now(timezone.utc)
        # Record expiring in 5 days
        record1 = UsageRecord(
            user_id=authenticated_user.user_id,
            record_type="alacarte_purchase",
            minutes=60,
            description="Purchased 60 minutes",
            expires_at=now + timedelta(days=5),
            created_at=now - timedelta(days=10),
        )
        # Record expiring in 15 days
        record2 = UsageRecord(
            user_id=authenticated_user.user_id,
            record_type="alacarte_purchase",
            minutes=30,
            description="Purchased 30 minutes",
            expires_at=now + timedelta(days=15),
            created_at=now - timedelta(days=5),
        )
        session.add(record1)
        session.add(record2)
        records = [record1, record2]
        await session.commit()
        for r in records:
            await session.refresh(r)
        return records

    # =========================================================================
    # GET /api/v1/quota/check Tests
    # =========================================================================

    async def test_check_quota_allowed(
        self, session, auth_headers: dict
    ):
        """Test quota check when user has sufficient quota."""
        with patch("app.api.v1.quota.QuotaService") as mock_quota_service:
            mock_instance = MagicMock()
            mock_instance.can_generate_episode = AsyncMock(return_value={
                "allowed": True,
                "will_use_alacarte": False,
                "remaining_monthly_minutes": 120,
                "remaining_alacarte_minutes": 60,
                "reason": None,
            })
            mock_quota_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    "/api/v1/quota/check",
                    params={"duration": 30},
                    headers=auth_headers,
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["allowed"] is True
        assert data["willUseAlacarte"] is False
        assert data["remainingMonthlyMinutes"] == 120

    async def test_check_quota_uses_alacarte(
        self, session, auth_headers: dict
    ):
        """Test quota check when monthly quota exhausted but alacarte available."""
        with patch("app.api.v1.quota.QuotaService") as mock_quota_service:
            mock_instance = MagicMock()
            mock_instance.can_generate_episode = AsyncMock(return_value={
                "allowed": True,
                "will_use_alacarte": True,
                "remaining_monthly_minutes": 0,
                "remaining_alacarte_minutes": 60,
                "reason": None,
            })
            mock_quota_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    "/api/v1/quota/check",
                    params={"duration": 30},
                    headers=auth_headers,
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["allowed"] is True
        assert data["willUseAlacarte"] is True
        assert data["remainingMonthlyMinutes"] == 0

    async def test_check_quota_denied(
        self, session, auth_headers: dict
    ):
        """Test quota check when insufficient quota."""
        with patch("app.api.v1.quota.QuotaService") as mock_quota_service:
            mock_instance = MagicMock()
            mock_instance.can_generate_episode = AsyncMock(return_value={
                "allowed": False,
                "will_use_alacarte": False,
                "remaining_monthly_minutes": 10,
                "remaining_alacarte_minutes": 0,
                "reason": "Insufficient quota: requested 30 minutes, available 10 minutes",
            })
            mock_quota_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    "/api/v1/quota/check",
                    params={"duration": 30},
                    headers=auth_headers,
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["allowed"] is False
        assert "Insufficient quota" in data["reason"]

    async def test_check_quota_invalid_duration(
        self, session, auth_headers: dict
    ):
        """Test quota check with invalid duration."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Duration below minimum
            response = await client.get(
                "/api/v1/quota/check",
                params={"duration": 0},
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_check_quota_duration_too_high(
        self, session, auth_headers: dict
    ):
        """Test quota check with duration exceeding maximum."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/quota/check",
                params={"duration": 150},  # > 120 max
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_check_quota_unauthorized(self, session):
        """Test quota check requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/quota/check",
                params={"duration": 30},
            )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # =========================================================================
    # GET /api/v1/users/me/usage Tests
    # =========================================================================

    async def test_get_my_usage_success(
        self, session, auth_headers: dict, mock_quota_balance: dict
    ):
        """Test getting user's usage summary."""
        with patch("app.api.v1.quota.TierService") as mock_tier_service:
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_tier_instance = MagicMock()
                mock_tier_instance.get_user_tier = AsyncMock(return_value="pro")
                mock_tier_service.return_value = mock_tier_instance

                mock_usage_instance = MagicMock()
                mock_usage_instance.get_quota_balance = AsyncMock(return_value=mock_quota_balance)
                mock_usage_service.return_value = mock_usage_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/usage",
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["tier"] == "pro"
        assert data["monthlyQuota"] == 240
        assert data["monthlyUsed"] == 120
        assert data["monthlyRemaining"] == 120
        assert data["alacarteBalance"] == 60
        assert data["totalAvailable"] == 180
        assert data["percentageUsed"] == 50.0
        assert "billingPeriod" in data

    async def test_get_my_usage_zero_quota(
        self, session, auth_headers: dict
    ):
        """Test usage summary when user has zero quota."""
        zero_balance = {
            "monthly_quota": 0,
            "monthly_used": 0,
            "monthly_remaining": 0,
            "alacarte_balance": 0,
            "total_available": 0,
            "billing_period_start": datetime.now(timezone.utc),
            "billing_period_end": datetime.now(timezone.utc) + timedelta(days=30),
        }

        with patch("app.api.v1.quota.TierService") as mock_tier_service:
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_tier_instance = MagicMock()
                mock_tier_instance.get_user_tier = AsyncMock(return_value="free")
                mock_tier_service.return_value = mock_tier_instance

                mock_usage_instance = MagicMock()
                mock_usage_instance.get_quota_balance = AsyncMock(return_value=zero_balance)
                mock_usage_service.return_value = mock_usage_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/usage",
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["percentageUsed"] == 0  # Avoid division by zero

    async def test_get_my_usage_unauthorized(self, session):
        """Test usage summary requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/users/me/usage")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # =========================================================================
    # GET /api/v1/users/me/usage/history Tests
    # =========================================================================

    async def test_get_consumption_history_success(
        self, session, auth_headers: dict, usage_records: list[UsageRecord]
    ):
        """Test getting consumption history."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/users/me/usage/history",
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "records" in data
        assert "totalCount" in data
        assert data["totalCount"] == 5
        assert len(data["records"]) <= 20  # Default limit

    async def test_get_consumption_history_pagination(
        self, session, auth_headers: dict, usage_records: list[UsageRecord]
    ):
        """Test consumption history pagination."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/users/me/usage/history",
                params={"limit": 2, "offset": 1},
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["limit"] == 2
        assert data["offset"] == 1
        assert len(data["records"]) <= 2

    async def test_get_consumption_history_empty(
        self, session, auth_headers: dict
    ):
        """Test consumption history when no records exist."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/users/me/usage/history",
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["records"] == []
        assert data["totalCount"] == 0

    async def test_get_consumption_history_invalid_limit(
        self, session, auth_headers: dict
    ):
        """Test consumption history with invalid limit."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/users/me/usage/history",
                params={"limit": 200},  # > 100 max
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # =========================================================================
    # GET /api/v1/users/me/quota/balance Tests
    # =========================================================================

    async def test_get_quota_balance_success(
        self, session, auth_headers: dict, mock_quota_balance: dict
    ):
        """Test getting quota balance details."""
        with patch("app.api.v1.quota.TierService"):
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_instance = MagicMock()
                mock_instance.get_quota_balance = AsyncMock(return_value=mock_quota_balance)
                mock_usage_service.return_value = mock_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/quota/balance",
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["monthlyQuota"] == 240
        assert data["monthlyUsed"] == 120
        assert data["monthlyRemaining"] == 120
        assert data["alacarteBalance"] == 60
        assert data["totalAvailable"] == 180
        assert "billingPeriodStart" in data
        assert "billingPeriodEnd" in data

    async def test_get_quota_balance_unauthorized(self, session):
        """Test quota balance requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/users/me/quota/balance")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # =========================================================================
    # GET /api/v1/users/me/quota/expiring Tests
    # =========================================================================

    async def test_get_expiring_minutes_success(
        self, session, auth_headers: dict
    ):
        """Test getting expiring alacarte minutes."""
        now = datetime.now(timezone.utc)
        expiring_data = {
            "expiring_soon": [
                {
                    "usage_record_id": 123,
                    "minutes": 60,
                    "expires_at": now + timedelta(days=5),
                    "days_until_expiry": 5,
                    "description": "Purchased 60 minutes",
                },
            ],
            "total_expiring_minutes": 60,
        }

        with patch("app.api.v1.quota.TierService"):
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_instance = MagicMock()
                mock_instance.get_expiring_minutes = AsyncMock(return_value=expiring_data)
                mock_usage_service.return_value = mock_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/quota/expiring",
                        params={"days": 30},
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "expiringSoon" in data
        assert "totalExpiringMinutes" in data
        assert data["totalExpiringMinutes"] == 60
        assert len(data["expiringSoon"]) == 1

    async def test_get_expiring_minutes_custom_days(
        self, session, auth_headers: dict
    ):
        """Test getting expiring minutes with custom day range."""
        with patch("app.api.v1.quota.TierService"):
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_instance = MagicMock()
                mock_instance.get_expiring_minutes = AsyncMock(return_value={
                    "expiring_soon": [],
                    "total_expiring_minutes": 0,
                })
                mock_usage_service.return_value = mock_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/quota/expiring",
                        params={"days": 7},
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK

    async def test_get_expiring_minutes_invalid_days(
        self, session, auth_headers: dict
    ):
        """Test expiring minutes with invalid days parameter."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Below minimum
            response = await client.get(
                "/api/v1/users/me/quota/expiring",
                params={"days": 0},
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_get_expiring_minutes_days_too_high(
        self, session, auth_headers: dict
    ):
        """Test expiring minutes with days exceeding maximum."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/users/me/quota/expiring",
                params={"days": 100},  # > 90 max
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_get_expiring_minutes_none_expiring(
        self, session, auth_headers: dict
    ):
        """Test when no minutes are expiring."""
        with patch("app.api.v1.quota.TierService"):
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_instance = MagicMock()
                mock_instance.get_expiring_minutes = AsyncMock(return_value={
                    "expiring_soon": [],
                    "total_expiring_minutes": 0,
                })
                mock_usage_service.return_value = mock_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/quota/expiring",
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["expiringSoon"] == []
        assert data["totalExpiringMinutes"] == 0

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_quota_check_boundary_duration(
        self, session, auth_headers: dict
    ):
        """Test quota check at boundary duration values."""
        with patch("app.api.v1.quota.QuotaService") as mock_quota_service:
            mock_instance = MagicMock()
            mock_instance.can_generate_episode = AsyncMock(return_value={
                "allowed": True,
                "will_use_alacarte": False,
                "remaining_monthly_minutes": 120,
                "remaining_alacarte_minutes": 0,
                "reason": None,
            })
            mock_quota_service.return_value = mock_instance

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                # Minimum duration (1 minute)
                response = await client.get(
                    "/api/v1/quota/check",
                    params={"duration": 1},
                    headers=auth_headers,
                )
                assert response.status_code == status.HTTP_200_OK

                # Maximum duration (120 minutes)
                response = await client.get(
                    "/api/v1/quota/check",
                    params={"duration": 120},
                    headers=auth_headers,
                )
                assert response.status_code == status.HTTP_200_OK

    async def test_consumption_history_record_schema(
        self, session, auth_headers: dict, usage_records: list[UsageRecord]
    ):
        """Test that consumption history records have correct schema."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/users/me/usage/history",
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        if len(data["records"]) > 0:
            record = data["records"][0]
            assert "usageRecordId" in record
            assert "episodeId" in record
            assert "minutes" in record
            assert "description" in record
            assert "createdAt" in record

    async def test_expiring_minute_record_schema(
        self, session, auth_headers: dict
    ):
        """Test that expiring minute records have correct schema."""
        now = datetime.now(timezone.utc)
        expiring_data = {
            "expiring_soon": [
                {
                    "usage_record_id": 123,
                    "minutes": 60,
                    "expires_at": now + timedelta(days=5),
                    "days_until_expiry": 5,
                    "description": "Purchased 60 minutes",
                },
            ],
            "total_expiring_minutes": 60,
        }

        with patch("app.api.v1.quota.TierService"):
            with patch("app.api.v1.quota.UsageService") as mock_usage_service:
                mock_instance = MagicMock()
                mock_instance.get_expiring_minutes = AsyncMock(return_value=expiring_data)
                mock_usage_service.return_value = mock_instance

                async with AsyncClient(
                    transport=ASGITransport(app=app),
                    base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/users/me/quota/expiring",
                        headers=auth_headers,
                    )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        if len(data["expiringSoon"]) > 0:
            record = data["expiringSoon"][0]
            assert "usageRecordId" in record
            assert "minutes" in record
            assert "expiresAt" in record
            assert "daysUntilExpiry" in record
            assert "description" in record

