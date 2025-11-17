# AI Agent Prompt: Update Podcasts Core API Pydantic Models

**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Target Files**: 4 backend schema files
**Task**: Add camelCase aliases to 16 Pydantic models (~98 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Podcasts Core API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` OR `serialization_alias="camelCase"` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to request schemas
- ✅ Add `model_config = ConfigDict(from_attributes=True)` to response schemas (no populate_by_name needed)
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## Important Distinction: Request vs Response Schemas

### Request Schemas (POST/PUT/PATCH bodies)
Use `alias="camelCase"` with `populate_by_name=True`:
```python
class PodcastCreate(BaseModel):
    language_code: str = Field(..., alias="languageCode")
    model_config = ConfigDict(populate_by_name=True)  # Accepts BOTH snake_case AND camelCase
```

### Response Schemas (GET responses)
Use `serialization_alias="camelCase"` only (one-way, output only):
```python
class PodcastResponse(BaseModel):
    language_code: str = Field(..., serialization_alias="languageCode")
    model_config = ConfigDict(from_attributes=True)  # NOT populate_by_name
```

---

## Import Requirements

Ensure these imports are present in all schema files:

```python
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, List, Literal
from datetime import datetime
```

---

## Files to Update

### File 1: `backend/app/schemas/podcast.py` (6 models, ~40 fields) - CRITICAL
### File 2: `backend/app/schemas/user_podcast.py` (7 models, ~30 fields) - HIGH
### File 3: `backend/app/schemas/public_podcast.py` (3 models, ~25 fields) - HIGH
### File 4: `backend/app/schemas/content_area.py` (1 model, ~8 fields) - MEDIUM

---

## File 1: backend/app/schemas/podcast.py

**Location**: `/home/user/podforger/backend/app/schemas/podcast.py`

### Model 1.1: PodcastCreate (Request Schema)

**Current Code** (lines 15-46):
```python
class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")
    language_code: str = Field(
        default="en", pattern="^[a-z]{2}$", description="ISO 639-1 language code"
    )
    target_duration_minutes: int = Field(
        default=15, ge=5, le=120, description="Target episode duration (5-120 minutes)"
    )
    topic_focus: str | None = Field(None, max_length=500, description="Topic focus description")
    eligible_host_casters: list[int] | None = Field(
        default=None, description="List of eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        default=None, description="List of eligible guest caster IDs"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "language_code": "en",
                "target_duration_minutes": 20,
                "topic_focus": "Technology, startups, AI",
                "eligible_host_casters": [1, 2],
                "eligible_guest_casters": [3, 4],
            }
        }
    }
```

**Required Fix**:
```python
from pydantic import Field, ConfigDict

class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")

    # ✅ Add alias="languageCode"
    language_code: str = Field(
        default="en",
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode"  # ✅ NEW - accepts camelCase from frontend
    )

    # ✅ Add alias="targetDurationMinutes"
    target_duration_minutes: int = Field(
        default=15,
        ge=5,
        le=120,
        description="Target episode duration (5-120 minutes)",
        alias="targetDurationMinutes"  # ✅ NEW
    )

    # ✅ Add alias="topicFocus"
    topic_focus: str | None = Field(
        None,
        max_length=500,
        description="Topic focus description",
        alias="topicFocus"  # ✅ NEW
    )

    # ✅ Add alias="eligibleHostCasters"
    eligible_host_casters: list[int] | None = Field(
        default=None,
        description="List of eligible host caster IDs",
        alias="eligibleHostCasters"  # ✅ NEW
    )

    # ✅ Add alias="eligibleGuestCasters"
    eligible_guest_casters: list[int] | None = Field(
        default=None,
        description="List of eligible guest caster IDs",
        alias="eligibleGuestCasters"  # ✅ NEW
    )

    # ✅ Replace dict-based config with ConfigDict + populate_by_name
    model_config = ConfigDict(
        populate_by_name=True,  # ✅ CRITICAL: Accept both camelCase AND snake_case
        json_schema_extra={
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "languageCode": "en",  # ✅ Update example to camelCase
                "targetDurationMinutes": 20,
                "topicFocus": "Technology, startups, AI",
                "eligibleHostCasters": [1, 2],
                "eligibleGuestCasters": [3, 4],
            }
        }
    )
