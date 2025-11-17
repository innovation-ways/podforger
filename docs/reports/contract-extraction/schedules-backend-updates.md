# Schedules API - Backend Pydantic Adaptation Plan

**Date**: 2025-11-14
**Contract**: `api-contracts/v1/schedules-api.yaml`
**Backend File**: `backend/app/schemas/scheduled_task.py`
**Required Changes**: Add `Field(alias="...")` to 6 Pydantic models

---

## Overview

The Schedules API contract uses **camelCase** field names (e.g., `cronExpression`, `isActive`) to match frontend conventions, but the backend Pydantic models use **snake_case** (e.g., `cron_expression`, `is_active`).

**Solution**: Add Pydantic `Field(alias="...")` to all snake_case fields so the API accepts camelCase from frontend while maintaining snake_case internally.

---

## Models Requiring Updates

### Summary Table

| Model | File | Fields Needing Aliases | Lines |
|-------|------|------------------------|-------|
| PodcastScheduleCreateRequest | scheduled_task.py | 2 | 12-33 |
| PodcastScheduleUpdateRequest | scheduled_task.py | 1 | 46-72 |
| PodcastScheduleResponse | scheduled_task.py | 9 | 74-90 |
| AdminScheduleCreateRequest | scheduled_task.py | 3 | 92-136 |
| AdminScheduleUpdateRequest | scheduled_task.py | 2 | 154-183 |
| AdminScheduleResponse | scheduled_task.py | 10 | 185-202 |

**Total Fields**: 27 field aliases required

---

## Detailed Model Updates

### 1. PodcastScheduleCreateRequest

**File**: `backend/app/schemas/scheduled_task.py:12-33`

#### Current Implementation

```python
class PodcastScheduleCreateRequest(BaseModel):
    """
    User request to create podcast episode schedule.

    Users can only schedule episode_generation tasks for their own podcasts.
    """
    cron_expression: str = Field(
        ...,
        description="Cron expression (e.g., '0 9 * * *' for daily at 9 AM)",
        examples=["0 9 * * *", "0 */6 * * *", "0 0 * * 1"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable schedule description",
        max_length=200,
        examples=["Daily episode at 9 AM", "Weekly podcast every Monday"]
    )
    is_active: bool = Field(
        True,
        description="Whether schedule is active"
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v
```

#### Required Changes

```python
from pydantic import Field, ConfigDict  # Add ConfigDict import

class PodcastScheduleCreateRequest(BaseModel):
    """
    User request to create podcast episode schedule.

    Users can only schedule episode_generation tasks for their own podcasts.
    """
    cron_expression: str = Field(
        ...,
        alias="cronExpression",  # ✅ Add camelCase alias
        description="Cron expression (e.g., '0 9 * * *' for daily at 9 AM)",
        examples=["0 9 * * *", "0 */6 * * *", "0 0 * * 1"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable schedule description",
        max_length=200,
        examples=["Daily episode at 9 AM", "Weekly podcast every Monday"]
    )
    is_active: bool = Field(
        True,
        alias="isActive",  # ✅ Add camelCase alias
        description="Whether schedule is active"
    )

    model_config = ConfigDict(populate_by_name=True)  # ✅ Add config

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v
```

**Fields Updated**: 2
- `cron_expression` → accepts `cronExpression`
- `is_active` → accepts `isActive`

**Benefits**:
- ✅ Accepts camelCase from frontend: `{ "cronExpression": "0 9 * * *", "isActive": true }`
- ✅ Still works internally with snake_case: `request.cron_expression`
- ✅ Backend code unchanged (no refactoring needed)

---

### 2. PodcastScheduleUpdateRequest

**File**: `backend/app/schemas/scheduled_task.py:46-72`

#### Current Implementation

```python
class PodcastScheduleUpdateRequest(BaseModel):
    """
    User request to update podcast episode schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        description="New cron expression",
        examples=["0 9 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v
```

#### Required Changes

```python
class PodcastScheduleUpdateRequest(BaseModel):
    """
    User request to update podcast episode schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        alias="cronExpression",  # ✅ Add camelCase alias
        description="New cron expression",
        examples=["0 9 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )

    model_config = ConfigDict(populate_by_name=True)  # ✅ Add config

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v
```

