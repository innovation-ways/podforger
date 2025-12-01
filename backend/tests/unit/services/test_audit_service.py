"""
Unit tests for AuditService.

Tests audit trail logging and retrieval functionality.
"""

import json
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.audit_service import AuditService


class TestAuditServiceInit:
    """Tests for AuditService initialization."""

    def test_init_stores_session(self):
        """Test that __init__ stores the session."""
        mock_session = AsyncMock()
        service = AuditService(mock_session)
        assert service.session is mock_session


class TestLogAction:
    """Tests for AuditService.log_action method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create AuditService with mock session."""
        return AuditService(mock_session)

    @pytest.mark.asyncio
    async def test_log_action_success_minimal(self, service, mock_session):
        """Test log_action with minimal required parameters."""
        # Setup mock to return log_id
        mock_result = MagicMock()
        mock_result.scalar.return_value = 123
        mock_session.execute.return_value = mock_result

        log_id = await service.log_action(
            action_type="user_login",
            success=True,
        )

        assert log_id == 123
        mock_session.execute.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_log_action_with_all_parameters(self, service, mock_session):
        """Test log_action with all parameters provided."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 456
        mock_session.execute.return_value = mock_result

        action_details = {"podcast_id": 1, "title": "Test Episode"}

        log_id = await service.log_action(
            action_type="episode_created",
            success=True,
            user_id=42,
            resource_type="episode",
            resource_id=100,
            action_details=action_details,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
        )

        assert log_id == 456

        # Verify execute was called with correct SQL params
        call_args = mock_session.execute.call_args
        params = call_args[0][1]  # Second positional arg is params dict

        assert params["user_id"] == 42
        assert params["action_type"] == "episode_created"
        assert params["resource_type"] == "episode"
        assert params["resource_id"] == 100
        assert params["ip_address"] == "192.168.1.1"
        assert params["user_agent"] == "Mozilla/5.0"
        assert params["success"] == 1  # Converted to int
        assert json.loads(params["action_details"]) == action_details

    @pytest.mark.asyncio
    async def test_log_action_failure(self, service, mock_session):
        """Test log_action with success=False and error_message."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 789
        mock_session.execute.return_value = mock_result

        log_id = await service.log_action(
            action_type="login_failed",
            success=False,
            user_id=99,
            error_message="Invalid credentials",
        )

        assert log_id == 789

        call_args = mock_session.execute.call_args
        params = call_args[0][1]

        assert params["success"] == 0  # False converted to 0
        assert params["error_message"] == "Invalid credentials"

    @pytest.mark.asyncio
    async def test_log_action_none_action_details(self, service, mock_session):
        """Test log_action with action_details=None."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 111
        mock_session.execute.return_value = mock_result

        await service.log_action(
            action_type="test_action",
            success=True,
            action_details=None,
        )

        call_args = mock_session.execute.call_args
        params = call_args[0][1]

        assert params["action_details"] is None

    @pytest.mark.asyncio
    async def test_log_action_empty_action_details(self, service, mock_session):
        """Test log_action with empty action_details dict."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 222
        mock_session.execute.return_value = mock_result

        await service.log_action(
            action_type="test_action",
            success=True,
            action_details={},
        )

        call_args = mock_session.execute.call_args
        params = call_args[0][1]

        assert params["action_details"] == "{}"


