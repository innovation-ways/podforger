# Design Document: Podcast Creation Wizard - Backend Phase 2

**Document ID**: `DD-F004-Backend-Phase2-Schemas-Services`
**Status**: `DRAFT`
**Created**: 2025-11-06
**Prerequisites**: DD-F004-Backend-Phase1 (Database completed)

---

## Overview

This document covers the Pydantic schemas and service layer implementation for the podcast creation wizard, focusing on:
- CamelCase conversion for frontend compatibility
- Request/response validation
- Cover image management service
- Caster reference filtering service
- Configuration service
- Podcast creation business logic

**Related Documents**:
- Phase 1: DD-F004-Backend-Podcast-Creation-Wizard.md (Database)
- Phase 3: DD-F004-Backend-Phase3-API-Endpoints.md
- Phase 4: DD-F004-Backend-Phase4-Scheduling-Integration.md

---

## 1. Pydantic Schemas with CamelCase Aliases

### 1.1 Design Decisions

**CamelCase Strategy**:
- Use Pydantic `Field(alias="camelCaseName")` for all fields
- Enable `populate_by_name = True` to accept both formats
- Use `by_alias=True` when serializing responses
- Backend uses snake_case internally, API uses camelCase externally

**Validation Strategy**:
- Field-level validators for individual fields
- Model-level validators for cross-field logic
- Clear error messages for frontend display

### 1.2 Complete Schema File

**File**: `backend/app/schemas/podcast_wizard.py`

