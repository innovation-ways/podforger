# Implementation Prompt: F092 - User Profile Deletion (Backend)

**Feature ID**: F092
**Design Document**: `docs/design/DD-F092-User-Profile-Deletion.md`
**Target Agent**: AI Backend Developer Agent
**Created**: 2025-12-19
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Backend Implementation Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

**Key Requirements**:
- Contract-Driven TDD (Test strategy -> Scaffolding -> Implementation)
- Type safety enforcement (Pydantic models)
- Complete implementations only (no TODOs, no stubs)
- 85%+ code coverage

---

## Mission

You are an **AI Backend Developer Agent** implementing the backend portion of F092 - User Profile Deletion.

**Scope**: Database migration + User model updates + API endpoint + Deletion service

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F092-User-Profile-Deletion.md`
2. PodForger Guidelines: `CLAUDE.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. Database Schema: `docs/db_datamodel.md`
5. API Design: `docs/api-design.md`
6. User Model: `backend/app/models/user.py`

---

## Implementation Tasks

### Task 1: Create Migration - Add UserStatus Enum and Soft Delete Fields

**File**: `backend/alembic/versions/2025_12_19_1000_f092_user_profile_deletion.py`

```python
"""F092: Add user status enum and soft delete fields to users table

Revision ID: [auto-generated]
Revises: [current head]
Create Date: 2025-12-19 XX:XX:XX.XXXXXX
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '[auto-generated]'
down_revision = '[current head]'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Create user_status enum type
    user_status = postgresql.ENUM(
        'active', 'deleted', 'suspended', 'under_review', 'reported',
        name='user_status',
        create_type=False
    )
    user_status.create(op.get_bind(), checkfirst=True)

    # Add columns to users table
    op.add_column('users',
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('users',
        sa.Column('status', sa.Enum('active', 'deleted', 'suspended', 'under_review', 'reported',
                                     name='user_status', create_type=False),
                  nullable=False, server_default='active'))

    # Create partial indexes for efficient queries
    op.create_index('idx_users_status', 'users', ['status'],
                    postgresql_where=sa.text("status = 'active'"))
    op.create_index('idx_users_deleted_at', 'users', ['deleted_at'],
                    postgresql_where=sa.text("deleted_at IS NOT NULL"))

    # Update existing users: active users stay active, inactive become suspended
    op.execute("UPDATE users SET status = 'active' WHERE is_active = true")
    op.execute("UPDATE users SET status = 'suspended' WHERE is_active = false")

def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_users_deleted_at', table_name='users')
    op.drop_index('idx_users_status', table_name='users')

    # Drop columns
    op.drop_column('users', 'status')
    op.drop_column('users', 'deleted_at')

    # Drop enum type
    user_status = postgresql.ENUM(
        'active', 'deleted', 'suspended', 'under_review', 'reported',
        name='user_status'
    )
    user_status.drop(op.get_bind(), checkfirst=True)
```

---

### Task 2: Update User Model

**File**: `backend/app/models/user.py`

Add the UserStatus enum and new fields:

```python
import enum
from sqlalchemy import Enum, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

class UserStatus(str, enum.Enum):
    """User account status (F092)."""
    ACTIVE = "active"
    DELETED = "deleted"
    SUSPENDED = "suspended"
    UNDER_REVIEW = "under_review"
    REPORTED = "reported"

# In the User class, add these fields:
class User(Base):
    # ... existing fields ...

    # F092: Soft delete fields
    deleted_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
        default=None,
        doc="Timestamp when user requested account deletion"
    )
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, name='user_status', create_type=False),
        nullable=False,
        server_default='active',
        doc="User account status: active, deleted, suspended, under_review, reported"
    )
```

---

### Task 3: Create Deletion Schemas

**File**: `backend/app/schemas/user_deletion.py` (NEW)

