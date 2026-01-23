"""
Podcast Creation Wizard Schemas (DD-F004 Phase 2).

All schemas use camelCase aliases for API responses/requests.
Implements 4-rule segment mix validation.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class SegmentConfig(BaseModel):
    """
    Configuration for a single segment.

    Attributes:
        included: Whether this segment is included in the episode
        estimatedMinutes: Fixed overhead time (intro, outro, transitions) in minutes (supports 0.5 min increments)
        targetMinutes: Target content duration (news, topics) in minutes (supports 0.5 min increments)
    """

    included: bool = Field(..., alias="included")
    estimatedMinutes: float | None = Field(None, alias="estimatedMinutes", ge=0, le=10)
    targetMinutes: float | None = Field(None, alias="targetMinutes", ge=0, le=120)

    model_config = {
        "populate_by_name": True,  # Accept both camelCase and snake_case
        "str_strip_whitespace": True,
    }


class SegmentMix(BaseModel):
    """
    Complete segment configuration for an episode.

    Implements 4 validation rules:
    1. Intro and outro are mandatory
    2. At least one of news OR topics must be included
    3. Intermission only allowed if BOTH news and topics included
    4. Content + overhead ≤ total duration
    """

    totalDurationMinutes: int = Field(..., alias="totalDurationMinutes", ge=5, le=120)
    segments: dict[str, SegmentConfig] = Field(..., alias="segments")

    model_config = {
        "populate_by_name": True,
    }

    @model_validator(mode="after")
    def validate_segment_rules(self) -> "SegmentMix":
        """Validate all 4 segment mix rules"""
        segs = self.segments

        # Rule 1: Intro and outro mandatory
        if "intro" not in segs or not segs["intro"].included:
            raise ValueError("Intro segment is required")

        if "outro" not in segs or not segs["outro"].included:
            raise ValueError("Outro segment is required")

        # Rule 2: At least one of news or topics
        news_included = "news" in segs and segs["news"].included
        topics_included = "topics" in segs and segs["topics"].included

        if not news_included and not topics_included:
            raise ValueError("At least one of news or topics must be included")

        # Rule 3: Intermission requires both news and topics
        intermission_included = "intermission" in segs and segs["intermission"].included
        if intermission_included and not (news_included and topics_included):
            raise ValueError("Intermission requires both news and topics to be included")

        # Rule 4: Content + overhead ≤ total duration
        total_overhead = 0
        total_content = 0

        for _seg_type, seg_config in segs.items():
            if not seg_config.included:
                continue

            if seg_config.estimatedMinutes:
                total_overhead += int(seg_config.estimatedMinutes)

            if seg_config.targetMinutes:
                total_content += int(seg_config.targetMinutes)

        # Get default overhead from config (assume 3 minutes if not specified)
        default_overhead = 3

        if total_content + total_overhead + default_overhead > self.totalDurationMinutes:
            raise ValueError(
                f"Content duration ({total_content}m) + overhead ({total_overhead}m) + "
                f"transitions ({default_overhead}m) exceeds total duration ({self.totalDurationMinutes}m)"
            )

        return self


class PublicationSchedule(BaseModel):
    """
    Publication schedule configuration.

    ISO 8601 weekday numbering: 1=Monday, 7=Sunday
    """

    timeOfDay: str = Field(..., alias="timeOfDay", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    dayOfWeek: int | None = Field(None, alias="dayOfWeek", ge=1, le=7)
    days: list[int] | None = Field(None, alias="days")
    dayOfMonth: int | None = Field(None, alias="dayOfMonth", ge=1, le=31)

    model_config = {
        "populate_by_name": True,
    }

    @field_validator("days")
    @classmethod
    def validate_days(cls, v: list[int] | None) -> list[int] | None:
        """Validate each day is in ISO 8601 range (1-7)"""
        if v is not None:
            for day in v:
                if not (1 <= day <= 7):
                    raise ValueError("Each day must be 1-7 (Monday-Sunday, ISO 8601)")
        return v


class PodcastCreateRequest(BaseModel):
    """Request schema for creating a podcast via wizard"""

    title: str = Field(..., alias="title", min_length=1, max_length=200)
    description: str = Field(..., alias="description", min_length=1, max_length=500)
    # F095: LLM Generation Instructions (private, not visible to public)
    descriptionLlm: str | None = Field(
        None,
        alias="descriptionLlm",
        max_length=5000,
        description="Private AI generation instructions (not visible to public)",
    )
    language: str = Field(..., alias="language", min_length=2, max_length=10)
    coverImageData: str | None = Field(None, alias="coverImageData")
    targetDurationMinutes: int = Field(..., alias="targetDurationMinutes", ge=5, le=120)
    segmentMix: SegmentMix = Field(..., alias="segmentMix")
    episodeFrequency: str = Field(..., alias="episodeFrequency")
    publicationSchedule: PublicationSchedule | None = Field(None, alias="publicationSchedule")
    hostCasterId: int = Field(..., alias="hostCasterId", ge=1)
    guestCasterIds: list[int] = Field(default_factory=list, alias="guestCasterIds")
    contentAreaIds: list[int] = Field(..., alias="contentAreaIds", min_length=1, max_length=5)

    model_config = {
        "populate_by_name": True,
    }

    @field_validator("episodeFrequency")
    @classmethod
    def validate_frequency(cls, v: str) -> str:
        """Validate episode frequency enum"""
        valid = ["daily", "weekly", "weekly_custom", "monthly", "manual"]
        if v not in valid:
            raise ValueError(f"episodeFrequency must be one of: {', '.join(valid)}")
        return v

    @model_validator(mode="after")
    def validate_schedule_for_frequency(self) -> "PodcastCreateRequest":
        """Validate publication schedule matches frequency"""
        freq = self.episodeFrequency
        sched = self.publicationSchedule

        if freq == "manual":
            if sched is not None:
                raise ValueError("Manual frequency should not have publication schedule")
        else:
            if sched is None:
                raise ValueError(f"{freq} frequency requires publication schedule")

            if freq == "daily":
                if sched.dayOfWeek or sched.days or sched.dayOfMonth:
                    raise ValueError("Daily frequency only requires timeOfDay")

            elif freq == "weekly":
                if sched.dayOfWeek is None:
                    raise ValueError("Weekly frequency requires dayOfWeek")
                if sched.days or sched.dayOfMonth:
                    raise ValueError("Weekly frequency only requires timeOfDay and dayOfWeek")

            elif freq == "weekly_custom":
                if not sched.days or len(sched.days) == 0:
                    raise ValueError("Weekly custom frequency requires days array")
                if sched.dayOfWeek or sched.dayOfMonth:
                    raise ValueError("Weekly custom frequency only requires timeOfDay and days")

            elif freq == "monthly":
                if sched.dayOfMonth is None:
                    raise ValueError("Monthly frequency requires dayOfMonth")
                if sched.dayOfWeek or sched.days:
                    raise ValueError("Monthly frequency only requires timeOfDay and dayOfMonth")

        return self


class PodcastUpdateRequest(BaseModel):
    """Request schema for updating a podcast (partial updates)"""

    title: str | None = Field(None, alias="title", min_length=1, max_length=200)
    description: str | None = Field(None, alias="description", max_length=500)
    # F095: LLM Generation Instructions (private, not visible to public)
    descriptionLlm: str | None = Field(
        None,
        alias="descriptionLlm",
        max_length=5000,
        description="Private AI generation instructions (not visible to public)",
    )
    language: str | None = Field(None, alias="language", min_length=2, max_length=10)
    coverImageData: str | None = Field(None, alias="coverImageData")
    targetDurationMinutes: int | float | None = Field(
        None, alias="targetDurationMinutes", ge=5, le=120
    )
    segmentMix: dict | None = Field(
        None,
        alias="segmentMix",
        description="Segment configuration (accepts both Format A and Format B)",
    )
    episodeFrequency: str | None = Field(None, alias="episodeFrequency")
    publicationSchedule: PublicationSchedule | None = Field(None, alias="publicationSchedule")
    hostCasterId: int | None = Field(None, alias="hostCasterId", ge=1)
    guestCasterIds: list[int] | None = Field(None, alias="guestCasterIds")
    contentAreaIds: list[int] | None = Field(
        None, alias="contentAreaIds", min_length=1, max_length=5
    )

    model_config = {
        "populate_by_name": True,
    }

    @field_validator("episodeFrequency")
    @classmethod
    def validate_frequency(cls, v: str | None) -> str | None:
        """Validate episode frequency enum"""
        if v is not None:
            valid = ["daily", "weekly", "weekly_custom", "monthly", "manual"]
            if v not in valid:
                raise ValueError(f"episodeFrequency must be one of: {', '.join(valid)}")
        return v


class PodcastPublishRequest(BaseModel):
    """Request schema for toggling podcast public/private status"""

    isPublic: bool = Field(..., alias="isPublic")

    model_config = {
        "populate_by_name": True,
    }


class EpisodeStats(BaseModel):
    """Episode statistics for podcast list view."""

    total: int = Field(0, description="Total number of completed episodes")
    published: int = Field(0, description="Number of published episodes (legacy, same as total)")
    publicCount: int = Field(
        0, alias="publicCount", description="Number of public episodes (is_public=true)"
    )
    draft: int = Field(0, description="Number of draft episodes")
    generating: int = Field(0, description="Number of generating episodes")
    lastGeneratedDate: str | None = Field(None, alias="lastGeneratedDate")

    model_config = {
        "populate_by_name": True,
    }


class PodcastResponse(BaseModel):
    """Response schema for podcast with all wizard fields"""

    podcastId: int = Field(..., alias="podcastId")
    userId: int = Field(..., alias="userId")
    title: str = Field(..., alias="title")
    description: str | None = Field(None, alias="description")
    # F095: LLM Generation Instructions (private, not visible to public)
    descriptionLlm: str | None = Field(
        None, alias="descriptionLlm", description="Private AI generation instructions (owner only)"
    )
    language: str = Field(..., alias="language")
    coverImageUrl: str | None = Field(None, alias="coverImageUrl")
    status: str = Field(..., alias="status")
    isPublic: bool = Field(..., alias="isPublic")
    targetDurationMinutes: int | float = Field(..., alias="targetDurationMinutes")
    segmentMix: dict[str, Any] | None = Field(None, alias="segmentMix")
    episodeFrequency: str = Field(..., alias="episodeFrequency")
    publicationSchedule: dict[str, Any] | None = Field(None, alias="publicationSchedule")
    hostCasterId: int | None = Field(None, alias="hostCasterId")
    guestCasterIds: list[int] = Field(default_factory=list, alias="guestCasterIds")
    contentAreaIds: list[int] = Field(default_factory=list, alias="contentAreaIds")
    episodeStats: EpisodeStats | None = Field(None, alias="episodeStats")
    isActive: bool = Field(..., alias="isActive")
    createdDate: datetime = Field(..., alias="createdDate")
    archivedAt: datetime | None = Field(None, alias="archivedAt")

    model_config = {
        "populate_by_name": True,
        "from_attributes": True,
    }


class PodcastListResponse(BaseModel):
    """Response schema for paginated podcast list"""

    items: list[PodcastResponse] = Field(..., alias="items")
    totalCount: int = Field(..., alias="totalCount")
    page: int = Field(..., alias="page")
    pageSize: int = Field(..., alias="pageSize")
    totalPages: int = Field(..., alias="totalPages")

    model_config = {
        "populate_by_name": True,
    }


class CasterReferenceResponse(BaseModel):
    """Response schema for caster reference.

    F105: Added profilePic field for filename-based avatar storage.
    """

    casterRefId: int = Field(..., alias="casterRefId")
    contentAreaSlug: str = Field(..., alias="contentAreaSlug")
    casterName: str = Field(..., alias="casterName")
    casterBio: str = Field(..., alias="casterBio")
    personalityTraits: str | None = Field(None, alias="personalityTraits")
    expertiseAreas: list[str] | None = Field(None, alias="expertiseAreas")
    voiceFilename: str = Field(..., alias="voiceFilename")
    languageCode: str = Field(..., alias="languageCode")
    isActive: bool = Field(..., alias="isActive")
    hasAvatar: bool = Field(..., alias="hasAvatar")
    hasVoiceSample: bool = Field(..., alias="hasVoiceSample")
    avatarUrl: str | None = Field(None, alias="avatarUrl")
    voiceSampleUrl: str | None = Field(None, alias="voiceSampleUrl")
    # F105: Profile picture filename (for direct static file access)
    profilePic: str | None = Field(
        None,
        alias="profilePic",
        description="Profile picture filename in frontend/public/assets/caster_pics/",
    )

    model_config = {
        "populate_by_name": True,
        "from_attributes": True,
    }


class ContentAreaResponse(BaseModel):
    """Response schema for content area"""

    content_area_id: int = Field(..., alias="contentAreaId", serialization_alias="contentAreaId")
    name: str = Field(...)
    slug: str = Field(...)
    description: str | None = Field(None)
    icon_name: str | None = Field(None, alias="iconName", serialization_alias="iconName")
    display_order: int = Field(..., alias="displayOrder", serialization_alias="displayOrder")
    is_active: bool = Field(..., alias="isActive", serialization_alias="isActive")
    default_cover_filename: str | None = Field(
        None, alias="defaultCoverFilename", serialization_alias="defaultCoverFilename"
    )  # F113: Default podcast cover

    model_config = {
        "populate_by_name": True,
        "from_attributes": True,
    }


class CoverImageUploadResponse(BaseModel):
    """Response schema for cover image upload"""

    url: str = Field(..., alias="url", description="Base64 data URL for preview")
    contentType: str = Field(..., alias="contentType")
    sizeBytes: int = Field(..., alias="sizeBytes")

    model_config = {
        "populate_by_name": True,
    }


# Helper function for validation
def validate_segment_mix(segment_mix: SegmentMix, default_overhead: int = 3) -> list[str]:
    """
    Validate segment mix and return list of error messages.

    Args:
        segment_mix: SegmentMix instance to validate
        default_overhead: Default overhead for transitions

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    try:
        # This will trigger all validation rules
        segment_mix.model_validate(segment_mix.model_dump())
    except ValueError as e:
        errors.append(str(e))

    return errors