```python
"""
Pydantic schemas for Podcast Creation Wizard (DD-F004 Phase 2).
All schemas support camelCase for frontend compatibility.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator, model_validator

# ==================== Nested Configuration Models ====================

class SegmentConfig(BaseModel):
    """Configuration for individual episode segment"""
    included: bool = Field(..., description="Whether segment is included")
    estimatedMinutes: Optional[int] = Field(
        None,
        alias="estimatedMinutes",
        description="System-calculated duration (intro/intermission/outro)"
    )
    targetMinutes: Optional[int] = Field(
        None,
        alias="targetMinutes",
        description="User-specified target duration (news/topics)"
    )

    model_config = {
        "populate_by_name": True
    }


class SegmentMix(BaseModel):
    """Episode segment configuration with validation"""
    totalDurationMinutes: int = Field(
        ...,
        alias="totalDurationMinutes",
        ge=10,
        le=60,
        description="Total episode duration (10-60 minutes)"
    )
    segments: dict[str, SegmentConfig] = Field(
        ...,
        description="Segment configurations keyed by segment type"
    )

    @model_validator(mode='after')
    def validate_segment_mix(self):
        """
        Validate segment duration logic and constraints.

        Rules:
        1. Intro and outro are mandatory
        2. At least one of news OR topics must be included
        3. Intermission only if BOTH news and topics included
        4. Duration validation: content + overhead ≤ total
        """
        segments = self.segments

        # Rule 1: Intro and outro mandatory
        if not segments.get('intro', {}).get('included'):
            raise ValueError("Intro segment is mandatory")
        if not segments.get('outro', {}).get('included'):
            raise ValueError("Outro segment is mandatory")

        # Rule 2: At least one content segment
        has_news = segments.get('news', {}).get('included', False)
        has_topics = segments.get('topics', {}).get('included', False)
        if not (has_news or has_topics):
            raise ValueError("Must include news, topics, or both")

        # Rule 3: Intermission logic
        has_intermission = segments.get('intermission', {}).get('included', False)
        if has_intermission and not (has_news and has_topics):
            raise ValueError("Intermission only allowed when both news and topics are selected")
        if (has_news and has_topics) and not has_intermission:
            raise ValueError("Intermission required when both news and topics are selected")

        # Rule 4: Duration validation
        total_content = 0

        if has_news:
            news_duration = segments['news'].get('targetMinutes')
            if not news_duration or news_duration < 5:
                raise ValueError("News segment must be at least 5 minutes")
            total_content += news_duration

        if has_topics:
            topics_duration = segments['topics'].get('targetMinutes')
            if not topics_duration or topics_duration < 10:
                raise ValueError("Topics segment must be at least 10 minutes")
            total_content += topics_duration

        # Fixed overhead: intro (1) + intermission (1 if applicable) + outro (1)
        fixed_overhead = 3 if has_intermission else 2

        if total_content + fixed_overhead > self.totalDurationMinutes:
            available = self.totalDurationMinutes - fixed_overhead
            raise ValueError(
                f"Content duration ({total_content} min) + overhead ({fixed_overhead} min) "
                f"exceeds total ({self.totalDurationMinutes} min). "
                f"Maximum content duration available: {available} minutes"
            )

        return self

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "totalDurationMinutes": 30,
                "segments": {
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 12},
                    "intermission": {"included": True, "estimatedMinutes": 1},
                    "topics": {"included": True, "targetMinutes": 14},
                    "outro": {"included": True, "estimatedMinutes": 1}
                }
            }
        }
    }


class PublicationSchedule(BaseModel):
    """Publication schedule configuration"""
    dayOfWeek: Optional[int] = Field(
        None,
        alias="dayOfWeek",
        ge=1,
        le=7,
        description="Day of week (1=Monday, 7=Sunday, ISO 8601) - for weekly frequency"
    )
    days: Optional[List[int]] = Field(
        None,
        alias="days",
        description="Multiple days (1-7, ISO 8601) - for weekly_custom frequency"
    )
    dayOfMonth: Optional[int] = Field(
        None,
        alias="dayOfMonth",
        ge=1,
        le=31,
        description="Day of month (1-31) - for monthly frequency"
    )
    timeOfDay: str = Field(
        ...,
        alias="timeOfDay",
        pattern=r"^([01]\d|2[0-3]):([0-5]\d)$",
        description="Time in HH:MM format (24-hour)"
    )

    @field_validator('dayOfWeek')
    @classmethod
    def validate_day_of_week(cls, v):
        """Validate ISO weekday: 1 (Monday) to 7 (Sunday)"""
        if v is not None and not (1 <= v <= 7):
            raise ValueError("dayOfWeek must be 1-7 (Monday-Sunday, ISO 8601)")
        return v

    @field_validator('days')
    @classmethod
    def validate_days(cls, v):
        """Validate days array for weekly_custom frequency"""
        if v is not None:
            # All days must be 1-7 (ISO 8601)
            if not all(1 <= day <= 7 for day in v):
                raise ValueError("All days must be 1-7 (Monday-Sunday, ISO 8601)")

            # No duplicate days
            if len(v) != len(set(v)):
                raise ValueError("Days must be unique")

            # At least one day
            if len(v) == 0:
                raise ValueError("At least one day required for weekly_custom frequency")

        return v

    @field_validator('dayOfMonth')
    @classmethod
    def validate_day_of_month(cls, v):
        """Validate day of month: 1-31"""
        if v is not None and not (1 <= v <= 31):
            raise ValueError("dayOfMonth must be 1-31")
        return v

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "examples": [
                {
                    "description": "Daily schedule",
                    "value": {"timeOfDay": "09:00"}
                },
                {
                    "description": "Weekly schedule (Mondays)",
                    "value": {"dayOfWeek": 1, "timeOfDay": "09:00"}
                },
                {
                    "description": "Weekly custom (Mon, Wed, Fri)",
                    "value": {"days": [1, 3, 5], "timeOfDay": "09:00"}
                },
                {
                    "description": "Monthly schedule (15th of month)",
                    "value": {"dayOfMonth": 15, "timeOfDay": "09:00"}
                }
            ]
        }
    }


# ==================== Request Schemas ====================

class CoverImageUploadResponse(BaseModel):
    """Response after successful cover image upload"""
    url: str = Field(..., description="Base64 data URL for immediate preview")
    contentType: str = Field(..., alias="contentType", description="Image MIME type")
    sizeBytes: int = Field(..., alias="sizeBytes", description="Image size in bytes")

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "url": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
                "contentType": "image/jpeg",
                "sizeBytes": 245678
            }
        }
    }


class PodcastCreateRequest(BaseModel):
    """Request schema for podcast creation via wizard"""

    # Step 1: Basic Info
    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str = Field(..., min_length=1, max_length=1500, description="Podcast description")
    language: str = Field(..., pattern=r"^[a-z]{2}$", description="ISO 639-1 language code (e.g., 'en', 'es')")
    coverImageData: Optional[str] = Field(
        None,
        alias="coverImageData",
        description="Base64 encoded image data (optional, placeholder used if omitted)"
    )

    # Step 2: Episode Configuration
    targetDurationMinutes: int = Field(
        ...,
        alias="targetDurationMinutes",
        ge=10,
        le=60,
        description="Target episode duration (10-60 minutes)"
    )
    segmentMix: SegmentMix = Field(..., alias="segmentMix", description="Episode segment configuration")

    # Step 3: Scheduling
    episodeFrequency: str = Field(
        ...,
        alias="episodeFrequency",
        pattern=r"^(daily|weekly|weekly_custom|monthly|manual)$",
        description="Episode generation frequency"
    )
    publicationSchedule: Optional[PublicationSchedule] = Field(
        None,
        alias="publicationSchedule",
        description="Schedule configuration (required unless frequency is 'manual')"
    )

    # Step 4: Casters
    hostCasterId: int = Field(..., alias="hostCasterId", gt=0, description="Host caster reference ID")
    guestCasterIds: List[int] = Field(
        ...,
        alias="guestCasterIds",
        description="Guest caster reference IDs (can be empty list)"
    )

    # Step 5: Content Areas
    contentAreaIds: List[int] = Field(
        ...,
        alias="contentAreaIds",
        min_length=1,
        max_length=3,
        description="1-3 content area IDs"
    )

    @field_validator('episodeFrequency')
    @classmethod
    def validate_episode_frequency(cls, v):
        """Validate episode frequency enum"""
        valid = ['daily', 'weekly', 'weekly_custom', 'monthly', 'manual']
        if v not in valid:
            raise ValueError(f"episodeFrequency must be one of {valid}")
        return v

    @model_validator(mode='after')
    def validate_schedule_based_on_frequency(self):
        """
        Validate publication schedule based on episode frequency.

        Rules:
        - manual: no schedule required
        - daily: timeOfDay only
        - weekly: timeOfDay + dayOfWeek
        - weekly_custom: timeOfDay + days array
        - monthly: timeOfDay + dayOfMonth
        """
        freq = self.episodeFrequency
        schedule = self.publicationSchedule

        if freq == 'manual':
            if schedule is not None:
                raise ValueError("publicationSchedule must be null for manual frequency")
        else:
            if schedule is None:
                raise ValueError(f"publicationSchedule required for {freq} frequency")

            if freq == 'weekly':
                if schedule.dayOfWeek is None:
                    raise ValueError("dayOfWeek required for weekly frequency")
                if schedule.days is not None:
                    raise ValueError("Use episodeFrequency='weekly_custom' for multiple days")
                if schedule.dayOfMonth is not None:
                    raise ValueError("dayOfMonth not allowed for weekly frequency")

            elif freq == 'weekly_custom':
                if not schedule.days:
                    raise ValueError("days array required for weekly_custom frequency")
                if schedule.dayOfWeek is not None:
                    raise ValueError("Use dayOfWeek only for weekly frequency, not weekly_custom")
                if schedule.dayOfMonth is not None:
                    raise ValueError("dayOfMonth not allowed for weekly_custom frequency")

            elif freq == 'monthly':
                if schedule.dayOfMonth is None:
                    raise ValueError("dayOfMonth required for monthly frequency")
                if schedule.dayOfWeek is not None or schedule.days is not None:
                    raise ValueError("monthly frequency only requires timeOfDay and dayOfMonth")

            elif freq == 'daily':
                if schedule.dayOfWeek is not None or schedule.days is not None or schedule.dayOfMonth is not None:
                    raise ValueError("daily frequency only requires timeOfDay")

        return self

    @field_validator('guestCasterIds')
    @classmethod
    def validate_unique_guest_casters(cls, v):
        """Ensure no duplicate guest casters"""
        if len(v) != len(set(v)):
            raise ValueError("guestCasterIds must be unique")
        return v

    @model_validator(mode='after')
    def validate_host_not_in_guests(self):
        """Ensure host caster not also listed as guest"""
        if self.hostCasterId in self.guestCasterIds:
            raise ValueError("hostCasterId cannot also be in guestCasterIds")
        return self

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "title": "Tech News Daily",
                "description": "Your daily dose of technology news and analysis from industry experts.",
                "language": "en",
                "coverImageData": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
                "targetDurationMinutes": 30,
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 12},
                        "intermission": {"included": True, "estimatedMinutes": 1},
                        "topics": {"included": True, "targetMinutes": 14},
                        "outro": {"included": True, "estimatedMinutes": 1}
                    }
                },
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "hostCasterId": 1,
                "guestCasterIds": [2, 3, 4],
                "contentAreaIds": [1, 2]
            }
        }
    }


class PodcastUpdateRequest(BaseModel):
    """Request schema for partial podcast updates (PATCH)"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1, max_length=1500)
    language: Optional[str] = Field(None, pattern=r"^[a-z]{2}$")
    coverImageData: Optional[str] = Field(None, alias="coverImageData")
    targetDurationMinutes: Optional[int] = Field(None, alias="targetDurationMinutes", ge=10, le=60)
    segmentMix: Optional[SegmentMix] = Field(None, alias="segmentMix")
    episodeFrequency: Optional[str] = Field(None, alias="episodeFrequency")
    publicationSchedule: Optional[PublicationSchedule] = Field(None, alias="publicationSchedule")
    hostCasterId: Optional[int] = Field(None, alias="hostCasterId", gt=0)
    guestCasterIds: Optional[List[int]] = Field(None, alias="guestCasterIds")
    contentAreaIds: Optional[List[int]] = Field(None, alias="contentAreaIds", min_length=1, max_length=3)

    model_config = {
        "populate_by_name": True
    }


class PodcastPublishRequest(BaseModel):
    """Request to toggle podcast public/private status"""
    isPublic: bool = Field(..., alias="isPublic", description="Public visibility flag")

    model_config = {
        "populate_by_name": True
    }


# ==================== Response Schemas ====================

class ContentAreaResponse(BaseModel):
    """Content area for wizard step"""
    contentAreaId: int = Field(..., alias="contentAreaId")
    name: str
    slug: str
    description: str
    iconName: Optional[str] = Field(None, alias="iconName")
    displayOrder: int = Field(..., alias="displayOrder")
    isActive: bool = Field(..., alias="isActive")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True
    }


class CasterReferenceResponse(BaseModel):
    """Caster reference response with camelCase"""
    casterRefId: int = Field(..., alias="casterRefId")
    contentAreaSlug: str = Field(..., alias="contentAreaSlug")
    casterName: str = Field(..., alias="casterName")
    casterBio: str = Field(..., alias="casterBio")
    personalityTraits: Optional[str] = Field(None, alias="personalityTraits")
    expertiseAreas: Optional[List[str]] = Field(None, alias="expertiseAreas")
    voiceFilename: str = Field(..., alias="voiceFilename")
    languageCode: str = Field(..., alias="languageCode")
    isActive: bool = Field(..., alias="isActive")
    hasAvatar: bool = Field(..., alias="hasAvatar", description="Whether avatar image exists")
    hasVoiceSample: bool = Field(..., alias="hasVoiceSample", description="Whether voice sample exists")
    avatarUrl: Optional[str] = Field(None, alias="avatarUrl", description="URL to fetch avatar")
    voiceSampleUrl: Optional[str] = Field(None, alias="voiceSampleUrl", description="URL to fetch voice sample")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True
    }


class PodcastResponse(BaseModel):
    """Podcast response with full camelCase conversion"""
    podcastId: int = Field(..., alias="podcastId")
    userId: int = Field(..., alias="userId")
    title: str
    description: Optional[str] = None
    language: str  # Converted from language_code
    coverImageUrl: Optional[str] = Field(None, alias="coverImageUrl")
    status: str
    isPublic: bool = Field(..., alias="isPublic")
    targetDurationMinutes: int = Field(..., alias="targetDurationMinutes")
    segmentMix: dict = Field(..., alias="segmentMix")
    episodeFrequency: str = Field(..., alias="episodeFrequency")
    publicationSchedule: Optional[dict] = Field(None, alias="publicationSchedule")
    hostCasterId: Optional[int] = Field(None, alias="hostCasterId")
    guestCasterIds: List[int] = Field(default_factory=list, alias="guestCasterIds")
    contentAreaIds: List[int] = Field(default_factory=list, alias="contentAreaIds")
    isActive: bool = Field(..., alias="isActive")
    createdDate: datetime = Field(..., alias="createdDate")
    archivedAt: Optional[datetime] = Field(None, alias="archivedAt")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "podcastId": 1,
                "userId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news and analysis",
                "language": "en",
                "coverImageUrl": "/api/v1/podcasts/1/cover",
                "status": "active",
                "isPublic": False,
                "targetDurationMinutes": 30,
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 12},
                        "intermission": {"included": True, "estimatedMinutes": 1},
                        "topics": {"included": True, "targetMinutes": 14},
                        "outro": {"included": True, "estimatedMinutes": 1}
                    }
                },
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "hostCasterId": 1,
                "guestCasterIds": [2, 3],
                "contentAreaIds": [1, 2],
                "isActive": True,
                "createdDate": "2025-11-06T10:00:00Z",
                "archivedAt": None
            }
        }
    }
```