**Fields Updated**: 1
- `cron_expression` → accepts `cronExpression`

---

### 3. PodcastScheduleResponse

**File**: `backend/app/schemas/scheduled_task.py:74-90`

#### Current Implementation

```python
class PodcastScheduleResponse(BaseModel):
    """
    Podcast schedule details returned to user.
    """
    schedule_id: int
    podcast_id: int
    task_type: str
    cron_expression: str
    description: Optional[str]
    is_active: bool
    next_run: Optional[datetime]
    last_run: Optional[datetime]
    run_count: int
    created_at: datetime = Field(..., alias="created_date")

    model_config = {"from_attributes": True, "populate_by_name": True}
```

#### Required Changes

```python
class PodcastScheduleResponse(BaseModel):
    """
    Podcast schedule details returned to user.
    """
    schedule_id: int = Field(..., alias="scheduleId")  # ✅ Add camelCase alias
    podcast_id: int = Field(..., alias="podcastId")    # ✅ Add camelCase alias
    task_type: str = Field(..., alias="taskType")      # ✅ Add camelCase alias
    cron_expression: str = Field(..., alias="cronExpression")  # ✅ Add camelCase alias
    description: Optional[str] = None
    is_active: bool = Field(..., alias="isActive")     # ✅ Add camelCase alias
    next_run: Optional[datetime] = Field(None, alias="nextRun")  # ✅ Add camelCase alias
    last_run: Optional[datetime] = Field(None, alias="lastRun")  # ✅ Add camelCase alias
    run_count: int = Field(..., alias="runCount")      # ✅ Add camelCase alias
    created_at: datetime = Field(..., alias="createdAt")  # ✅ Change from created_date

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)  # ✅ Use ConfigDict
```

**Fields Updated**: 9
- `schedule_id` → serializes as `scheduleId`
- `podcast_id` → serializes as `podcastId`
- `task_type` → serializes as `taskType`
- `cron_expression` → serializes as `cronExpression`
- `is_active` → serializes as `isActive`
- `next_run` → serializes as `nextRun`
- `last_run` → serializes as `lastRun`
- `run_count` → serializes as `runCount`
- `created_at` → serializes as `createdAt` (changed from `created_date`)

**Important**: Changed `created_date` alias to `createdAt` for consistency

---

### 4. AdminScheduleCreateRequest

**File**: `backend/app/schemas/scheduled_task.py:92-136`

#### Current Implementation

```python
class AdminScheduleCreateRequest(BaseModel):
    """
    Admin request to create system schedule.

    Admins can schedule any task type (RSS, classification, episodes).
    """
    task_type: str = Field(
        ...,
        description="Task type to schedule",
        examples=["rss_fetch_single", "rss_fetch_all", "classify_articles", "episode_generation"]
    )
    payload_template: dict = Field(
        ...,
        description="Payload template (supports {date}, {timestamp} placeholders)",
        examples=[
            {"source_id": 1},
            {"podcast_id": 123, "date": "{date}"}
        ]
    )
    cron_expression: str = Field(
        ...,
        description="Cron expression",
        examples=["0 */6 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable description",
        max_length=200
    )
    is_active: bool = Field(
        True,
        description="Whether schedule is active"
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v

    @field_validator("task_type")
    @classmethod
    def validate_task_type(cls, v: str) -> str:
        """Validate task type is allowed."""
        allowed_types = [
            "episode_generation",
            "rss_fetch_single",
            "rss_fetch_all",
            "classify_articles"
        ]
        if v not in allowed_types:
            raise ValueError(
                f"Invalid task type. Must be one of: {', '.join(allowed_types)}"
            )
        return v
```

#### Required Changes