```

**Fields Updated**: 5
- `language_code` → `languageCode`
- `target_duration_minutes` → `targetDurationMinutes`
- `topic_focus` → `topicFocus`
- `eligible_host_casters` → `eligibleHostCasters`
- `eligible_guest_casters` → `eligibleGuestCasters`

---

### Model 1.2: PodcastUpdate (Request Schema)

**Current Code** (lines 49-76):
```python
class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")
    language_code: str | None = Field(
        None, pattern="^[a-z]{2}$", description="ISO 639-1 language code"
    )
    target_duration_minutes: int | None = Field(
        None, ge=5, le=120, description="Target episode duration"
    )
    topic_focus: str | None = Field(None, max_length=500, description="Topic focus description")
    eligible_host_casters: list[int] | None = Field(
        None, description="List of eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        None, description="List of eligible guest caster IDs"
    )
    content_area_ids: List[int] | None = Field(
        None, max_length=5, description="List of content area IDs (max 5)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {"title": "Updated Podcast Title", "target_duration_minutes": 30}
        }
    }
```

**Required Fix**:
```python
class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")

    # ✅ Add aliases for all snake_case fields
    language_code: str | None = Field(
        None,
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode"  # ✅ NEW
    )

    target_duration_minutes: int | None = Field(
        None,
        ge=5,
        le=120,
        description="Target episode duration",
        alias="targetDurationMinutes"  # ✅ NEW
    )

    topic_focus: str | None = Field(
        None,
        max_length=500,
        description="Topic focus description",
        alias="topicFocus"  # ✅ NEW
    )

    eligible_host_casters: list[int] | None = Field(
        None,
        description="List of eligible host caster IDs",
        alias="eligibleHostCasters"  # ✅ NEW
    )

    eligible_guest_casters: list[int] | None = Field(
        None,
        description="List of eligible guest caster IDs",
        alias="eligibleGuestCasters"  # ✅ NEW
    )

    content_area_ids: List[int] | None = Field(
        None,
        max_length=5,
        description="List of content area IDs (max 5)",
        alias="contentAreaIds"  # ✅ NEW
    )

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "targetDurationMinutes": 30  # ✅ camelCase
            }
        }
    )
```

**Fields Updated**: 6
- `language_code` → `languageCode`
- `target_duration_minutes` → `targetDurationMinutes`
- `topic_focus` → `topicFocus`
- `eligible_host_casters` → `eligibleHostCasters`
- `eligible_guest_casters` → `eligibleGuestCasters`
- `content_area_ids` → `contentAreaIds`

---

### Model 1.3: PodcastResponse (Response Schema)

**Note**: This model already has `serialization_alias` for most fields! Just verify ConfigDict is correct.

**Current Code** (lines 78-118):
```python
class PodcastResponse(BaseModel):
    """Schema for podcast response."""

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")
    eligible_host_casters: list[int] | None = Field(..., serialization_alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(..., serialization_alias="eligibleGuestCasters")
    content_areas: List[ContentAreaResponse] = Field(..., serialization_alias="contentAreas")
    content_area_ids: List[int] = Field(..., serialization_alias="contentAreaIds")
    is_active: bool = Field(..., serialization_alias="isActive")
    created_date: datetime = Field(..., serialization_alias="createdDate")

    model_config = {"from_attributes": True}
```

**Required Fix** (minimal - just update ConfigDict syntax):
```python
class PodcastResponse(BaseModel):
    """Schema for podcast response."""

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")
    eligible_host_casters: list[int] | None = Field(..., serialization_alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(..., serialization_alias="eligibleGuestCasters")
    content_areas: List[ContentAreaResponse] = Field(..., serialization_alias="contentAreas")
    content_area_ids: List[int] = Field(..., serialization_alias="contentAreaIds")
    is_active: bool = Field(..., serialization_alias="isActive")
    created_date: datetime = Field(..., serialization_alias="createdDate")

    model_config = ConfigDict(from_attributes=True)  # ✅ Updated to ConfigDict (do NOT add populate_by_name)
```

**Note**: Response schemas use `serialization_alias` (one-way output only). Do NOT add `populate_by_name=True` to response schemas.

---

### Model 1.4: PodcastList (Response Schema)

**Current Code** (lines 139-170):
```python
class PodcastList(BaseModel):
    """Schema for paginated podcast list response."""

    items: list[PodcastResponse] = Field(..., description="List of podcasts")
    total_count: int = Field(..., description="Total number of podcasts matching filter")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [],
                "total_count": 1,
                "page": 1,
                "page_size": 20,
            }
        }
    }