---

## 2. Service Layer Implementation

### 2.1 Cover Image Service

**File**: `backend/app/services/cover_image_service.py`

```python
"""
Cover image management service for DD-F004 Phase 2.
Handles validation, encoding, streaming, and placeholder generation.
"""
import base64
from io import BytesIO
from typing import Tuple
from fastapi import HTTPException, status
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.config_service import get_config_value


async def validate_cover_image(
    db: AsyncSession,
    image_data: bytes,
    content_type: str
) -> None:
    """
    Validate cover image size and type.

    Args:
        db: Database session for config access
        image_data: Raw image bytes
        content_type: MIME type (e.g., 'image/jpeg')

    Raises:
        HTTPException: If validation fails (400 Bad Request)
    """
    # Check content type
    allowed_types = ['image/jpeg', 'image/png', 'image/webp']
    if content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image type '{content_type}'. Allowed: {', '.join(allowed_types)}"
        )

    # Check size limit from config
    max_size_mb = await get_config_value(db, 'global', 'max_cover_image_size_mb', 4)
    max_size_bytes = int(max_size_mb) * 1024 * 1024

    actual_size_mb = len(image_data) / 1024 / 1024
    if len(image_data) > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image exceeds {max_size_mb}MB limit (uploaded: {actual_size_mb:.2f}MB)"
        )

    # Validate it's actually a valid image
    try:
        img = Image.open(BytesIO(image_data))
        img.verify()

        # Optional: Check minimum dimensions (e.g., 400x400)
        img = Image.open(BytesIO(image_data))  # Re-open after verify
        width, height = img.size
        if width < 400 or height < 400:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image dimensions ({width}x{height}) too small. Minimum: 400x400"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted image file: {str(e)}"
        )


def encode_image_to_base64(image_data: bytes, content_type: str) -> str:
    """
    Encode image bytes to base64 data URL for frontend preview.

    Args:
        image_data: Raw image bytes
        content_type: MIME type

    Returns:
        Base64 data URL (e.g., 'data:image/jpeg;base64,/9j/4AAQ...')
    """
    encoded = base64.b64encode(image_data).decode('utf-8')
    return f"data:{content_type};base64,{encoded}"


def decode_base64_image(data_url: str) -> Tuple[bytes, str]:
    """
    Decode base64 data URL to image bytes.

    Args:
        data_url: Base64 data URL (with or without data: prefix)

    Returns:
        Tuple of (image_bytes, content_type)

    Raises:
        HTTPException: If decoding fails (400 Bad Request)
    """
    try:
        # Handle both formats: "data:image/jpeg;base64,..." and raw base64
        if data_url.startswith('data:'):
            # Extract content type and base64 data
            header, base64_data = data_url.split(',', 1)
            content_type = header.split(';')[0].split(':')[1]
        else:
            # Assume JPEG if no prefix
            base64_data = data_url
            content_type = 'image/jpeg'

        image_bytes = base64.b64decode(base64_data)
        return image_bytes, content_type

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to decode base64 image: {str(e)}"
        )


def generate_placeholder_image() -> Tuple[bytes, str]:
    """
    Generate a default placeholder cover image.

    Returns:
        Tuple of (image_bytes, content_type)
    """
    # Create a 400x400 purple gradient placeholder
    img = Image.new('RGB', (400, 400), color=(139, 92, 246))  # Tailwind purple-600

    # TODO: In production, use a pre-designed placeholder image
    # For now, simple solid color suffices

    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    buffer.seek(0)

    return buffer.getvalue(), 'image/jpeg'
```