```python
"""Schemas for user account deletion (F092)."""
from datetime import datetime
from pydantic import BaseModel, Field, field_validator

class DeleteAccountRequest(BaseModel):
    """Request schema for account deletion."""
    password: str = Field(
        ...,
        min_length=1,
        description="Current password for verification"
    )
    confirmation: str = Field(
        ...,
        description="Must be exactly 'DELETE MY ACCOUNT'"
    )

    @field_validator('confirmation')
    @classmethod
    def validate_confirmation(cls, v: str) -> str:
        if v != "DELETE MY ACCOUNT":
            raise ValueError("Confirmation must be exactly 'DELETE MY ACCOUNT'")
        return v

class DeleteAccountResponse(BaseModel):
    """Response schema for successful account deletion."""
    success: bool
    message: str
    deleted_at: datetime

class DeletionStatusResponse(BaseModel):
    """Admin response schema showing deletion details."""
    user_id: int
    email_original: str
    email_current: str
    status: str
    deleted_at: datetime | None
    is_recoverable: bool
    affected_podcasts: int
    affected_episodes: int
    retention_expires_at: datetime | None
```

---

### Task 4: Create User Deletion Service

**File**: `backend/app/services/user_deletion_service.py` (NEW)

```python
"""Service for soft-deleting user accounts (F092)."""
from datetime import datetime, timezone
from sqlalchemy import update, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, Podcast, Episode
from app.models.user import UserStatus
from app.models.schedule import Schedule
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.models.password_reset_token import PasswordResetToken
from app.core.security import verify_password
from app.services.audit_service import AuditService

class UserDeletionService:
    """Service for soft-deleting user accounts (F092)."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def soft_delete_user(self, user_id: int, password: str) -> dict:
        """
        Soft delete a user account.

        Args:
            user_id: User to delete
            password: Current password for verification

        Returns:
            Dict with success status and deletion timestamp

        Raises:
            PermissionError: If password verification fails
            ValueError: If user has active Stripe subscription or user not found
        """
        # Get user
        user = await self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")

        # Verify password
        if not verify_password(password, user.hashed_password):
            raise PermissionError("Invalid password")

        # Check for active Stripe subscription
        if user.subscription and user.subscription.status == 'active':
            raise ValueError(
                "Please cancel your subscription before deleting your account. "
                "Go to Settings > Billing to manage your subscription."
            )

        # Generate deletion timestamp
        deleted_at = datetime.now(timezone.utc)
        date_suffix = deleted_at.strftime('%y%m%d')

        # Get user's podcast IDs for cascade updates
        podcast_result = await self.db.execute(
            select(Podcast.podcast_id).where(Podcast.user_id == user_id)
        )
        podcast_ids = [p.podcast_id for p in podcast_result.all()]

        # Execute soft delete in transaction
        # 1. Update user record
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                status=UserStatus.DELETED,
                deleted_at=deleted_at,
                is_active=False,
                hashed_password='',
                email=f"{user.email}_del{date_suffix}"
            )
        )

        # 2. Update all user's podcasts
        await self.db.execute(
            update(Podcast)
            .where(Podcast.user_id == user_id)
            .values(status='deleted')
        )

        # 3. Update all episodes in user's podcasts
        if podcast_ids:
            await self.db.execute(
                update(Episode)
                .where(Episode.podcast_id.in_(podcast_ids))
                .values(status='deleted')
            )

        # 4. Disable all user's schedules
        await self.db.execute(
            update(Schedule)
            .where(Schedule.user_id == user_id)
            .values(is_active=False)
        )

        # 5. Remove user's subscriptions to other podcasts
        await self.db.execute(
            delete(UserPodcastSubscription)
            .where(UserPodcastSubscription.user_id == user_id)
        )

        # 6. Remove subscriptions to user's podcasts
        if podcast_ids:
            await self.db.execute(
                delete(UserPodcastSubscription)
                .where(UserPodcastSubscription.podcast_id.in_(podcast_ids))
            )

        # 7. Delete password reset tokens
        await self.db.execute(
            delete(PasswordResetToken)
            .where(PasswordResetToken.user_id == user_id)
        )

        # Commit all changes
        await self.db.commit()

        # Log audit event
        await self._log_deletion_audit(user_id, deleted_at, len(podcast_ids))

        return {
            "success": True,
            "message": "Your account has been deleted. You will be logged out.",
            "deleted_at": deleted_at
        }

    async def _log_deletion_audit(
        self,
        user_id: int,
        deleted_at: datetime,
        podcast_count: int
    ) -> None:
        """Log deletion to audit_logs table."""
        audit_service = AuditService(self.db)
        await audit_service.log_action(
            action="user_account_deleted",
            user_id=user_id,
            details={
                "deleted_at": deleted_at.isoformat(),
                "podcasts_affected": podcast_count,
                "action_type": "soft_delete"
            }
        )

    async def get_deletion_status(self, user_id: int) -> dict:
        """
        Get deletion status for admin view.

        Args:
            user_id: User ID to check

        Returns:
            Dict with deletion details
        """
        user = await self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")

        # Count affected content
        podcast_result = await self.db.execute(
            select(Podcast.podcast_id).where(Podcast.user_id == user_id)
        )
        podcast_ids = [p.podcast_id for p in podcast_result.all()]

        episode_count = 0
        if podcast_ids:
            episode_result = await self.db.execute(
                select(Episode.episode_id).where(Episode.podcast_id.in_(podcast_ids))
            )
            episode_count = len(episode_result.all())

        # Calculate retention expiration (1 year from deletion)
        retention_expires = None
        if user.deleted_at:
            retention_expires = user.deleted_at.replace(year=user.deleted_at.year + 1)

        # Extract original email (remove _delYYMMDD suffix)
        email_original = user.email
        if '_del' in user.email:
            email_original = user.email.rsplit('_del', 1)[0]

        return {
            "user_id": user_id,
            "email_original": email_original,
            "email_current": user.email,
            "status": user.status.value if hasattr(user.status, 'value') else user.status,
            "deleted_at": user.deleted_at,
            "is_recoverable": user.status == UserStatus.DELETED,
            "affected_podcasts": len(podcast_ids),
            "affected_episodes": episode_count,
            "retention_expires_at": retention_expires
        }
```