```python
class AdminScheduleCreateRequest(BaseModel):
    """
    Admin request to create system schedule.

    Admins can schedule any task type (RSS, classification, episodes).
    """
    task_type: str = Field(
        ...,
        alias="taskType",  # ✅ Add camelCase alias
        description="Task type to schedule",
        examples=["rss_fetch_single", "rss_fetch_all", "classify_articles", "episode_generation"]
    )
    payload_template: dict = Field(
        ...,
        alias="payloadTemplate",  # ✅ Add camelCase alias
        description="Payload template (supports {date}, {timestamp} placeholders)",
        examples=[
            {"sourceId": 1},  # ✅ Update example to camelCase
            {"podcastId": 123, "date": "{date}"}  # ✅ Update example
        ]
    )
    cron_expression: str = Field(
        ...,
        alias="cronExpression",  # ✅ Add camelCase alias
        description="Cron expression",
        examples=["0 */6 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable description",
        max_length=200
    )
    is_active: bool = Field(
        True,
        alias="isActive",  # ✅ Add camelCase alias
        description="Whether schedule is active"
    )

    model_config = ConfigDict(populate_by_name=True)  # ✅ Add config

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v

    @field_validator("task_type")
    @classmethod
    def validate_task_type(cls, v: str) -> str:
        """Validate task type is allowed."""
        allowed_types = [
            "episode_generation",
            "rss_fetch_single",
            "rss_fetch_all",
            "classify_articles"
        ]
        if v not in allowed_types:
            raise ValueError(
                f"Invalid task type. Must be one of: {', '.join(allowed_types)}"
            )
        return v
```

**Fields Updated**: 4
- `task_type` → accepts `taskType`
- `payload_template` → accepts `payloadTemplate`
- `cron_expression` → accepts `cronExpression`
- `is_active` → accepts `isActive`

**Note**: Updated examples to use camelCase (`sourceId`, `podcastId`)

---

### 5. AdminScheduleUpdateRequest

**File**: `backend/app/schemas/scheduled_task.py:154-183`

#### Current Implementation

```python
class AdminScheduleUpdateRequest(BaseModel):
    """
    Admin request to update system schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        description="New cron expression"
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )
    payload_template: Optional[dict] = Field(
        None,
        description="New payload template"
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v
```

#### Required Changes

```python
class AdminScheduleUpdateRequest(BaseModel):
    """
    Admin request to update system schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        alias="cronExpression",  # ✅ Add camelCase alias
        description="New cron expression"
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )
    payload_template: Optional[dict] = Field(
        None,
        alias="payloadTemplate",  # ✅ Add camelCase alias
        description="New payload template"
    )

    model_config = ConfigDict(populate_by_name=True)  # ✅ Add config

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v
```

**Fields Updated**: 2
- `cron_expression` → accepts `cronExpression`
- `payload_template` → accepts `payloadTemplate`

---

### 6. AdminScheduleResponse

**File**: `backend/app/schemas/scheduled_task.py:185-202`

#### Current Implementation

```python
class AdminScheduleResponse(BaseModel):
    """
    System schedule details returned to admin.
    """
    schedule_id: int
    task_type: str
    payload_template: dict
    cron_expression: str
    description: Optional[str]
    is_active: bool
    next_run: Optional[datetime]
    last_run: Optional[datetime]
    run_count: int
    last_task_id: Optional[int]
    created_at: datetime = Field(..., alias="created_date")

    model_config = {"from_attributes": True, "populate_by_name": True}
```

#### Required Changes

```python
class AdminScheduleResponse(BaseModel):
    """
    System schedule details returned to admin.
    """
    schedule_id: int = Field(..., alias="scheduleId")  # ✅ Add camelCase alias
    task_type: str = Field(..., alias="taskType")      # ✅ Add camelCase alias
    payload_template: dict = Field(..., alias="payloadTemplate")  # ✅ Add camelCase alias
    cron_expression: str = Field(..., alias="cronExpression")     # ✅ Add camelCase alias
    description: Optional[str] = None
    is_active: bool = Field(..., alias="isActive")     # ✅ Add camelCase alias
    next_run: Optional[datetime] = Field(None, alias="nextRun")  # ✅ Add camelCase alias
    last_run: Optional[datetime] = Field(None, alias="lastRun")  # ✅ Add camelCase alias
    run_count: int = Field(..., alias="runCount")      # ✅ Add camelCase alias
    last_task_id: Optional[int] = Field(None, alias="lastTaskId")  # ✅ Add camelCase alias
    created_at: datetime = Field(..., alias="createdAt")  # ✅ Change from created_date

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)  # ✅ Use ConfigDict
```