### 2.2 Configuration Service

**File**: `backend/app/services/config_service.py`

```python
"""
Configuration service for accessing podforger_config table (DD-F004 Phase 2).
"""
from typing import Optional, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podforger_config import PodforgerConfig


async def get_config_value(
    db: AsyncSession,
    module: str,
    config_key: str,
    default: Any = None
) -> Any:
    """
    Get configuration value from podforger_config table with type conversion.

    Args:
        db: Database session
        module: Module name ('global', 'episodes', 'rss', etc.)
        config_key: Configuration key
        default: Default value if not found

    Returns:
        Configuration value with correct type conversion based on value_type

    Example:
        >>> max_size = await get_config_value(db, 'global', 'max_cover_image_size_mb', 4)
        >>> # Returns: 4 (int)
    """
    result = await db.execute(
        select(PodforgerConfig).where(
            PodforgerConfig.module == module,
            PodforgerConfig.config_key == config_key
        )
    )
    config = result.scalar_one_or_none()

    if config is None:
        return default

    # Type conversion based on value_type field
    value = config.config_value
    value_type = config.value_type

    if value_type == 'integer':
        return int(value)
    elif value_type == 'float':
        return float(value)
    elif value_type == 'boolean':
        return value.lower() in ('true', '1', 'yes')
    elif value_type == 'json':
        import json
        return json.loads(value)
    else:  # 'string'
        return value


async def get_all_config(
    db: AsyncSession,
    module: Optional[str] = None
) -> dict[str, Any]:
    """
    Get all configuration values for a module or globally.

    Args:
        db: Database session
        module: Module name (None for all modules)

    Returns:
        Dictionary of config_key -> value (type-converted)
    """
    query = select(PodforgerConfig)
    if module:
        query = query.where(PodforgerConfig.module == module)

    result = await db.execute(query)
    configs = result.scalars().all()

    config_dict = {}
    for config in configs:
        key = f"{config.module}.{config.config_key}"

        # Type conversion
        value = config.config_value
        if config.value_type == 'integer':
            value = int(value)
        elif config.value_type == 'float':
            value = float(value)
        elif config.value_type == 'boolean':
            value = value.lower() in ('true', '1', 'yes')
        elif config.value_type == 'json':
            import json
            value = json.loads(value)

        config_dict[key] = value

    return config_dict


async def set_config_value(
    db: AsyncSession,
    module: str,
    config_key: str,
    config_value: str,
    value_type: str = 'string',
    description: Optional[str] = None,
    is_editable: bool = True
) -> PodforgerConfig:
    """
    Set configuration value (update existing or insert new).

    Args:
        db: Database session
        module: Module name
        config_key: Configuration key
        config_value: Configuration value (as string)
        value_type: Type of value ('string', 'integer', 'boolean', 'json', 'float')
        description: Optional description
        is_editable: Whether users can edit this config

    Returns:
        Updated or created PodforgerConfig instance

    Example:
        >>> config = await set_config_value(
        ...     db, 'global', 'max_cover_image_size_mb', '5', 'integer'
        ... )
    """
    result = await db.execute(
        select(PodforgerConfig).where(
            PodforgerConfig.module == module,
            PodforgerConfig.config_key == config_key
        )
    )
    config = result.scalar_one_or_none()

    if config:
        # Update existing
        config.config_value = config_value
        config.value_type = value_type
        if description:
            config.description = description
        config.is_editable = is_editable
    else:
        # Create new
        config = PodforgerConfig(
            module=module,
            config_key=config_key,
            config_value=config_value,
            value_type=value_type,
            description=description,
            is_editable=is_editable
        )
        db.add(config)

    await db.commit()
    await db.refresh(config)
    return config
```

