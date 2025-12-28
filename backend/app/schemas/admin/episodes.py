"""
Pydantic schemas for Episodes CRUD API.

All request/response schemas with validation rules for the Episodes
admin endpoints. Enforces data integrity at API boundary.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EpisodeCreateRequest(BaseModel):
    """Request schema for creating new episode"""

    podcast_id: int = Field(
        ..., alias="podcastId", description="Podcast ID to create episode for", gt=0, examples=[123]
    )
    episode_number: int | None = Field(
        None,
        alias="episodeNumber",
        description="Episode number (auto-assigned if not provided)",
        gt=0,
        examples=[42],
    )
    title: str | None = Field(
        None, description="Episode title", max_length=200, examples=["Tech News - November 7, 2025"]
    )
    status: str = Field(
        default="pending",
        description="Initial episode status",
        pattern="^(pending|generating_content)$",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "podcastId": 123,
                "episodeNumber": 42,
                "title": "Tech News - November 7, 2025",
                "status": "pending",
            }
        },
    )


class EpisodeUpdateRequest(BaseModel):
    """Request schema for updating episode metadata"""

    title: str | None = Field(None, description="Episode title", max_length=200)
    description: str | None = Field(None, description="Episode description")
    status: str | None = Field(
        None, description="New status (use state transition endpoint for workflow changes)"
    )

    model_config = ConfigDict(json_schema_extra={"example": {"title": "Updated Episode Title"}})


class StateTransitionRequest(BaseModel):
    """Request schema for manual state transitions"""

    new_state: str = Field(
        ...,
        alias="newState",
        description="Target state to transition to",
        pattern="^(pending|generating_content|generating_topics|writing_script|"
        "generating_audio|processing_audio|concatenating_audio|"
        "completed|failed|cancelled|archived)$",
    )
    reason: str | None = Field(
        None,
        description="Reason for manual state transition",
        max_length=500,
        examples=["Manually restarting due to infrastructure issue"],
    )

    @field_validator("new_state")
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate state is in allowed list"""
        valid_states = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "failed",
            "cancelled",
            "archived",
        ]
        if v not in valid_states:
            raise ValueError(f"Invalid state. Must be one of: {', '.join(valid_states)}")
        return v

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "newState": "pending",
                "reason": "Manually resetting after infrastructure upgrade",
            }
        },
    )


class BulkStateUpdateRequest(BaseModel):
    """Request schema for bulk state updates"""

    episode_ids: list[int] = Field(
        ...,
        alias="episodeIds",
        description="List of episode IDs to update",
        min_length=1,
        max_length=100,
        examples=[[1, 2, 3, 4, 5]],
    )
    new_state: str = Field(
        ...,
        alias="newState",
        description="Target state for all episodes",
        pattern="^(cancelled|archived|pending|failed)$",
    )
    reason: str | None = Field(
        None,
        description="Reason for bulk state change",
        max_length=500,
        examples=["Archiving old episodes after content review"],
    )

    @field_validator("episode_ids")
    @classmethod
    def validate_episode_ids(cls, v: list[int]) -> list[int]:
        """Validate all IDs are positive integers"""
        if not all(id > 0 for id in v):
            raise ValueError("All episode IDs must be positive integers")
        if len(v) != len(set(v)):
            raise ValueError("Episode IDs must be unique")
        return v

    @field_validator("new_state")
    @classmethod
    def validate_bulk_state(cls, v: str) -> str:
        """Validate state is allowed for bulk operations"""
        # Bulk operations limited to safe states
        allowed_bulk_states = ["cancelled", "archived", "pending", "failed"]
        if v not in allowed_bulk_states:
            raise ValueError(f"Bulk updates only allowed for: {', '.join(allowed_bulk_states)}")
        return v

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "episodeIds": [10, 11, 12],
                "newState": "archived",
                "reason": "Archiving episodes from old podcast version",
            }
        },
    )