**Fields Updated**: 10
- `schedule_id` → serializes as `scheduleId`
- `task_type` → serializes as `taskType`
- `payload_template` → serializes as `payloadTemplate`
- `cron_expression` → serializes as `cronExpression`
- `is_active` → serializes as `isActive`
- `next_run` → serializes as `nextRun`
- `last_run` → serializes as `lastRun`
- `run_count` → serializes as `runCount`
- `last_task_id` → serializes as `lastTaskId`
- `created_at` → serializes as `createdAt` (changed from `created_date`)

**Important**: Changed `created_date` alias to `createdAt` for consistency

---

## Complete Updated File

**File**: `backend/app/schemas/scheduled_task.py`

```python
"""
Scheduled Task Schemas for API requests/responses.

DD-15: User-level podcast scheduling and admin-level system scheduling.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


class PodcastScheduleCreateRequest(BaseModel):
    """
    User request to create podcast episode schedule.

    Users can only schedule episode_generation tasks for their own podcasts.
    """
    cron_expression: str = Field(
        ...,
        alias="cronExpression",
        description="Cron expression (e.g., '0 9 * * *' for daily at 9 AM)",
        examples=["0 9 * * *", "0 */6 * * *", "0 0 * * 1"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable schedule description",
        max_length=200,
        examples=["Daily episode at 9 AM", "Weekly podcast every Monday"]
    )
    is_active: bool = Field(
        True,
        alias="isActive",
        description="Whether schedule is active"
    )

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v


class PodcastScheduleUpdateRequest(BaseModel):
    """
    User request to update podcast episode schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        alias="cronExpression",
        description="New cron expression",
        examples=["0 9 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v


class PodcastScheduleResponse(BaseModel):
    """
    Podcast schedule details returned to user.
    """
    schedule_id: int = Field(..., alias="scheduleId")
    podcast_id: int = Field(..., alias="podcastId")
    task_type: str = Field(..., alias="taskType")
    cron_expression: str = Field(..., alias="cronExpression")
    description: Optional[str] = None
    is_active: bool = Field(..., alias="isActive")
    next_run: Optional[datetime] = Field(None, alias="nextRun")
    last_run: Optional[datetime] = Field(None, alias="lastRun")
    run_count: int = Field(..., alias="runCount")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AdminScheduleCreateRequest(BaseModel):
    """
    Admin request to create system schedule.

    Admins can schedule any task type (RSS, classification, episodes).
    """
    task_type: str = Field(
        ...,
        alias="taskType",
        description="Task type to schedule",
        examples=["rss_fetch_single", "rss_fetch_all", "classify_articles", "episode_generation"]
    )
    payload_template: dict = Field(
        ...,
        alias="payloadTemplate",
        description="Payload template (supports {date}, {timestamp} placeholders)",
        examples=[
            {"sourceId": 1},
            {"podcastId": 123, "date": "{date}"}
        ]
    )
    cron_expression: str = Field(
        ...,
        alias="cronExpression",
        description="Cron expression",
        examples=["0 */6 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable description",
        max_length=200
    )
    is_active: bool = Field(
        True,
        alias="isActive",
        description="Whether schedule is active"
    )

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v

    @field_validator("task_type")
    @classmethod
    def validate_task_type(cls, v: str) -> str:
        """Validate task type is allowed."""
        allowed_types = [
            "episode_generation",
            "rss_fetch_single",
            "rss_fetch_all",
            "classify_articles"
        ]
        if v not in allowed_types:
            raise ValueError(
                f"Invalid task type. Must be one of: {', '.join(allowed_types)}"
            )
        return v


class AdminScheduleUpdateRequest(BaseModel):
    """
    Admin request to update system schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        alias="cronExpression",
        description="New cron expression"
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )
    payload_template: Optional[dict] = Field(
        None,
        alias="payloadTemplate",
        description="New payload template"
    )

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v


class AdminScheduleResponse(BaseModel):
    """
    System schedule details returned to admin.
    """
    schedule_id: int = Field(..., alias="scheduleId")
    task_type: str = Field(..., alias="taskType")
    payload_template: dict = Field(..., alias="payloadTemplate")
    cron_expression: str = Field(..., alias="cronExpression")
    description: Optional[str] = None
    is_active: bool = Field(..., alias="isActive")
    next_run: Optional[datetime] = Field(None, alias="nextRun")
    last_run: Optional[datetime] = Field(None, alias="lastRun")
    run_count: int = Field(..., alias="runCount")
    last_task_id: Optional[int] = Field(None, alias="lastTaskId")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

## Testing the Changes

### Manual Testing with curl

#### Test 1: Create Podcast Schedule (camelCase request)

```bash
curl -X POST http://localhost:8000/api/v1/podcasts/123/schedules \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "cronExpression": "0 9 * * *",
    "description": "Daily episode at 9 AM",
    "isActive": true
  }'