---

### Task 5: Add API Endpoint

**File**: `backend/app/api/v1/user_profile.py` (or create `backend/app/api/v1/users.py` if needed)

Add the DELETE endpoint:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.nextauth import get_current_user
from app.models import User
from app.schemas.user_deletion import (
    DeleteAccountRequest,
    DeleteAccountResponse,
    DeletionStatusResponse
)
from app.services.user_deletion_service import UserDeletionService

router = APIRouter(prefix="/users", tags=["users"])

@router.delete(
    "/me/account",
    response_model=DeleteAccountResponse,
    summary="Delete user account (soft delete)",
    description="F092: Soft deletes user account. User data is preserved but made inaccessible.",
    responses={
        200: {"description": "Account deleted successfully"},
        400: {"description": "Invalid confirmation text"},
        401: {"description": "Not authenticated"},
        403: {"description": "Invalid password"},
        409: {"description": "Active subscription must be cancelled first"}
    }
)
async def delete_user_account(
    request: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> DeleteAccountResponse:
    """
    Soft delete the current user's account.

    F092: This is a soft delete - data is preserved for legal compliance
    but the account is disabled and content made inaccessible.

    Requirements:
    - User must provide current password
    - User must type 'DELETE MY ACCOUNT' for confirmation
    - Users with active Stripe subscription must cancel first
    """
    deletion_service = UserDeletionService(db)

    try:
        result = await deletion_service.soft_delete_user(
            user_id=current_user.id,
            password=request.password
        )
        return DeleteAccountResponse(**result)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        if "subscription" in str(e).lower():
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
```

---

### Task 6: Add Admin Endpoint

**File**: `backend/app/api/v1/admin/users.py` (add to existing admin routes)

```python
@router.get(
    "/{user_id}/deletion-status",
    response_model=DeletionStatusResponse,
    summary="Get user deletion status (admin only)",
    description="F092: Admin endpoint to view deletion details for a user."
)
async def get_user_deletion_status(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db_session),
) -> DeletionStatusResponse:
    """
    Get deletion status for a user (admin only).

    F092: Allows admins to view deleted user details for support and compliance.
    """
    deletion_service = UserDeletionService(db)

    try:
        result = await deletion_service.get_deletion_status(user_id)
        return DeletionStatusResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