class BulkDeleteRequest(BaseModel):
    """Request schema for bulk delete operations"""

    episode_ids: list[int] = Field(
        ...,
        alias="episodeIds",
        description="List of episode IDs to delete",
        min_length=1,
        max_length=100,
    )

    @field_validator("episode_ids")
    @classmethod
    def validate_episode_ids(cls, v: list[int]) -> list[int]:
        """Validate all IDs are positive and unique"""
        if not all(id > 0 for id in v):
            raise ValueError("All episode IDs must be positive integers")
        if len(v) != len(set(v)):
            raise ValueError("Episode IDs must be unique")
        return v

    model_config = ConfigDict(
        populate_by_name=True, json_schema_extra={"example": {"episodeIds": [5, 6, 7]}}
    )


class EpisodeResponse(BaseModel):
    """Response schema for episode data"""

    id: int = Field(..., validation_alias="episode_id", description="Episode ID")
    podcast_id: int = Field(..., serialization_alias="podcastId", description="Parent podcast ID")
    episode_number: int = Field(
        ..., serialization_alias="episodeNumber", description="Episode number"
    )
    title: str | None = Field(None, description="Episode title")
    description: str | None = Field(None, description="Episode description")
    status: str = Field(..., description="Current episode status")
    audio_file_path: str | None = Field(
        None, serialization_alias="audioFilePath", description="Path to final audio file"
    )
    duration_seconds: int | None = Field(
        None,
        validation_alias="audio_duration_seconds",
        serialization_alias="durationSeconds",
        description="Audio duration in seconds",
    )
    file_size_bytes: int | None = Field(
        None,
        validation_alias="audio_file_size_bytes",
        serialization_alias="fileSizeBytes",
        description="Audio file size in bytes",
    )
    created_at: datetime = Field(
        ...,
        validation_alias="created_date",
        serialization_alias="createdAt",
        description="Creation timestamp",
    )
    updated_at: datetime = Field(
        ..., serialization_alias="updatedAt", description="Last update timestamp"
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "id": 456,
                "podcastId": 123,
                "episodeNumber": 42,
                "title": "Tech News - November 7, 2025",
                "description": "Latest technology news and updates",
                "status": "completed",
                "audioFilePath": "/storage/episodes/456/final.mp3",
                "durationSeconds": 900,
                "fileSizeBytes": 14500000,
                "createdAt": "2025-11-07T08:00:00Z",
                "updatedAt": "2025-11-07T09:30:00Z",
            }
        },
    )


class EpisodeListResponse(BaseModel):
    """Response schema for episode list with pagination"""

    data: list[EpisodeResponse] = Field(..., description="List of episodes")
    total: int = Field(..., description="Total episode count")
    page: int = Field(..., description="Current page number (0-indexed)")
    page_size: int = Field(..., serialization_alias="pageSize", description="Items per page")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "data": [],  # List of EpisodeResponse objects
                "total": 150,
                "page": 0,
                "pageSize": 25,
            }
        }
    )


class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations"""

    success: bool = Field(..., description="Operation success status")
    affected_count: int = Field(
        ..., serialization_alias="affectedCount", description="Number of episodes affected"
    )
    episode_ids: list[int] = Field(
        ..., serialization_alias="episodeIds", description="IDs of affected episodes"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"success": True, "affectedCount": 5, "episodeIds": [10, 11, 12, 13, 14]}
        }
    )


class StateTransitionResponse(BaseModel):
    """Response schema for state transition operations"""

    episode: EpisodeResponse = Field(..., description="Updated episode data")
    previous_state: str = Field(
        ..., serialization_alias="previousState", description="State before transition"
    )
    transition_reason: str | None = Field(
        None, serialization_alias="transitionReason", description="Reason for transition"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episode": {},  # EpisodeResponse object
                "previousState": "failed",
                "transitionReason": "Manually retrying after LLM service restoration",
            }
        }
    )
