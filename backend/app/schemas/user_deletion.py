"""
User Deletion Schemas (F092).

Pydantic schemas for user account deletion API requests and responses.
All response schemas use camelCase serialization for frontend compatibility.

See: docs/design/DD-F092-User-Profile-Deletion.md Section 4.2
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# =============================================================================
# Request Schemas
# =============================================================================

class DeleteAccountRequest(BaseModel):
    """
    Request schema for account deletion.

    Requires password confirmation to prevent accidental deletion.
    """
    model_config = ConfigDict(populate_by_name=True)

    password: str = Field(
        ...,
        min_length=1,
        description="Current password for confirmation"
    )


# =============================================================================
# Response Schemas
# =============================================================================

class DeleteAccountResponse(BaseModel):
    """
    Response after successfully deleting account.

    Returns confirmation message and timestamp.
    """
    model_config = ConfigDict(populate_by_name=True)

    success: bool = Field(
        ...,
        description="Whether deletion was successful"
    )
    message: str = Field(
        ...,
        description="Confirmation message"
    )
    deleted_at: datetime = Field(
        ...,
        serialization_alias="deletedAt",
        description="Timestamp when account was deleted"
    )


class DeletionStatusResponse(BaseModel):
    """
    Response schema for admin deletion status endpoint.

    Provides detailed information about deleted user and affected resources.
    """
    model_config = ConfigDict(populate_by_name=True)

    user_id: int = Field(
        ...,
        serialization_alias="userId",
        description="User ID"
    )
    status: str = Field(
        ...,
        description="User status: active, deleted, suspended"
    )
    email_original: str | None = Field(
        None,
        serialization_alias="emailOriginal",
        description="Original email before deletion suffix"
    )
    email_current: str = Field(
        ...,
        serialization_alias="emailCurrent",
        description="Current email (may have _delYYMMDD suffix)"
    )
    deleted_at: datetime | None = Field(
        None,
        serialization_alias="deletedAt",
        description="Timestamp when user was deleted"
    )
    is_recoverable: bool = Field(
        ...,
        serialization_alias="isRecoverable",
        description="Whether account can be recovered"
    )
    affected_podcasts: int = Field(
        ...,
        serialization_alias="affectedPodcasts",
        description="Number of podcasts marked as deleted"
    )
    affected_episodes: int = Field(
        ...,
        serialization_alias="affectedEpisodes",
        description="Number of episodes in deleted podcasts"
    )


class DeletionErrorResponse(BaseModel):
    """
    Response schema for deletion errors.

    Used when deletion cannot proceed (e.g., active subscription).
    """
    model_config = ConfigDict(populate_by_name=True)

    error: str = Field(
        ...,
        description="Error type: active_subscription, invalid_password"
    )
    message: str = Field(
        ...,
        description="Human-readable error message"
    )
    action_required: str | None = Field(
        None,
        serialization_alias="actionRequired",
        description="Suggested action to resolve the error"
    )