```

**Expected Response** (camelCase):
```json
{
  "scheduleId": 1,
  "podcastId": 123,
  "taskType": "episode_generation",
  "cronExpression": "0 9 * * *",
  "description": "Daily episode at 9 AM",
  "isActive": true,
  "nextRun": "2025-11-15T09:00:00Z",
  "lastRun": null,
  "runCount": 0,
  "createdAt": "2025-11-14T10:30:00Z"
}
```

#### Test 2: Create Admin Schedule (camelCase request)

```bash
curl -X POST http://localhost:8000/api/v1/admin/schedules \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -d '{
    "taskType": "rss_fetch_single",
    "payloadTemplate": {
      "sourceId": 1
    },
    "cronExpression": "0 */6 * * *",
    "description": "Fetch RSS every 6 hours",
    "isActive": true
  }'
```

**Expected Response** (camelCase):
```json
{
  "scheduleId": 1,
  "taskType": "rss_fetch_single",
  "payloadTemplate": {
    "sourceId": 1
  },
  "cronExpression": "0 */6 * * *",
  "description": "Fetch RSS every 6 hours",
  "isActive": true,
  "nextRun": "2025-11-14T12:00:00Z",
  "lastRun": null,
  "runCount": 0,
  "lastTaskId": null,
  "createdAt": "2025-11-14T10:30:00Z"
}
```

#### Test 3: Backward Compatibility (snake_case request)

```bash
# Test that snake_case still works (populate_by_name=True)
curl -X POST http://localhost:8000/api/v1/podcasts/123/schedules \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "cron_expression": "0 10 * * *",
    "description": "Test backward compatibility",
    "is_active": false
  }'
```

**Expected**: Should still work! ✅
- `populate_by_name=True` allows both camelCase AND snake_case

---

## Automated Testing

### Unit Test for Pydantic Models

```python
# tests/unit/schemas/test_scheduled_task.py
import pytest
from datetime import datetime
from backend.app.schemas.scheduled_task import (
    PodcastScheduleCreateRequest,
    PodcastScheduleResponse,
    AdminScheduleCreateRequest,
    AdminScheduleResponse,
)


class TestPodcastScheduleCreateRequest:
    """Test podcast schedule create request accepts camelCase."""

    def test_accepts_camelcase_fields(self):
        """Should accept camelCase field names."""
        data = {
            "cronExpression": "0 9 * * *",
            "description": "Daily at 9 AM",
            "isActive": True
        }
        request = PodcastScheduleCreateRequest(**data)

        assert request.cron_expression == "0 9 * * *"
        assert request.description == "Daily at 9 AM"
        assert request.is_active is True

    def test_accepts_snake_case_fields(self):
        """Should still accept snake_case for backward compatibility."""
        data = {
            "cron_expression": "0 10 * * *",
            "description": "Daily at 10 AM",
            "is_active": False
        }
        request = PodcastScheduleCreateRequest(**data)

        assert request.cron_expression == "0 10 * * *"
        assert request.is_active is False

    def test_validates_cron_expression(self):
        """Should validate cron expression format."""
        with pytest.raises(ValueError, match="must have 5 fields"):
            PodcastScheduleCreateRequest(
                cronExpression="0 9 * *",  # Only 4 fields
                isActive=True
            )