```

---

### Task 7: Update Query Filters for Deleted Users

**Files to Update**:
- `backend/app/services/public_podcast_service.py`
- `backend/app/api/v1/public_podcasts.py`

**Pattern to Apply**:

```python
# When querying public podcasts/episodes, exclude deleted users:
from app.models.user import UserStatus

async def get_public_podcasts(db: AsyncSession) -> list[Podcast]:
    """Get public podcasts, excluding those from deleted users (F092)."""
    query = (
        select(Podcast)
        .join(User)
        .where(
            Podcast.is_public == True,
            Podcast.status != 'deleted',
            User.status == UserStatus.ACTIVE  # F092: Exclude deleted users
        )
    )
    result = await db.execute(query)
    return result.scalars().all()
```

---

## Test Requirements

### Unit Tests

**File**: `backend/tests/unit/services/test_user_deletion_service.py`

Write tests FIRST (RED phase), then implement (GREEN phase):

```python
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.user_deletion_service import UserDeletionService
from app.models.user import UserStatus

class TestUserDeletionService:
    """Unit tests for user deletion service (F092)"""

    async def test_soft_delete_user_success(self, mock_db_session, test_user):
        """Test successful soft delete with all fields updated correctly"""
        # Arrange
        service = UserDeletionService(mock_db_session)
        # Act & Assert - verify all fields updated

    async def test_soft_delete_clears_password(self, mock_db_session, test_user):
        """Test that hashed password is cleared on deletion"""
        pass

    async def test_soft_delete_modifies_email_for_reuse(self, mock_db_session, test_user):
        """Test that email is modified with _delYYMMDD suffix"""
        pass

    async def test_soft_delete_cascades_to_podcasts(self, mock_db_session, test_user):
        """Test that all user podcasts get status='deleted'"""
        pass

    async def test_soft_delete_cascades_to_episodes(self, mock_db_session, test_user):
        """Test that all episodes in user podcasts get status='deleted'"""
        pass

    async def test_soft_delete_disables_schedules(self, mock_db_session, test_user):
        """Test that all user schedules are disabled"""
        pass

    async def test_soft_delete_removes_user_subscriptions(self, mock_db_session, test_user):
        """Test that user's subscriptions to other podcasts are removed"""
        pass

    async def test_soft_delete_removes_subscribers_to_user_podcasts(self, mock_db_session, test_user):
        """Test that other users' subscriptions to deleted user's podcasts are removed"""
        pass

    async def test_soft_delete_preserves_notifications(self, mock_db_session, test_user):
        """Test that user notifications are preserved for audit"""
        pass

    async def test_soft_delete_preserves_billing(self, mock_db_session, test_user):
        """Test that billing/invoice records are preserved"""
        pass

    async def test_soft_delete_deletes_password_reset_tokens(self, mock_db_session, test_user):
        """Test that password reset tokens are deleted"""
        pass

    async def test_soft_delete_requires_correct_password(self, mock_db_session, test_user):
        """Test that deletion fails with incorrect password"""
        pass

    async def test_soft_delete_blocked_with_active_subscription(self, mock_db_session, test_user):
        """Test that deletion is blocked if user has active Stripe subscription"""
        pass


class TestDeletedUserAccessControl:
    """Tests for access control of deleted user content (F092)"""

    async def test_deleted_user_cannot_login(self):
        """Test that deleted user cannot authenticate"""
        pass

    async def test_public_podcasts_exclude_deleted_users(self):
        """Test that public podcast list excludes deleted user content"""
        pass
```

---

### Integration Tests

**File**: `backend/tests/integration/api/test_user_deletion_api.py`

```python
import pytest
from httpx import AsyncClient