class TestGetAuditLogs:
    """Tests for AuditService.get_audit_logs method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create AuditService with mock session."""
        return AuditService(mock_session)

    def _create_mock_row(
        self,
        log_id=1,
        user_id=None,
        action_type="test",
        resource_type=None,
        resource_id=None,
        action_details=None,
        ip_address=None,
        user_agent=None,
        success=1,
        error_message=None,
        created_date=None,
    ):
        """Helper to create mock audit log row."""
        row = MagicMock()
        row.log_id = log_id
        row.user_id = user_id
        row.action_type = action_type
        row.resource_type = resource_type
        row.resource_id = resource_id
        row.action_details = action_details
        row.ip_address = ip_address
        row.user_agent = user_agent
        row.success = success
        row.error_message = error_message
        row.created_date = created_date or datetime.now(timezone.utc)
        return row

    @pytest.mark.asyncio
    async def test_get_audit_logs_no_filters(self, service, mock_session):
        """Test get_audit_logs with no filters returns all logs."""
        mock_rows = [
            self._create_mock_row(log_id=1, action_type="login"),
            self._create_mock_row(log_id=2, action_type="logout"),
        ]
        mock_result = MagicMock()
        mock_result.fetchall.return_value = mock_rows
        mock_session.execute.return_value = mock_result

        logs = await service.get_audit_logs()

        assert len(logs) == 2
        assert logs[0]["log_id"] == 1
        assert logs[0]["action_type"] == "login"
        assert logs[1]["log_id"] == 2
        assert logs[1]["action_type"] == "logout"

    @pytest.mark.asyncio
    async def test_get_audit_logs_filter_by_user_id(self, service, mock_session):
        """Test get_audit_logs filters by user_id."""
        mock_rows = [self._create_mock_row(log_id=1, user_id=42)]
        mock_result = MagicMock()
        mock_result.fetchall.return_value = mock_rows
        mock_session.execute.return_value = mock_result

        logs = await service.get_audit_logs(user_id=42)

        assert len(logs) == 1
        # Verify user_id filter was included in query
        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["user_id"] == 42

    @pytest.mark.asyncio
    async def test_get_audit_logs_filter_by_resource(self, service, mock_session):
        """Test get_audit_logs filters by resource_type and resource_id."""
        mock_rows = [
            self._create_mock_row(
                log_id=1, resource_type="episode", resource_id=100
            )
        ]
        mock_result = MagicMock()
        mock_result.fetchall.return_value = mock_rows
        mock_session.execute.return_value = mock_result

        logs = await service.get_audit_logs(
            resource_type="episode", resource_id=100
        )

        assert len(logs) == 1
        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["resource_type"] == "episode"
        assert params["resource_id"] == 100

    @pytest.mark.asyncio
    async def test_get_audit_logs_filter_by_action_type(self, service, mock_session):
        """Test get_audit_logs filters by action_type."""
        mock_rows = [self._create_mock_row(log_id=1, action_type="user_login")]
        mock_result = MagicMock()
        mock_result.fetchall.return_value = mock_rows
        mock_session.execute.return_value = mock_result

        logs = await service.get_audit_logs(action_type="user_login")

        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["action_type"] == "user_login"

    @pytest.mark.asyncio
    async def test_get_audit_logs_filter_by_date_range(self, service, mock_session):
        """Test get_audit_logs filters by start_date and end_date."""
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        end = datetime(2025, 1, 31, tzinfo=timezone.utc)

        mock_result = MagicMock()
        mock_result.fetchall.return_value = []
        mock_session.execute.return_value = mock_result

        await service.get_audit_logs(start_date=start, end_date=end)

        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["start_date"] == start
        assert params["end_date"] == end

    @pytest.mark.asyncio
    async def test_get_audit_logs_pagination(self, service, mock_session):
        """Test get_audit_logs respects limit and offset."""
        mock_result = MagicMock()
        mock_result.fetchall.return_value = []
        mock_session.execute.return_value = mock_result

        await service.get_audit_logs(limit=50, offset=100)

        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["limit"] == 50
        assert params["offset"] == 100

    @pytest.mark.asyncio
    async def test_get_audit_logs_default_pagination(self, service, mock_session):
        """Test get_audit_logs uses default limit=100 and offset=0."""
        mock_result = MagicMock()
        mock_result.fetchall.return_value = []
        mock_session.execute.return_value = mock_result

        await service.get_audit_logs()

        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["limit"] == 100
        assert params["offset"] == 0

    @pytest.mark.asyncio
    async def test_get_audit_logs_empty_result(self, service, mock_session):
        """Test get_audit_logs returns empty list when no logs found."""
        mock_result = MagicMock()
        mock_result.fetchall.return_value = []
        mock_session.execute.return_value = mock_result

        logs = await service.get_audit_logs()

        assert logs == []

    @pytest.mark.asyncio
    async def test_get_audit_logs_converts_success_to_bool(self, service, mock_session):
        """Test that success field is converted from int to bool."""
        mock_rows = [
            self._create_mock_row(log_id=1, success=1),
            self._create_mock_row(log_id=2, success=0),
        ]
        mock_result = MagicMock()
        mock_result.fetchall.return_value = mock_rows
        mock_session.execute.return_value = mock_result

        logs = await service.get_audit_logs()

        assert logs[0]["success"] is True
        assert logs[1]["success"] is False

    @pytest.mark.asyncio
    async def test_get_audit_logs_multiple_filters(self, service, mock_session):
        """Test get_audit_logs with multiple filters combined."""
        mock_result = MagicMock()
        mock_result.fetchall.return_value = []
        mock_session.execute.return_value = mock_result

        await service.get_audit_logs(
            user_id=42,
            resource_type="podcast",
            action_type="podcast_created",
        )

        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert params["user_id"] == 42
        assert params["resource_type"] == "podcast"
        assert params["action_type"] == "podcast_created"

        # Verify WHERE clause contains all conditions
        query_text = str(call_args[0][0])
        assert "user_id = :user_id" in query_text
        assert "resource_type = :resource_type" in query_text
        assert "action_type = :action_type" in query_text
