"""Unit tests for core/feature_gates.py - Feature gate dependencies.

Tests FastAPI dependencies for tier-based access control, feature requirements,
and quota checks.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException


class TestRequireTier:
    """Tests for require_tier dependency factory."""

    def test_require_tier_returns_callable(self):
        """Test require_tier returns a callable dependency."""
        from app.core.feature_gates import require_tier

        dependency = require_tier("pro")
        assert callable(dependency)

    @pytest.mark.asyncio
    async def test_require_tier_allows_matching_tier(self):
        """Test require_tier allows user with matching tier."""
        from app.core.feature_gates import require_tier

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.get_user_tier = AsyncMock(return_value="pro")

            dependency = require_tier("pro")
            result = await dependency(current_user=mock_user, db=mock_db)

            assert result is mock_user

    @pytest.mark.asyncio
    async def test_require_tier_allows_higher_tier(self):
        """Test require_tier allows user with higher tier."""
        from app.core.feature_gates import require_tier

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.get_user_tier = AsyncMock(return_value="creator")

            dependency = require_tier("pro")
            result = await dependency(current_user=mock_user, db=mock_db)

            assert result is mock_user

    @pytest.mark.asyncio
    async def test_require_tier_denies_lower_tier(self):
        """Test require_tier denies user with lower tier."""
        from app.core.feature_gates import require_tier

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.get_user_tier = AsyncMock(return_value="free")

            dependency = require_tier("pro")

            with pytest.raises(HTTPException) as exc_info:
                await dependency(current_user=mock_user, db=mock_db)

            assert exc_info.value.status_code == 403
            assert exc_info.value.detail["error"] == "TIER_UPGRADE_REQUIRED"
            assert exc_info.value.detail["current_tier"] == "free"
            assert exc_info.value.detail["required_tier"] == "pro"

    @pytest.mark.asyncio
    async def test_require_tier_free_allows_all(self):
        """Test require_tier('free') allows all users."""
        from app.core.feature_gates import require_tier

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.get_user_tier = AsyncMock(return_value="free")

            dependency = require_tier("free")
            result = await dependency(current_user=mock_user, db=mock_db)

            assert result is mock_user


class TestRequireFeature:
    """Tests for require_feature dependency factory."""

    def test_require_feature_returns_callable(self):
        """Test require_feature returns a callable dependency."""
        from app.core.feature_gates import require_feature

        dependency = require_feature("has_analytics")
        assert callable(dependency)

    @pytest.mark.asyncio
    async def test_require_feature_allows_with_access(self):
        """Test require_feature allows user with feature access."""
        from app.core.feature_gates import require_feature

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.check_feature_access = AsyncMock(return_value=True)

            dependency = require_feature("has_analytics")
            result = await dependency(current_user=mock_user, db=mock_db)

            assert result is mock_user

    @pytest.mark.asyncio
    async def test_require_feature_denies_without_access(self):
        """Test require_feature denies user without feature access."""
        from app.core.feature_gates import require_feature

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.check_feature_access = AsyncMock(return_value=False)
            mock_tier_service.get_user_tier = AsyncMock(return_value="free")

            dependency = require_feature("has_analytics")

            with pytest.raises(HTTPException) as exc_info:
                await dependency(current_user=mock_user, db=mock_db)

            assert exc_info.value.status_code == 403
            assert exc_info.value.detail["error"] == "FEATURE_NOT_AVAILABLE"
            assert exc_info.value.detail["feature"] == "has_analytics"


class TestCheckQuota:
    """Tests for check_quota dependency factory."""

    def test_check_quota_returns_callable(self):
        """Test check_quota returns a callable dependency."""
        from app.core.feature_gates import check_quota

        dependency = check_quota("podcast_creation")
        assert callable(dependency)

    @pytest.mark.asyncio
    async def test_check_quota_allows_within_quota(self):
        """Test check_quota allows user within quota."""
        from app.core.feature_gates import check_quota

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with (
            patch("app.core.feature_gates.TierService") as MockTierService,
            patch("app.core.feature_gates.QuotaService") as MockQuotaService,
        ):
            mock_quota_service = MockQuotaService.return_value
            mock_quota_service.can_create_podcast = AsyncMock(
                return_value={"allowed": True, "current_count": 2, "max_allowed": 5}
            )

            dependency = check_quota("podcast_creation")
            result = await dependency(current_user=mock_user, db=mock_db)

            assert result is mock_user

    @pytest.mark.asyncio
    async def test_check_quota_denies_exceeded(self):
        """Test check_quota denies user with exceeded quota."""
        from app.core.feature_gates import check_quota

        mock_user = MagicMock()
        mock_user.id = 1

        mock_db = AsyncMock()

        with (
            patch("app.core.feature_gates.TierService") as MockTierService,
            patch("app.core.feature_gates.QuotaService") as MockQuotaService,
        ):
            mock_quota_service = MockQuotaService.return_value
            mock_quota_service.can_create_podcast = AsyncMock(
                return_value={
                    "allowed": False,
                    "reason": "Podcast limit reached",
                    "current_count": 5,
                    "max_allowed": 5,
                }
            )

            dependency = check_quota("podcast_creation")

            with pytest.raises(HTTPException) as exc_info:
                await dependency(current_user=mock_user, db=mock_db)

            assert exc_info.value.status_code == 403
            assert exc_info.value.detail["error"] == "QUOTA_EXCEEDED"


class TestCheckEpisodeQuota:
    """Tests for check_episode_quota helper function."""

    @pytest.mark.asyncio
    async def test_check_episode_quota_allows_valid_request(self):
        """Test check_episode_quota allows valid request."""
        from app.core.feature_gates import check_episode_quota

        mock_db = AsyncMock()

        with (
            patch("app.core.feature_gates.TierService") as MockTierService,
            patch("app.core.feature_gates.QuotaService") as MockQuotaService,
        ):
            mock_quota_service = MockQuotaService.return_value
            mock_quota_service.check_single_episode_limit = AsyncMock(
                return_value={"allowed": True, "processing_count": 0}
            )
            mock_quota_service.can_generate_episode = AsyncMock(
                return_value={
                    "allowed": True,
                    "remaining_monthly_minutes": 100,
                    "will_use_alacarte": False,
                }
            )

            result = await check_episode_quota(user_id=1, requested_duration_minutes=30, db=mock_db)

            assert result["allowed"] is True

    @pytest.mark.asyncio
    async def test_check_episode_quota_denies_single_episode_limit(self):
        """Test check_episode_quota denies when single episode limit violated."""
        from app.core.feature_gates import check_episode_quota

        mock_db = AsyncMock()

        with (
            patch("app.core.feature_gates.TierService") as MockTierService,
            patch("app.core.feature_gates.QuotaService") as MockQuotaService,
        ):
            mock_quota_service = MockQuotaService.return_value
            mock_quota_service.check_single_episode_limit = AsyncMock(
                return_value={
                    "allowed": False,
                    "reason": "Episode already processing",
                    "processing_count": 1,
                }
            )

            with pytest.raises(HTTPException) as exc_info:
                await check_episode_quota(user_id=1, requested_duration_minutes=30, db=mock_db)

            assert exc_info.value.status_code == 429
            assert exc_info.value.detail["error"] == "SINGLE_EPISODE_LIMIT"

    @pytest.mark.asyncio
    async def test_check_episode_quota_denies_quota_exceeded(self):
        """Test check_episode_quota denies when quota exceeded."""
        from app.core.feature_gates import check_episode_quota

        mock_db = AsyncMock()

        with (
            patch("app.core.feature_gates.TierService") as MockTierService,
            patch("app.core.feature_gates.QuotaService") as MockQuotaService,
        ):
            mock_quota_service = MockQuotaService.return_value
            mock_quota_service.check_single_episode_limit = AsyncMock(
                return_value={"allowed": True, "processing_count": 0}
            )
            mock_quota_service.can_generate_episode = AsyncMock(
                return_value={
                    "allowed": False,
                    "reason": "Monthly quota exhausted",
                    "remaining_monthly_minutes": 0,
                    "remaining_alacarte_minutes": 0,
                    "will_use_alacarte": False,
                }
            )

            with pytest.raises(HTTPException) as exc_info:
                await check_episode_quota(user_id=1, requested_duration_minutes=30, db=mock_db)

            assert exc_info.value.status_code == 402
            assert exc_info.value.detail["error"] == "QUOTA_EXCEEDED"


class TestTierHierarchy:
    """Tests for tier hierarchy logic."""

    @pytest.mark.asyncio
    async def test_tier_hierarchy_free_lowest(self):
        """Test free tier is lowest in hierarchy."""
        from app.core.feature_gates import require_tier

        mock_user = MagicMock()
        mock_user.id = 1
        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.get_user_tier = AsyncMock(return_value="free")

            # Free user cannot access pro features
            dependency = require_tier("pro")
            with pytest.raises(HTTPException):
                await dependency(current_user=mock_user, db=mock_db)

            # Free user cannot access creator features
            dependency = require_tier("creator")
            with pytest.raises(HTTPException):
                await dependency(current_user=mock_user, db=mock_db)

    @pytest.mark.asyncio
    async def test_tier_hierarchy_creator_highest(self):
        """Test creator tier is highest in hierarchy."""
        from app.core.feature_gates import require_tier

        mock_user = MagicMock()
        mock_user.id = 1
        mock_db = AsyncMock()

        with patch("app.core.feature_gates.TierService") as MockTierService:
            mock_tier_service = MockTierService.return_value
            mock_tier_service.get_user_tier = AsyncMock(return_value="creator")

            # Creator can access all tiers
            for tier in ["free", "pro", "creator"]:
                dependency = require_tier(tier)
                result = await dependency(current_user=mock_user, db=mock_db)
                assert result is mock_user