```

**Required Fix**:
```python
class PodcastList(BaseModel):
    """Schema for paginated podcast list response."""

    items: list[PodcastResponse] = Field(..., description="List of podcasts")

    # ✅ Add serialization_alias for pagination fields
    total_count: int = Field(
        ...,
        description="Total number of podcasts matching filter",
        serialization_alias="totalCount"  # ✅ NEW (output only)
    )

    page: int = Field(..., description="Current page number")

    page_size: int = Field(
        ...,
        description="Items per page",
        serialization_alias="pageSize"  # ✅ NEW (output only)
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "totalCount": 1,  # ✅ camelCase
                "page": 1,
                "pageSize": 20,  # ✅ camelCase
            }
        }
    )
```

**Fields Updated**: 2
- `total_count` → `totalCount`
- `page_size` → `pageSize`

---

### Model 1.5: PodcastStats (Response Schema)

**Current Code** (lines 172-190):
```python
class PodcastStats(BaseModel):
    """Schema for podcast statistics response."""

    episode_count: int = Field(..., description="Total number of episodes")
    last_episode_date: datetime | None = Field(None, description="Date of last episode")
    total_duration_minutes: int = Field(
        ..., description="Total duration of all episodes in minutes"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "episode_count": 15,
                "last_episode_date": "2025-10-24T14:00:00Z",
                "total_duration_minutes": 450,
            }
        }
    }
```

**Required Fix**:
```python
class PodcastStats(BaseModel):
    """Schema for podcast statistics response."""

    # ✅ Add serialization_alias for all snake_case fields
    episode_count: int = Field(
        ...,
        description="Total number of episodes",
        serialization_alias="episodeCount"  # ✅ NEW
    )

    last_episode_date: datetime | None = Field(
        None,
        description="Date of last episode",
        serialization_alias="lastEpisodeDate"  # ✅ NEW
    )

    total_duration_minutes: int = Field(
        ...,
        description="Total duration of all episodes in minutes",
        serialization_alias="totalDurationMinutes"  # ✅ NEW
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episodeCount": 15,  # ✅ camelCase
                "lastEpisodeDate": "2025-10-24T14:00:00Z",
                "totalDurationMinutes": 450,
            }
        }
    )
```

**Fields Updated**: 3
- `episode_count` → `episodeCount`
- `last_episode_date` → `lastEpisodeDate`
- `total_duration_minutes` → `totalDurationMinutes`

---

### Model 1.6: UserPodcastCreate (Request Schema)

**Current Code** (lines 192-209):
```python
class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    user_id: int = Field(..., gt=0, description="User ID to add")
    role: str = Field(
        ..., pattern="^(owner|editor|viewer)$", description="User role (owner/editor/viewer)"
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is one of allowed values."""
        if v not in ("owner", "editor", "viewer"):
            raise ValueError("Role must be owner, editor, or viewer")
        return v

    model_config = {"json_schema_extra": {"example": {"user_id": 2, "role": "editor"}}}
```

**Required Fix**:
```python
class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    # ✅ Add alias="userId"
    user_id: int = Field(
        ...,
        gt=0,
        description="User ID to add",
        alias="userId"  # ✅ NEW
    )

    role: str = Field(
        ...,
        pattern="^(owner|editor|viewer)$",
        description="User role (owner/editor/viewer)"
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is one of allowed values."""
        if v not in ("owner", "editor", "viewer"):
            raise ValueError("Role must be owner, editor, or viewer")
        return v

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "userId": 2,  # ✅ camelCase
                "role": "editor"
            }
        }
    )