### 2.3 Caster Reference Service

**File**: `backend/app/services/caster_reference_service.py`

```python
"""
Caster reference service for DD-F004 Phase 2.
Handles filtering casters by content areas and serving media.
"""
from typing import List, Optional, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.caster_reference import CasterReference
from app.models.content_area import ContentArea
from app.schemas.podcast_wizard import CasterReferenceResponse


async def get_casters_by_content_areas(
    db: AsyncSession,
    content_area_slugs: List[str]
) -> List[CasterReference]:
    """
    Get active caster references filtered by content areas.

    Args:
        db: Database session
        content_area_slugs: List of content area slugs to filter by

    Returns:
        List of CasterReference instances matching the criteria

    Example:
        >>> casters = await get_casters_by_content_areas(db, ['technology', 'ai'])
        >>> # Returns casters relevant to technology or AI content areas
    """
    result = await db.execute(
        select(CasterReference)
        .where(
            CasterReference.content_area_slug.in_(content_area_slugs),
            CasterReference.is_active == True
        )
        .order_by(CasterReference.caster_name)
    )
    return list(result.scalars().all())


async def get_all_active_casters(db: AsyncSession) -> List[CasterReference]:
    """
    Get all active caster references (no filtering).

    Args:
        db: Database session

    Returns:
        List of all active CasterReference instances
    """
    result = await db.execute(
        select(CasterReference)
        .where(CasterReference.is_active == True)
        .order_by(CasterReference.content_area_slug, CasterReference.caster_name)
    )
    return list(result.scalars().all())


async def get_caster_reference_by_id(
    db: AsyncSession,
    caster_ref_id: int
) -> Optional[CasterReference]:
    """
    Get caster reference by ID.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        CasterReference instance or None if not found
    """
    result = await db.execute(
        select(CasterReference).where(
            CasterReference.caster_ref_id == caster_ref_id
        )
    )
    return result.scalar_one_or_none()


async def get_caster_avatar(
    db: AsyncSession,
    caster_ref_id: int
) -> Tuple[bytes, str]:
    """
    Get caster avatar image for streaming.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        Tuple of (image_bytes, content_type)

    Raises:
        HTTPException: 404 if caster or avatar not found
    """
    caster_ref = await get_caster_reference_by_id(db, caster_ref_id)

    if not caster_ref:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster reference {caster_ref_id} not found"
        )

    if not caster_ref.avatar:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Avatar not found for caster reference {caster_ref_id}"
        )

    content_type = caster_ref.avatar_content_type or 'image/jpeg'
    return caster_ref.avatar, content_type


async def get_caster_voice_sample(
    db: AsyncSession,
    caster_ref_id: int
) -> Tuple[bytes, str]:
    """
    Get caster voice sample audio for streaming.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        Tuple of (audio_bytes, content_type)

    Raises:
        HTTPException: 404 if caster or voice sample not found
    """
    caster_ref = await get_caster_reference_by_id(db, caster_ref_id)

    if not caster_ref:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster reference {caster_ref_id} not found"
        )

    if not caster_ref.voice_sample:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Voice sample not found for caster reference {caster_ref_id}"
        )

    content_type = caster_ref.voice_sample_content_type or 'audio/mpeg'
    return caster_ref.voice_sample, content_type


def build_caster_response(caster_ref: CasterReference, base_url: str) -> CasterReferenceResponse:
    """
    Build CasterReferenceResponse with computed URLs.

    Args:
        caster_ref: CasterReference model instance
        base_url: Base API URL (e.g., '/api/v1')

    Returns:
        CasterReferenceResponse with all fields populated
    """
    return CasterReferenceResponse(
        casterRefId=caster_ref.caster_ref_id,
        contentAreaSlug=caster_ref.content_area_slug,
        casterName=caster_ref.caster_name,
        casterBio=caster_ref.caster_bio,
        personalityTraits=caster_ref.personality_traits,
        expertiseAreas=caster_ref.expertise_areas,
        voiceFilename=caster_ref.voice_filename,
        languageCode=caster_ref.language_code,
        isActive=caster_ref.is_active,
        hasAvatar=caster_ref.avatar is not None,
        hasVoiceSample=caster_ref.voice_sample is not None,
        avatarUrl=f"{base_url}/casters/references/{caster_ref.caster_ref_id}/avatar" if caster_ref.avatar else None,
        voiceSampleUrl=f"{base_url}/casters/references/{caster_ref.caster_ref_id}/voice-sample" if caster_ref.voice_sample else None
    )
```

