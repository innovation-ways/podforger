# AI Agent Prompt: Update Schedules API Pydantic Models

**Contract**: `api-contracts/v1/schedules-api.yaml`
**Target File**: `backend/app/schemas/scheduled_task.py`
**Task**: Add camelCase aliases to 6 Pydantic models (~27 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Schedules API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Change `created_date` alias to `createdAt` for consistency
- ✅ Update examples in Field descriptions to use camelCase

---

## Files to Update

### File 1: `backend/app/schemas/scheduled_task.py` (6 models, 27 fields)

**Location**: `/home/user/podforger/backend/app/schemas/scheduled_task.py`

---

## Import Requirements

Ensure these imports are present:

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator
```

---

## Model 1: PodcastScheduleCreateRequest

**Location**: Lines 12-33 (approximate)

**Fields Requiring Aliases**: 2

**Current Code**:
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

**Updated Code**:
```python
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

---

## Model 2: PodcastScheduleUpdateRequest

**Location**: Lines 46-72 (approximate)

**Fields Requiring Aliases**: 1

**Current Code**:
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

**Updated Code**:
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

## Model 3: PodcastScheduleResponse

**Location**: Lines 74-90 (approximate)

**Fields Requiring Aliases**: 9

**Current Code**:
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

**Updated Code**:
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

**Important**: Changed `created_date` alias to `createdAt` for consistency with contract

---

## Model 4: AdminScheduleCreateRequest

**Location**: Lines 92-136 (approximate)

**Fields Requiring Aliases**: 4

**Current Code**:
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

**Updated Code**:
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
            {"podcastId": 123, "date": "{date}"}  # ✅ Update example to camelCase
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

**Note**: Updated payload_template examples to use camelCase (`sourceId`, `podcastId`)

---

## Model 5: AdminScheduleUpdateRequest

**Location**: Lines 154-183 (approximate)

**Fields Requiring Aliases**: 2

**Current Code**:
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

**Updated Code**:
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

## Model 6: AdminScheduleResponse

**Location**: Lines 185-202 (approximate)

**Fields Requiring Aliases**: 10

**Current Code**:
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

**Updated Code**:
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

**Important**: Changed `created_date` alias to `createdAt` for consistency with contract

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.scheduled_task import PodcastScheduleCreateRequest, PodcastScheduleResponse, AdminScheduleCreateRequest, AdminScheduleResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.scheduled_task import (
    PodcastScheduleCreateRequest,
    PodcastScheduleResponse,
    AdminScheduleCreateRequest,
    AdminScheduleResponse,
)
from datetime import datetime

# Test PodcastScheduleCreateRequest accepts camelCase
podcast_request_data = {
    "cronExpression": "0 9 * * *",
    "description": "Daily at 9 AM",
    "isActive": True,
}
podcast_request = PodcastScheduleCreateRequest(**podcast_request_data)
assert podcast_request.cron_expression == "0 9 * * *"
assert podcast_request.is_active is True
print("✅ PodcastScheduleCreateRequest camelCase acceptance works")

# Test PodcastScheduleResponse serializes to camelCase
podcast_response = PodcastScheduleResponse(
    schedule_id=1,
    podcast_id=123,
    task_type="episode_generation",
    cron_expression="0 9 * * *",
    description="Daily at 9 AM",
    is_active=True,
    next_run=None,
    last_run=None,
    run_count=0,
    created_at=datetime.now(),
)
serialized = podcast_response.model_dump(by_alias=True)
assert "scheduleId" in serialized
assert "podcastId" in serialized
assert "taskType" in serialized
assert "cronExpression" in serialized
assert "isActive" in serialized
assert "runCount" in serialized
assert "createdAt" in serialized
assert "schedule_id" not in serialized  # No snake_case
print("✅ PodcastScheduleResponse camelCase serialization works")

# Test AdminScheduleCreateRequest accepts camelCase
admin_request_data = {
    "taskType": "rss_fetch_single",
    "payloadTemplate": {"sourceId": 1},
    "cronExpression": "0 */6 * * *",
    "description": "Fetch RSS every 6 hours",
    "isActive": True,
}
admin_request = AdminScheduleCreateRequest(**admin_request_data)
assert admin_request.task_type == "rss_fetch_single"
assert admin_request.payload_template == {"sourceId": 1}
assert admin_request.cron_expression == "0 */6 * * *"
assert admin_request.is_active is True
print("✅ AdminScheduleCreateRequest camelCase acceptance works")

# Test AdminScheduleResponse serializes to camelCase
admin_response = AdminScheduleResponse(
    schedule_id=1,
    task_type="rss_fetch_single",
    payload_template={"sourceId": 1},
    cron_expression="0 */6 * * *",
    description="Fetch RSS every 6 hours",
    is_active=True,
    next_run=None,
    last_run=None,
    run_count=0,
    last_task_id=None,
    created_at=datetime.now(),
)
serialized = admin_response.model_dump(by_alias=True)
assert "scheduleId" in serialized
assert "taskType" in serialized
assert "payloadTemplate" in serialized
assert "cronExpression" in serialized
assert "isActive" in serialized
assert "lastTaskId" in serialized
assert "createdAt" in serialized
assert "task_type" not in serialized  # No snake_case
print("✅ AdminScheduleResponse camelCase serialization works")

print("\n✅ All tests passed!")
```

### 3. Backward Compatibility Test
```python
# Test that snake_case still works (populate_by_name=True)
podcast_request_snake = PodcastScheduleCreateRequest(
    cron_expression="0 10 * * *",  # snake_case
    description="Test backward compatibility",
    is_active=False,  # snake_case
)
assert podcast_request_snake.cron_expression == "0 10 * * *"
assert podcast_request_snake.is_active is False
print("✅ Backward compatibility with snake_case works")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods
- ❌ Modify database field names
- ❌ Change default values
- ❌ Remove backward compatibility (populate_by_name=True is required)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax from dict to ConfigDict
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order
- ✅ Update payload_template examples to use camelCase

---

## Summary of Changes

| Model | Fields with Aliases | Config Updated |
|-------|-------------------|----------------|
| PodcastScheduleCreateRequest | 2 | ✅ |
| PodcastScheduleUpdateRequest | 1 | ✅ |
| PodcastScheduleResponse | 9 | ✅ |
| AdminScheduleCreateRequest | 4 | ✅ |
| AdminScheduleUpdateRequest | 2 | ✅ |
| AdminScheduleResponse | 10 | ✅ |
| **TOTAL** | **28 fields** | **6 models** |

---

## Expected Outcome

After applying these changes:

1. ✅ Backend accepts camelCase requests from frontend
2. ✅ Backend returns camelCase responses to frontend
3. ✅ Backend still accepts snake_case (backward compatibility)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/backend
python -m pytest tests/unit/schemas/ -v -k scheduled
python -m pytest tests/integration/api/v1/test_schedules.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/schedules-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/schedules-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/schedules-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the 1 schema file with the exact changes specified above for all 6 models. Preserve all existing code except where explicitly instructed to modify.