```

**Fields Updated**: 1
- `user_id` → `userId`

---

**File 1 Summary**: 6 models updated, ~40 fields with aliases

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.podcast import PodcastCreate, PodcastUpdate, PodcastResponse, PodcastList, PodcastStats, UserPodcastCreate; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.podcast import PodcastCreate, PodcastUpdate

# Test PodcastCreate accepts camelCase
podcast_data_camel = {
    "title": "Tech Podcast",
    "description": "A tech podcast",
    "languageCode": "en",  # camelCase
    "targetDurationMinutes": 20,  # camelCase
    "topicFocus": "Technology",
    "eligibleHostCasters": [1, 2],
    "eligibleGuestCasters": [3, 4],
}
podcast = PodcastCreate(**podcast_data_camel)
assert podcast.language_code == "en"
assert podcast.target_duration_minutes == 20
print("✅ CamelCase acceptance works")

# Test backward compatibility (snake_case still works)
podcast_data_snake = {
    "title": "Tech Podcast",
    "language_code": "en",  # snake_case
    "target_duration_minutes": 20,  # snake_case
}
podcast2 = PodcastCreate(**podcast_data_snake)
assert podcast2.language_code == "en"
print("✅ Backward compatibility (snake_case) works")
```

### 3. Serialization Test
```python
from app.schemas.podcast import PodcastResponse
from datetime import datetime

# Test camelCase serialization
podcast_response = PodcastResponse(
    podcast_id=1,
    title="Tech Podcast",
    description="A tech podcast",
    language_code="en",
    target_duration_minutes=20,
    topic_focus="Technology",
    eligible_host_casters=[1, 2],
    eligible_guest_casters=[3, 4],
    content_areas=[],
    content_area_ids=[],
    is_active=True,
    created_date=datetime.now()
)

serialized = podcast_response.model_dump(by_alias=True)

# Should have camelCase keys
assert "podcastId" in serialized
assert "languageCode" in serialized
assert "targetDurationMinutes" in serialized
assert "eligibleHostCasters" in serialized
assert "isActive" in serialized
assert "createdDate" in serialized

# snake_case should NOT appear
assert "podcast_id" not in serialized
assert "language_code" not in serialized
print("✅ CamelCase serialization works")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods
- ❌ Modify database field names
- ❌ Change default values
- ❌ Add `populate_by_name=True` to response schemas (only request schemas)
- ❌ Remove backward compatibility

**DO**:
- ✅ Add `alias="camelCase"` to request schema fields
- ✅ Use `serialization_alias="camelCase"` for response schema fields (if not already present)
- ✅ Add `ConfigDict(populate_by_name=True)` to request schemas only
- ✅ Update ConfigDict syntax from dict to ConfigDict()
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Update examples to use camelCase

---

## Summary of Changes for File 1

| Model | Type | Fields Updated | Config Changes |
|-------|------|----------------|----------------|
| PodcastCreate | Request | 5 | ✅ Add populate_by_name=True |
| PodcastUpdate | Request | 6 | ✅ Add populate_by_name=True |
| PodcastResponse | Response | 0 | ✅ Update to ConfigDict only (already has serialization_alias) |
| PodcastList | Response | 2 | ✅ Update to ConfigDict |
| PodcastStats | Response | 3 | ✅ Update to ConfigDict |
| UserPodcastCreate | Request | 1 | ✅ Add populate_by_name=True |
| **TOTAL** | - | **17 fields** | **6 models** |

---

## Expected Outcome

After applying these changes to File 1:

1. ✅ Backend accepts camelCase requests from frontend
2. ✅ Backend returns camelCase responses to frontend
3. ✅ Backend still accepts snake_case (backward compatibility)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)

---

## Validation Command

After making changes to File 1, run:
```bash
cd /home/user/podforger/backend
python -m pytest tests/unit/schemas/test_podcast_schemas.py -v
python -m pytest tests/integration/api/v1/test_podcasts.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/podcasts-core-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/podcasts-core-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/podcasts-core-frontend-mismatches.md`

---

## Files 2, 3, 4 (Additional Updates)

The remaining files follow the same pattern. See the reference document for complete details:
- File 2: `backend/app/schemas/user_podcast.py` - 7 models, ~30 fields
- File 3: `backend/app/schemas/public_podcast.py` - 3 models, ~25 fields
- File 4: `backend/app/schemas/content_area.py` - 1 model, ~8 fields

**Pattern**: Same approach - add aliases to request schemas (with populate_by_name), add serialization_alias to response schemas.

---

**Agent Instructions**: Read this entire document, then update `backend/app/schemas/podcast.py` with the exact changes specified above. Focus on File 1 first (6 models). Preserve all existing code except where explicitly instructed to modify. After File 1 is complete and tested, proceed to Files 2-4 using the same pattern.