class TestUserDeletionAPI:
    """Integration tests for user deletion endpoint (F092)"""

    async def test_delete_account_endpoint_full_flow(
        self, async_client: AsyncClient, auth_headers, test_user_password
    ):
        """Test complete deletion flow via API"""
        response = await async_client.delete(
            "/api/v1/users/me/account",
            json={
                "password": test_user_password,
                "confirmation": "DELETE MY ACCOUNT"
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "deleted_at" in data

    async def test_delete_account_wrong_password(
        self, async_client: AsyncClient, auth_headers
    ):
        """Test deletion fails with wrong password"""
        response = await async_client.delete(
            "/api/v1/users/me/account",
            json={
                "password": "wrong_password",
                "confirmation": "DELETE MY ACCOUNT"
            },
            headers=auth_headers
        )
        assert response.status_code == 403

    async def test_delete_account_wrong_confirmation(
        self, async_client: AsyncClient, auth_headers, test_user_password
    ):
        """Test deletion fails with wrong confirmation text"""
        response = await async_client.delete(
            "/api/v1/users/me/account",
            json={
                "password": test_user_password,
                "confirmation": "delete my account"  # Wrong case
            },
            headers=auth_headers
        )
        assert response.status_code == 422  # Pydantic validation error

    async def test_delete_account_requires_auth(
        self, async_client: AsyncClient
    ):
        """Test deletion endpoint requires authentication"""
        response = await async_client.delete(
            "/api/v1/users/me/account",
            json={"password": "x", "confirmation": "DELETE MY ACCOUNT"}
        )
        assert response.status_code == 401

    async def test_deleted_user_public_podcasts_not_visible(
        self, async_client: AsyncClient, deleted_user_with_public_podcast
    ):
        """Test that deleted user's public podcasts don't appear in public list"""
        response = await async_client.get("/api/v1/public/podcasts")
        assert response.status_code == 200
        podcasts = response.json()["podcasts"]
        podcast_ids = [p["podcast_id"] for p in podcasts]
        assert deleted_user_with_public_podcast["podcast_id"] not in podcast_ids

    async def test_admin_can_view_deleted_user_status(
        self, async_client: AsyncClient, admin_headers, deleted_user
    ):
        """Test that admin can see deletion status"""
        response = await async_client.get(
            f"/api/v1/admin/users/{deleted_user['id']}/deletion-status",
            headers=admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "deleted"
        assert data["is_recoverable"] == True
```

---

## TDD Workflow

1. **RED Phase**: Write all tests above - they should FAIL initially
2. **GREEN Phase**: Implement minimal code to pass tests
3. **REFACTOR Phase**: Clean up code while tests still pass

---

## Critical Requirements

- [ ] TDD followed (tests written FIRST)
- [ ] Migration created and tested (upgrade + downgrade)
- [ ] UserStatus enum added to user model
- [ ] deleted_at field added to user model
- [ ] DeleteAccountRequest/Response schemas created
- [ ] UserDeletionService implemented with all cascade operations
- [ ] DELETE /users/me/account endpoint implemented
- [ ] Admin deletion-status endpoint implemented
- [ ] Public query filters updated to exclude deleted users
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)

---

## Verification Commands

```bash
# Create migration
alembic revision -m "F092: Add user status and soft delete fields"

# Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head

# Run tests
pytest backend/tests/unit/services/test_user_deletion_service.py -v
pytest backend/tests/integration/api/test_user_deletion_api.py -v

# Check coverage
pytest --cov=backend --cov-report=term-missing

# Lint and type check
ruff check backend/
mypy backend/
```

---

## Deliverables

1. Alembic migration for UserStatus enum and soft delete fields
2. Updated `backend/app/models/user.py` with new fields
3. New `backend/app/schemas/user_deletion.py`
4. New `backend/app/services/user_deletion_service.py`
5. Updated `backend/app/api/v1/` with new endpoints
6. Updated public query filters
7. Unit test file with full coverage
8. Integration test file
9. Updated `docs/db_datamodel.md` with new fields
10. Implementation report: `docs/reports/F092-backend-implementation-report.md`

---

**Prompt End**