class TestPodcastScheduleResponse:
    """Test podcast schedule response serializes to camelCase."""

    def test_serializes_to_camelcase(self):
        """Should serialize fields to camelCase."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=123,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description="Daily at 9 AM",
            is_active=True,
            next_run=datetime(2025, 11, 15, 9, 0, 0),
            last_run=None,
            run_count=0,
            created_at=datetime(2025, 11, 14, 10, 30, 0)
        )

        # Serialize to dict with aliases
        data = response.model_dump(by_alias=True)

        assert data["scheduleId"] == 1
        assert data["podcastId"] == 123
        assert data["taskType"] == "episode_generation"
        assert data["cronExpression"] == "0 9 * * *"
        assert data["isActive"] is True
        assert data["nextRun"] == datetime(2025, 11, 15, 9, 0, 0)
        assert data["runCount"] == 0
        assert data["createdAt"] == datetime(2025, 11, 14, 10, 30, 0)

        # Ensure no snake_case keys in output
        assert "schedule_id" not in data
        assert "cron_expression" not in data
        assert "is_active" not in data


class TestAdminScheduleCreateRequest:
    """Test admin schedule create request accepts camelCase."""

    def test_accepts_camelcase_fields(self):
        """Should accept camelCase field names."""
        data = {
            "taskType": "rss_fetch_single",
            "payloadTemplate": {"sourceId": 1},
            "cronExpression": "0 */6 * * *",
            "description": "Fetch RSS every 6 hours",
            "isActive": True
        }
        request = AdminScheduleCreateRequest(**data)

        assert request.task_type == "rss_fetch_single"
        assert request.payload_template == {"sourceId": 1}
        assert request.cron_expression == "0 */6 * * *"
        assert request.is_active is True

    def test_validates_task_type(self):
        """Should validate task type is allowed."""
        with pytest.raises(ValueError, match="Invalid task type"):
            AdminScheduleCreateRequest(
                taskType="invalid_task",
                payloadTemplate={},
                cronExpression="0 0 * * *",
                isActive=True
            )


class TestAdminScheduleResponse:
    """Test admin schedule response serializes to camelCase."""

    def test_serializes_to_camelcase(self):
        """Should serialize fields to camelCase."""
        response = AdminScheduleResponse(
            schedule_id=1,
            task_type="rss_fetch_single",
            payload_template={"sourceId": 1},
            cron_expression="0 */6 * * *",
            description="Fetch RSS every 6 hours",
            is_active=True,
            next_run=datetime(2025, 11, 14, 12, 0, 0),
            last_run=None,
            run_count=0,
            last_task_id=None,
            created_at=datetime(2025, 11, 14, 10, 30, 0)
        )

        data = response.model_dump(by_alias=True)

        assert data["scheduleId"] == 1
        assert data["taskType"] == "rss_fetch_single"
        assert data["payloadTemplate"] == {"sourceId": 1}
        assert data["cronExpression"] == "0 */6 * * *"
        assert data["isActive"] is True
        assert data["lastTaskId"] is None
        assert data["createdAt"] == datetime(2025, 11, 14, 10, 30, 0)

        # Ensure no snake_case keys
        assert "task_type" not in data
        assert "payload_template" not in data
```

---

## Integration Testing

### Test with FastAPI TestClient

```python
# tests/integration/api/test_schedules_api.py
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


class TestPodcastSchedulesAPI:
    """Integration tests for podcast schedules API."""

    def test_create_schedule_with_camelcase(self, auth_token, podcast_id):
        """Should accept camelCase request and return camelCase response."""
        response = client.post(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            json={
                "cronExpression": "0 9 * * *",
                "description": "Daily at 9 AM",
                "isActive": True
            },
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 201
        data = response.json()

        # Assert camelCase fields in response
        assert "scheduleId" in data
        assert "podcastId" in data
        assert "taskType" in data
        assert "cronExpression" in data
        assert "isActive" in data
        assert "nextRun" in data
        assert "runCount" in data
        assert "createdAt" in data

        # Ensure no snake_case fields
        assert "schedule_id" not in data
        assert "cron_expression" not in data

    def test_list_schedules_returns_camelcase(self, auth_token, podcast_id):
        """Should return list with camelCase fields."""
        response = client.get(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert response.status_code == 200
        schedules = response.json()

        for schedule in schedules:
            assert "scheduleId" in schedule
            assert "cronExpression" in schedule
            assert "isActive" in schedule


class TestAdminSchedulesAPI:
    """Integration tests for admin schedules API."""

    def test_create_admin_schedule_with_camelcase(self, admin_token):
        """Should accept camelCase request and return camelCase response."""
        response = client.post(
            "/api/v1/admin/schedules",
            json={
                "taskType": "rss_fetch_single",
                "payloadTemplate": {"sourceId": 1},
                "cronExpression": "0 */6 * * *",
                "description": "Fetch RSS every 6 hours",
                "isActive": True
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 201
        data = response.json()

        # Assert camelCase fields
        assert "scheduleId" in data
        assert "taskType" in data
        assert "payloadTemplate" in data
        assert "cronExpression" in data
        assert "lastTaskId" in data
        assert "createdAt" in data
```

---

## Rollout Plan

### Phase 1: Backend Changes (2 hours)

1. **Update Pydantic models** in `backend/app/schemas/scheduled_task.py`
   - Add all `Field(alias="...")` as documented above
   - Add `model_config = ConfigDict(populate_by_name=True)` to all models
   - Update examples to use camelCase

2. **Run existing tests**
   ```bash
   pytest backend/tests/ -k schedule
   ```
   Expected: All existing tests should still pass (backward compatible)

3. **Add new unit tests** for camelCase support
   - Test request models accept camelCase
   - Test response models serialize to camelCase
   - Test backward compatibility with snake_case

### Phase 2: Validation (1 hour)

4. **Manual API testing with curl**
   - Test all 14 endpoints with camelCase requests
   - Verify all responses use camelCase
   - Test backward compatibility with snake_case

5. **Update API documentation examples**
   - Update FastAPI docstrings to show camelCase examples
   - Verify Swagger UI shows camelCase

### Phase 3: Frontend Updates (see frontend-mismatches.md)

6. **Update frontend types** to camelCase
7. **Add API endpoints and client functions**
8. **Integration testing**

---

## Rollback Procedure

If issues occur, rollback is simple:

1. **Remove alias parameters** from Field definitions
2. **Remove ConfigDict** or change to `populate_by_name=False`
3. **Revert to previous git commit**

**Rollback is safe** because:
- No database changes required
- No breaking changes to existing snake_case API calls (if we keep `populate_by_name=True`)
- Frontend hasn't integrated yet (no deployed frontend code using camelCase)

---

## Benefits Summary

✅ **Frontend-Backend Consistency**
- Frontend uses camelCase (TypeScript standard)
- Backend uses snake_case internally (Python standard)
- API contract uses camelCase (JSON standard)
- No friction between layers

✅ **Backward Compatibility**
- Existing snake_case requests still work
- No breaking changes for existing clients
- Smooth migration path

✅ **Type Safety**
- Auto-generated TypeScript types match API exactly
- No manual type definitions needed
- TypeScript catches field name errors at compile time

✅ **Developer Experience**
- Consistent naming across entire stack
- Less confusion about field names
- Easier onboarding for new developers

✅ **Future-Proof**
- Standard approach for all future APIs
- Easy to maintain and extend
- Aligns with industry best practices

---

## Document Status

**Status**: ✅ COMPLETE
**Version**: 1.0
**Estimated Effort**: 2-3 hours (backend changes + testing)
**Ready for**: Implementation and testing

---

**Next Steps**:
1. Implement backend changes (this document)
2. Update frontend types (see schedules-frontend-mismatches.md)
3. Add API integration (see schedules-frontend-mismatches.md)
4. End-to-end testing
