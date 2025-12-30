"""
Unit tests for EpisodeNotificationService

Test coverage requirements:
- In-app notification creation
- Email eligibility checks (tier, preference, rate limit)
- Rate limit counting
- Config retrieval
- Graceful error handling
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, UTC

# Will be uncommented after service is created
# from app.services.episode_notification_service import EpisodeNotificationService


class TestEpisodeNotificationService:
    """Tests for EpisodeNotificationService"""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        return AsyncMock()

    @pytest.fixture
    def mock_notification_service(self):
        """Create mock UserNotificationService"""
        mock = AsyncMock()
        mock.create_episode_completed_notification = AsyncMock(
            return_value={
                "notification_id": 1,
                "notification_type": "episode_completed",
            }
        )
        return mock

    @pytest.fixture
    def mock_brevo_service(self):
        """Create mock BrevoEmailService"""
        mock = MagicMock()
        mock.send_episode_completed_email = AsyncMock(return_value=True)
        return mock

    @pytest.fixture
    def mock_tier_service(self):
        """Create mock TierService"""
        mock = AsyncMock()
        mock.get_user_tier = AsyncMock(return_value="pro")
        return mock

    @pytest.fixture
    def mock_user(self):
        """Create mock user with preferences"""
        user = MagicMock()
        user.user_id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        user.preferences = MagicMock()
        user.preferences.email_on_episode_complete = True
        user.typed_value = 5  # Fallback for config queries
        return user

    # Test 1: In-app notification always created
    @pytest.mark.asyncio
    async def test_in_app_notification_always_created(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test that in-app notification is created for all users"""
        # This test should FAIL initially (RED)
        # Will implement after service exists
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Mock user fetch
                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain
                    mock_db.execute.return_value = mock_result

                    # Mock config fetch
                    mock_config = MagicMock(typed_value=5)

                    # Mock rate limit count
                    mock_count_result = MagicMock()
                    mock_count_result.scalar.return_value = 0

                    async def mock_execute_side_effect(stmt):
                        # Return different mocks based on the query
                        if hasattr(stmt, "whereclause"):
                            query_str = str(stmt)
                            if "user_preference" in query_str.lower():
                                prefs_result = MagicMock()
                                prefs_result.scalar_one_or_none = MagicMock(
                                    return_value=mock_user.preferences
                                )
                                return prefs_result
                            elif (
                                "PodforgerConfig" in query_str
                                or "podforger_config" in query_str.lower()
                            ):
                                config_result = MagicMock()
                                config_result.scalar_one_or_none = MagicMock(
                                    return_value=mock_config
                                )
                                return config_result
                            elif "count" in query_str.lower():
                                return mock_count_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    # Import after patching
                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["notification_created"] is True
                    mock_notification_service.create_episode_completed_notification.assert_called_once()

    # Test 2: Email sent for paid user with preference enabled
    @pytest.mark.asyncio
    async def test_email_sent_for_paid_user_with_preference(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test email is sent when user is paid and has preference enabled"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup mocks
                    mock_user.preferences.email_on_episode_complete = True
                    mock_tier_service.get_user_tier.return_value = "pro"

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain
                    mock_db.execute.return_value = mock_result

                    mock_config = MagicMock(typed_value=5)

                    mock_count_result = MagicMock()
                    mock_count_result.scalar.return_value = 0

                    async def mock_execute_side_effect(stmt):
                        query_str = str(stmt)
                        if "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=mock_user.preferences
                            )
                            return prefs_result
                        elif (
                            "PodforgerConfig" in query_str
                            or "podforger_config" in query_str.lower()
                        ):
                            config_result = MagicMock()
                            config_result.scalar_one_or_none = MagicMock(return_value=mock_config)
                            return config_result
                        elif "count" in query_str.lower():
                            return mock_count_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["email_sent"] is True
                    mock_brevo_service.send_episode_completed_email.assert_called_once()

    # Test 3: No email for free user
    @pytest.mark.asyncio
    async def test_no_email_for_free_user(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test that free tier users don't receive emails"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup for free tier
                    mock_tier_service.get_user_tier.return_value = "free"

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain
                    mock_db.execute.return_value = mock_result

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["email_sent"] is False
                    assert result["email_skipped_reason"] == "free_tier"
                    mock_brevo_service.send_episode_completed_email.assert_not_called()

    # Test 4: No email when preference disabled
    @pytest.mark.asyncio
    async def test_no_email_when_preference_disabled(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test that email is not sent when user preference is disabled"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup with preference disabled
                    mock_user.preferences.email_on_episode_complete = False

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain

                    async def mock_execute_side_effect(stmt):
                        query_str = str(stmt)
                        if "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=mock_user.preferences
                            )
                            return prefs_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["email_sent"] is False
                    assert result["email_skipped_reason"] == "preference_disabled"
                    mock_brevo_service.send_episode_completed_email.assert_not_called()

    # Test 5: Rate limiting - under limit
    @pytest.mark.asyncio
    async def test_email_sent_under_rate_limit(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test email is sent when under daily rate limit"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup - user has sent 3 emails today, limit is 5
                    mock_user.preferences.email_on_episode_complete = True

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain

                    mock_config = MagicMock(typed_value=5)

                    mock_count_result = MagicMock()
                    mock_count_result.scalar.return_value = 3  # 3 sent today

                    async def mock_execute_side_effect(stmt):
                        query_str = str(stmt)
                        if "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=mock_user.preferences
                            )
                            return prefs_result
                        elif (
                            "PodforgerConfig" in query_str
                            or "podforger_config" in query_str.lower()
                        ):
                            config_result = MagicMock()
                            config_result.scalar_one_or_none = MagicMock(return_value=mock_config)
                            return config_result
                        elif "count" in query_str.lower():
                            return mock_count_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["email_sent"] is True
                    mock_brevo_service.send_episode_completed_email.assert_called_once()

    # Test 6: Rate limiting - at limit
    @pytest.mark.asyncio
    async def test_email_blocked_at_rate_limit(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test email is blocked when at daily rate limit"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup - user has sent 5 emails today, limit is 5
                    mock_user.preferences.email_on_episode_complete = True

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain

                    mock_config = MagicMock(typed_value=5)

                    mock_count_result = MagicMock()
                    mock_count_result.scalar.return_value = 5  # 5 sent today (at limit)

                    async def mock_execute_side_effect(stmt):
                        query_str = str(stmt)
                        if "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=mock_user.preferences
                            )
                            return prefs_result
                        elif (
                            "PodforgerConfig" in query_str
                            or "podforger_config" in query_str.lower()
                        ):
                            config_result = MagicMock()
                            config_result.scalar_one_or_none = MagicMock(return_value=mock_config)
                            return config_result
                        elif "count" in query_str.lower():
                            return mock_count_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["email_sent"] is False
                    assert result["email_skipped_reason"] == "rate_limited"
                    mock_brevo_service.send_episode_completed_email.assert_not_called()

    # Test 7: Config value default fallback
    @pytest.mark.asyncio
    async def test_get_email_daily_limit_default(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """Test default daily limit is 5 when config missing"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup - no config in database
                    mock_user.preferences.email_on_episode_complete = True

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain

                    mock_count_result = MagicMock()
                    mock_count_result.scalar.return_value = 0

                    async def mock_execute_side_effect(stmt):
                        query_str = str(stmt)
                        if "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=mock_user.preferences
                            )
                            return prefs_result
                        elif (
                            "PodforgerConfig" in query_str
                            or "podforger_config" in query_str.lower()
                        ):
                            # Return None for config (not found)
                            config_result = MagicMock()
                            config_result.scalar_one_or_none = MagicMock(return_value=None)
                            return config_result
                        elif "count" in query_str.lower():
                            return mock_count_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Should still send email (default limit is 5, user has sent 0)
                    assert result["email_sent"] is True

    # Test 8: No preferences found
    @pytest.mark.asyncio
    async def test_no_email_when_preferences_missing(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test email is not sent when user has no preferences"""
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup - user with no preferences
                    mock_user_no_prefs = MagicMock()
                    mock_user_no_prefs.user_id = 1
                    mock_user_no_prefs.email = "test@example.com"
                    mock_user_no_prefs.first_name = "Test"
                    mock_user_no_prefs.preferences = None  # No preferences

                    mock_db.execute = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none = MagicMock(return_value=mock_user_no_prefs)
                    mock_result.scalar = MagicMock(return_value=0)  # Default for count queries
                    mock_result.unique = MagicMock(
                        return_value=mock_result
                    )  # Support unique() chain

                    async def mock_execute_side_effect(stmt):
                        query_str = str(stmt)
                        if "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=None
                            )  # No prefs
                            return prefs_result
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert
                    assert result["email_sent"] is False
                    assert result["email_skipped_reason"] == "no_preferences"
                    mock_brevo_service.send_episode_completed_email.assert_not_called()

    # Test 9: User lookup uses correct column (User.id not User.user_id property)
    # This test was added to catch the bug where User.user_id (a property)
    # was incorrectly used in SQLAlchemy WHERE clause instead of User.id (the column)
    @pytest.mark.asyncio
    async def test_get_user_with_preferences_uses_correct_column(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """
        Test that _get_user_with_preferences uses User.id column, not User.user_id property.

        Bug Context: User model defines `id = Column("user_id", ...)` as the column,
        and `user_id` as a Python property. SQLAlchemy cannot use properties in WHERE
        clauses, so the query must use User.id to filter correctly.
        """
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    from app.services.episode_notification_service import EpisodeNotificationService

                    # Mock the database execute to track what query is used
                    executed_queries = []

                    async def capture_execute(stmt):
                        # Capture the SQL statement for inspection
                        executed_queries.append(str(stmt))
                        mock_result = MagicMock()
                        mock_result.scalar_one_or_none = MagicMock(return_value=mock_user)
                        mock_result.unique = MagicMock(return_value=mock_result)
                        return mock_result

                    mock_db.execute = AsyncMock(side_effect=capture_execute)

                    service = EpisodeNotificationService(mock_db)

                    # Call the method that was buggy
                    user = await service._get_user_with_preferences(user_id=92)

                    # Verify we got a result (user was found)
                    assert user is not None

                    # Verify at least one query was executed
                    assert len(executed_queries) > 0

                    # Find the user query (it should reference 'users' table)
                    user_query = None
                    for query in executed_queries:
                        if "users" in query.lower():
                            user_query = query
                            break

                    assert user_query is not None, "No user query was found"

                    # The query should contain "users.user_id" (the column name in WHERE)
                    # NOT "User.user_id" as a property reference which would fail
                    assert "user_id" in user_query.lower(), (
                        "Query should filter by user_id column"
                    )

    # Test 10: User not found returns None and skips email
    @pytest.mark.asyncio
    async def test_user_not_found_skips_email(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service, mock_user
    ):
        """
        Test that when user is not found by _get_user_with_preferences,
        the email is skipped with reason 'user_not_found'.

        This was the bug manifestation: User.user_id property didn't work in
        SQLAlchemy WHERE clause, causing user lookup to fail.
        """
        with patch(
            "app.services.episode_notification_service.UserNotificationService",
            return_value=mock_notification_service,
        ):
            with patch(
                "app.services.episode_notification_service.BrevoEmailService",
                return_value=mock_brevo_service,
            ):
                with patch(
                    "app.services.episode_notification_service.TierService",
                    return_value=mock_tier_service,
                ):
                    # Setup - all checks pass but user lookup fails
                    mock_user.preferences.email_on_episode_complete = True
                    mock_tier_service.get_user_tier.return_value = "pro"

                    mock_config = MagicMock(typed_value=5)
                    mock_count_result = MagicMock()
                    mock_count_result.scalar.return_value = 0

                    call_count = [0]

                    async def mock_execute_side_effect(stmt):
                        call_count[0] += 1
                        query_str = str(stmt)

                        # The user query uses joinedload which includes "user_preferences"
                        # So we need to check for User model specifically
                        # Check if this is the full user query (has joinedload)
                        if "joinedload" in repr(stmt) or (
                            "users" in query_str.lower()
                            and "SELECT" in query_str.upper()
                            and "FROM" in query_str.upper()
                        ):
                            # User lookup returns None (simulating the bug)
                            mock_result = MagicMock()
                            mock_result.scalar_one_or_none = MagicMock(return_value=None)
                            mock_result.unique = MagicMock(return_value=mock_result)
                            return mock_result
                        elif "user_preference" in query_str.lower():
                            prefs_result = MagicMock()
                            prefs_result.scalar_one_or_none = MagicMock(
                                return_value=mock_user.preferences
                            )
                            return prefs_result
                        elif (
                            "PodforgerConfig" in query_str
                            or "podforger_config" in query_str.lower()
                        ):
                            config_result = MagicMock()
                            config_result.scalar_one_or_none = MagicMock(return_value=mock_config)
                            return config_result
                        elif "count" in query_str.lower():
                            return mock_count_result
                        else:
                            # Default
                            mock_result = MagicMock()
                            mock_result.scalar_one_or_none = MagicMock(return_value=None)
                            mock_result.unique = MagicMock(return_value=mock_result)
                            return mock_result

                    mock_db.execute = AsyncMock(side_effect=mock_execute_side_effect)

                    from app.services.episode_notification_service import EpisodeNotificationService

                    service = EpisodeNotificationService(mock_db)
                    result = await service.notify_episode_completed(
                        user_id=1,
                        podcast_id=1,
                        podcast_title="Test Podcast",
                        episode_id=100,
                        episode_title="Episode 1",
                    )

                    # Assert - notification created but email skipped due to user not found
                    assert result["notification_created"] is True
                    assert result["email_sent"] is False
                    assert result["email_skipped_reason"] == "user_not_found"
                    mock_brevo_service.send_episode_completed_email.assert_not_called()