---

## 3. Testing Strategy

### 3.1 Unit Tests for Schemas

**File**: `tests/unit/schemas/test_podcast_wizard_schemas.py`

**Test Coverage**:
- ✅ Validation of all required fields
- ✅ CamelCase alias functionality
- ✅ SegmentMix complex validation logic
- ✅ PublicationSchedule frequency-specific rules
- ✅ Cross-field validation (host not in guests, etc.)
- ✅ Error message clarity

**Key Test Cases**:
```python
def test_segment_mix_valid_news_and_topics():
    """Should accept valid segment mix with both news and topics"""

def test_segment_mix_rejects_duration_overflow():
    """Should reject when content + overhead > total duration"""

def test_segment_mix_requires_intermission_with_both():
    """Should require intermission when both news and topics included"""

def test_publication_schedule_weekly_requires_day_of_week():
    """Should enforce dayOfWeek for weekly frequency"""

def test_podcast_create_request_validates_schedule_by_frequency():
    """Should validate schedule structure based on frequency type"""

def test_camelcase_conversion_in_responses():
    """Should convert podcast_id to podcastId in serialized output"""
```

### 3.2 Unit Tests for Services

**File**: `tests/unit/services/test_cover_image_service.py`

```python
async def test_validate_cover_image_accepts_valid_jpeg():
    """Should accept valid JPEG under size limit"""

async def test_validate_cover_image_rejects_oversized():
    """Should reject image exceeding config limit"""

async def test_validate_cover_image_rejects_invalid_type():
    """Should reject PDF/GIF/BMP files"""

def test_encode_image_to_base64_creates_data_url():
    """Should create proper data URL with base64 encoding"""

def test_decode_base64_image_handles_both_formats():
    """Should decode both 'data:image/jpeg;base64,...' and raw base64"""

def test_generate_placeholder_image_returns_valid_jpeg():
    """Should return valid JPEG image bytes"""
```

