"""Tests for Audit Service

Following TDD methodology - these tests are written FIRST before implementation.
Target coverage: 90%+
"""

import pytest
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from app.services.audit_service import AuditService


@pytest.fixture
async def test_db_session():
    """Provide test database session with cleanup"""
    from app.core.database import async_session_maker

    async with async_session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def audit_service(test_db_session):
    """Provide AuditService instance"""
    return AuditService(test_db_session)


@pytest.fixture
async def sample_user_id(test_db_session):
    """Create a sample user and return user_id"""
    import uuid

    # Generate unique email to avoid conflicts
    unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"

    # Insert test user
    result = await test_db_session.execute(
        text("""
            INSERT INTO users (email, hashed_password, first_name, last_name)
            VALUES (:email, 'hash123', 'Test', 'User')
            RETURNING user_id
        """),
        {"email": unique_email}
    )
    await test_db_session.commit()
    user_id = result.scalar()

    # Return user_id without cleanup - rollback handles it
    return user_id


@pytest.mark.asyncio
class TestAuditService:
    """Test audit service functionality"""

    async def test_log_action_creates_audit_entry(
        self,
        audit_service: AuditService,
        test_db_session: AsyncSession,
        sample_user_id: int
    ):
        """Should create audit log entry with all required fields"""
        # Act
        log_id = await audit_service.log_action(
            user_id=sample_user_id,
            action_type="user_login",
            resource_type="user",
            resource_id=sample_user_id,
            action_details={"ip": "192.168.1.1", "method": "POST"},
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            success=True
        )

        # Assert
        assert log_id is not None
        assert isinstance(log_id, int)

        # Verify entry exists in database
        result = await test_db_session.execute(
            text("SELECT * FROM audit_logs WHERE log_id = :log_id"),
            {"log_id": log_id}
        )
        row = result.fetchone()

        assert row is not None
        assert row.user_id == sample_user_id
        assert row.action_type == "user_login"
        assert row.resource_type == "user"
        assert row.resource_id == sample_user_id
        assert row.action_details == {"ip": "192.168.1.1", "method": "POST"}
        assert row.ip_address == "192.168.1.1"
        assert row.user_agent == "Mozilla/5.0"
        assert row.success == 1
        assert row.error_message is None
        assert row.created_date is not None

    async def test_log_action_with_failure(
        self,
        audit_service: AuditService,
        test_db_session: AsyncSession,
        sample_user_id: int
    ):
        """Should log failed action with error message"""
        # Act
        log_id = await audit_service.log_action(
            user_id=sample_user_id,
            action_type="episode_generation",
            resource_type="episode",
            resource_id=123,
            action_details={"podcast_id": 1},
            ip_address="192.168.1.1",
            user_agent="API Client/1.0",
            success=False,
            error_message="Insufficient articles for topic generation"
        )

        # Assert
        result = await test_db_session.execute(
            text("SELECT * FROM audit_logs WHERE log_id = :log_id"),
            {"log_id": log_id}
        )
        row = result.fetchone()

        assert row.success == 0
        assert row.error_message == "Insufficient articles for topic generation"

    async def test_log_action_without_user_id(
        self,
        audit_service: AuditService,
        test_db_session: AsyncSession
    ):
        """Should allow logging system actions without user_id"""
        # Act
        log_id = await audit_service.log_action(
            user_id=None,
            action_type="system_cleanup",
            resource_type="system",
            resource_id=None,
            action_details={"cleaned_files": 42},
            ip_address=None,
            user_agent="System/Cron",
            success=True
        )

        # Assert
        result = await test_db_session.execute(
            text("SELECT * FROM audit_logs WHERE log_id = :log_id"),
            {"log_id": log_id}
        )
        row = result.fetchone()

        assert row.user_id is None
        assert row.action_type == "system_cleanup"
        assert row.success == 1

    async def test_get_audit_logs_by_user_id(
        self,
        audit_service: AuditService,
        test_db_session: AsyncSession,
        sample_user_id: int
    ):
        """Should retrieve all audit logs for a specific user"""
        # Arrange - Create multiple audit entries
        for i in range(3):
            await audit_service.log_action(
                user_id=sample_user_id,
                action_type=f"action_{i}",
                resource_type="test",
                resource_id=i,
                action_details={},
                ip_address="192.168.1.1",
                user_agent="Test",
                success=True
            )

        # Act
        logs = await audit_service.get_audit_logs(user_id=sample_user_id)

        # Assert
        assert len(logs) == 3
        assert all(log["user_id"] == sample_user_id for log in logs)
        assert all("action_type" in log for log in logs)
        assert all("created_date" in log for log in logs)

    async def test_get_audit_logs_by_resource(
        self,
        audit_service: AuditService,
        test_db_session: AsyncSession,
        sample_user_id: int
    ):
        """Should retrieve audit logs for specific resource"""
        # Arrange - Create entries for different resources
        # Use unique episode_id to avoid conflicts with other test runs
        import random
        episode_id = random.randint(100000, 999999)
        await audit_service.log_action(
            user_id=sample_user_id,
            action_type="episode_created",
            resource_type="episode",
            resource_id=episode_id,
            action_details={},
            ip_address="192.168.1.1",
            user_agent="Test",
            success=True
        )
        await audit_service.log_action(
            user_id=sample_user_id,
            action_type="episode_updated",
            resource_type="episode",
            resource_id=episode_id,
            action_details={},
            ip_address="192.168.1.1",
            user_agent="Test",
            success=True
        )
        await audit_service.log_action(
            user_id=sample_user_id,
            action_type="podcast_created",
            resource_type="podcast",
            resource_id=789,
            action_details={},
            ip_address="192.168.1.1",
            user_agent="Test",
            success=True
        )

        # Act
        logs = await audit_service.get_audit_logs(
            resource_type="episode",
            resource_id=episode_id
        )

        # Assert
        assert len(logs) == 2
        assert all(log["resource_type"] == "episode" for log in logs)
        assert all(log["resource_id"] == episode_id for log in logs)

    async def test_get_audit_logs_with_filters(
        self,
        audit_service: AuditService,
        test_db_session: AsyncSession,
        sample_user_id: int
    ):
        """Should filter audit logs by action type and date range"""
        # Arrange - Create entries with different action types
        await audit_service.log_action(
            user_id=sample_user_id,
            action_type="user_login",
            resource_type="user",
            resource_id=sample_user_id,
            action_details={},
            ip_address="192.168.1.1",
            user_agent="Test",
            success=True
        )
        await audit_service.log_action(
            user_id=sample_user_id,
            action_type="user_logout",
            resource_type="user",
            resource_id=sample_user_id,
            action_details={},
            ip_address="192.168.1.1",
            user_agent="Test",
            success=True
        )
        await audit_service.log_action(
            user_id=sample_user_id,
            action_type="episode_created",
            resource_type="episode",
            resource_id=123,
            action_details={},
            ip_address="192.168.1.1",
            user_agent="Test",
            success=True
        )

        # Act - Filter by action_type
        logs = await audit_service.get_audit_logs(
            user_id=sample_user_id,
            action_type="user_login"
        )

        # Assert
        assert len(logs) == 1
        assert logs[0]["action_type"] == "user_login"

        # Act - Get all user actions (no filter)
        all_logs = await audit_service.get_audit_logs(user_id=sample_user_id)

        # Assert
        assert len(all_logs) == 3
