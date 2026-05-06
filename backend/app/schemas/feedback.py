"""
Feedback Schemas (F080).

Pydantic schemas for feedback API requests and responses.
All response schemas use camelCase serialization for frontend compatibility.

See: docs/design/DD-F080-Feedback-System.md Section 4.2
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.constants import (
    MAX_ADMIN_NOTES_LENGTH,
    MAX_CATEGORY_LENGTH,
    MAX_EMAIL_LENGTH,
    MAX_MESSAGE_LENGTH,
    MAX_SHORT_TEXT_LENGTH,
    MAX_STATUS_LENGTH,
    MAX_TYPE_LENGTH,
    MAX_URL_LENGTH,
)

# =============================================================================
# Request Schemas
# =============================================================================


class FeedbackCreate(BaseModel):
    """
    Request schema for creating feedback submissions.

    For authenticated users, email is auto-filled from their account.
    For anonymous users, email must be provided.
    """

    model_config = ConfigDict(populate_by_name=True)

    feedback_type: str = Field(
        ...,
        alias="feedbackType",
        min_length=1,
        max_length=MAX_TYPE_LENGTH,
        description="Type of feedback (feedback, newsletter, waitlist, contact, issue)",
    )
    email: EmailStr | None = Field(
        None,
        max_length=MAX_EMAIL_LENGTH,
        description="Contact email (required for anonymous, optional for authenticated)",
    )
    subject: str | None = Field(
        None, max_length=MAX_SHORT_TEXT_LENGTH, description="Optional subject line"
    )
    message: str = Field(
        ..., min_length=1, max_length=MAX_MESSAGE_LENGTH, description="Feedback message content"
    )
    product_interest: str | None = Field(
        None,
        alias="productInterest",
        max_length=MAX_CATEGORY_LENGTH,
        description="Product interest (for waitlist type, e.g., 'creator_tier')",
    )
    source_page: str | None = Field(
        None,
        alias="sourcePage",
        max_length=MAX_URL_LENGTH,
        description="Page URL where feedback was submitted",
    )


class FeedbackUpdate(BaseModel):
    """
    Request schema for updating feedback (admin only).

    Both fields are optional for partial updates.
    """

    model_config = ConfigDict(populate_by_name=True)

    status: str | None = Field(
        None,
        max_length=MAX_STATUS_LENGTH,
        description="Workflow status: new, in_review, responded, resolved, archived, spam",
    )
    admin_notes: str | None = Field(
        None,
        alias="adminNotes",
        max_length=MAX_ADMIN_NOTES_LENGTH,
        description="Admin notes and comments",
    )


# =============================================================================
# Response Schemas
# =============================================================================


class FeedbackRead(BaseModel):
    """
    Response schema for user-facing feedback (limited fields).

    Uses camelCase serialization aliases for frontend compatibility.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    feedback_id: int = Field(..., serialization_alias="feedbackId")
    feedback_type: str = Field(..., serialization_alias="feedbackType")
    email: str
    subject: str | None = None
    message: str
    product_interest: str | None = Field(None, serialization_alias="productInterest")
    status: str
    created_date: datetime = Field(..., serialization_alias="createdDate")


class FeedbackDetailResponse(BaseModel):
    """
    Response schema for admin detail view (all fields).

    Includes admin-only fields: admin_notes, user_id, ip_address, user_agent, etc.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    feedback_id: int = Field(..., serialization_alias="feedbackId")
    feedback_type: str = Field(..., serialization_alias="feedbackType")
    email: str
    subject: str | None = None
    message: str
    product_interest: str | None = Field(None, serialization_alias="productInterest")
    status: str

    # Admin-only fields
    admin_notes: str | None = Field(None, serialization_alias="adminNotes")
    user_id: int | None = Field(None, serialization_alias="userId")
    ip_address: str = Field(..., serialization_alias="ipAddress")
    user_agent: str | None = Field(None, serialization_alias="userAgent")
    source_page: str | None = Field(None, serialization_alias="sourcePage")

    # Timestamps
    created_date: datetime = Field(..., serialization_alias="createdDate")
    updated_date: datetime = Field(..., serialization_alias="updatedDate")


class FeedbackSubmitResponse(BaseModel):
    """Response after successfully submitting feedback."""

    model_config = ConfigDict(populate_by_name=True)

    feedback_id: int = Field(..., serialization_alias="feedbackId")
    message: str = Field(..., description="Confirmation message")


# =============================================================================
# List Response Schemas
# =============================================================================


class FeedbackListResponse(BaseModel):
    """Paginated list response for user's own feedback."""

    submissions: list[FeedbackRead]
    total: int = Field(..., description="Total count of submissions")
    offset: int = Field(..., description="Current offset")
    limit: int = Field(..., description="Page size limit")


class AdminFeedbackListResponse(BaseModel):
    """Paginated list response for admin with stats."""

    submissions: list[FeedbackDetailResponse]
    total: int = Field(..., description="Total count of submissions")
    offset: int = Field(..., description="Current offset")
    limit: int = Field(..., description="Page size limit")
    stats: dict[str, Any] = Field(..., description="Statistics: {byType: {...}, byStatus: {...}}")