**File**: `tests/unit/services/test_caster_reference_service.py`

```python
async def test_get_casters_by_content_areas_filters_correctly(db_session):
    """Should return only casters for specified content areas"""

async def test_get_casters_by_content_areas_excludes_inactive(db_session):
    """Should exclude is_active=false casters"""

async def test_get_caster_avatar_raises_404_if_no_avatar(db_session):
    """Should raise 404 when caster has no avatar"""

async def test_get_caster_voice_sample_returns_audio_bytes(db_session):
    """Should return audio bytes with audio/mpeg content type"""

def test_build_caster_response_includes_urls():
    """Should populate avatarUrl and voiceSampleUrl when media exists"""
```

### 3.3 Integration Tests

**File**: `tests/integration/schemas/test_podcast_schema_integration.py`

```python
async def test_podcast_create_request_end_to_end_validation():
    """Should validate entire request payload with all nested structures"""

async def test_schema_database_roundtrip(test_db):
    """Should serialize from DB model and deserialize to request"""
```

---

## 4. Implementation Checklist

### Phase 2.1: Pydantic Schemas
- [ ] Create `backend/app/schemas/podcast_wizard.py`
- [ ] Implement SegmentConfig nested model
- [ ] Implement SegmentMix with duration validation
- [ ] Implement PublicationSchedule with frequency rules
- [ ] Implement CoverImageUploadResponse
- [ ] Implement PodcastCreateRequest with all validators
- [ ] Implement PodcastUpdateRequest (partial)
- [ ] Implement PodcastPublishRequest
- [ ] Implement ContentAreaResponse
- [ ] Implement CasterReferenceResponse
- [ ] Implement PodcastResponse with camelCase
- [ ] Write unit tests for all schemas (15+ tests)
- [ ] Verify camelCase conversion works both ways

### Phase 2.2: Service Layer
- [ ] Create `backend/app/services/cover_image_service.py`
  - [ ] Implement `validate_cover_image()` with config integration
  - [ ] Implement `encode_image_to_base64()`
  - [ ] Implement `decode_base64_image()`
  - [ ] Implement `generate_placeholder_image()`
  - [ ] Write unit tests (8+ tests)

- [ ] Create `backend/app/services/config_service.py`
  - [ ] Implement `get_config_value()` with type conversion
  - [ ] Implement `get_all_config()`
  - [ ] Implement `set_config_value()`
  - [ ] Write unit tests (6+ tests)

- [ ] Create `backend/app/services/caster_reference_service.py`
  - [ ] Implement `get_casters_by_content_areas()`
  - [ ] Implement `get_all_active_casters()`
  - [ ] Implement `get_caster_reference_by_id()`
  - [ ] Implement `get_caster_avatar()`
  - [ ] Implement `get_caster_voice_sample()`
  - [ ] Implement `build_caster_response()`
  - [ ] Write unit tests (10+ tests)

### Phase 2.3: Integration Testing
- [ ] Test schema-service integration
- [ ] Test database roundtrip with camelCase
- [ ] Test config service with actual database
- [ ] Test caster filtering with multiple content areas
- [ ] Verify 80%+ test coverage for Phase 2

### Phase 2.4: Documentation
- [ ] Update inline docstrings for all functions
- [ ] Add usage examples in docstrings
- [ ] Document validation rules clearly
- [ ] Update CLAUDE.md with Phase 2 patterns

---

## 5. Dependencies

**Required for Phase 2**:
- Phase 1: Database migrations and models completed
- Pillow library for image processing: `pip install Pillow`
- All schemas properly typed for mypy validation

**Enables**:
- Phase 3: API Endpoints (uses these schemas and services)
- Phase 4: Scheduling Integration (uses config service)
- Frontend: Contract tests can validate camelCase conversion

---

## 6. Notes for Developers

### CamelCase Conversion Pattern
```python
# Request (camelCase → snake_case)
request = PodcastCreateRequest(**frontend_data)
db_model.language_code = request.language  # Field aliasing handles conversion

# Response (snake_case → camelCase)
response = PodcastResponse.model_validate(db_model)
json_data = response.model_dump(by_alias=True)  # Uses camelCase aliases
```

### Error Handling Pattern
```python
# All validation errors should be clear for frontend display
try:
    request = PodcastCreateRequest(**data)
except ValidationError as e:
    # Pydantic provides detailed field-level errors
    # Frontend can map these to form fields
    raise HTTPException(422, detail=e.errors())
```

### Testing Best Practices
- Test both valid and invalid cases
- Test boundary conditions (duration limits, array sizes)
- Test null handling for optional fields
- Mock config service in tests for predictable behavior

---

**Status**: Ready for implementation
**Next Phase**: DD-F004-Backend-Phase3-API-Endpoints.md
