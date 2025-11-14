# AI Agent Prompt: Update Episodes API Pydantic Models

**Contract**: `api-contracts/v1/episodes-api.yaml`
**Target File**: `backend/app/schemas/episode.py`
**Task**: Add camelCase aliases to 12 episode models
**Reference**: `docs/reports/contract-extraction/episodes-backend-updates.md`

---

## Objective

Update Episodes API Pydantic models for camelCase support. This is the largest contract with 12 schemas covering the full episode lifecycle.

---

## Models to Update (12 total)

### File: backend/app/schemas/episode.py

1. **EpisodeCreate** - Create episode request
   - `podcast_id` → `podcastId`
   - `target_date` → `targetDate`
   - `duration_minutes` → `durationMinutes`

2. **EpisodeRead** - Episode response
   - `episode_id` → `id`
   - `podcast_id` → `podcastId`
   - `episode_number` → `episodeNumber`
   - `target_date` → `targetDate`
   - `duration_minutes` → `durationMinutes`
   - `audio_file_path` → `audioFilePath`
   - `audio_file_size` → `audioFileSize`
   - `created_date` → `createdDate`
   - `updated_date` → `updatedDate`
   - `completed_date` → `completedDate`

3. **EpisodeUpdate** - Update episode
   - `target_date` → `targetDate`
   - `duration_minutes` → `durationMinutes`

4. **EpisodeSummary** - Episode list view
   - `episode_id` → `id`
   - `podcast_id` → `podcastId`
   - `episode_number` → `episodeNumber`
   - `target_date` → `targetDate`
   - `created_date` → `createdDate`

5. **EpisodeSegment** - Segment response
   - `segment_id` → `segmentId`
   - `episode_id` → `episodeId`
   - `caster_id` → `casterId`
   - `segment_type` → `segmentType`
   - `sequence_number` → `sequenceNumber`
   - `audio_file_path` → `audioFilePath`
   - `created_date` → `createdDate`

6. **EpisodeSegmentCreate** - Create segment
   - `episode_id` → `episodeId`
   - `caster_id` → `casterId`
   - `segment_type` → `segmentType`
   - `sequence_number` → `sequenceNumber`

7. **EpisodeGenerationRequest** - Generate episode
   - `podcast_id` → `podcastId`
   - `target_date` → `targetDate`

8. **EpisodeGenerationStatus** - Generation status
   - `episode_id` → `episodeId`
   - `current_stage` → `currentStage`
   - `is_complete` → `isComplete`
   - `error_message` → `errorMessage`

9. **EpisodeStats** - Episode statistics
   - `total_episodes` → `totalEpisodes`
   - `completed_episodes` → `completedEpisodes`
   - `failed_episodes` → `failedEpisodes`
   - `avg_duration_minutes` → `avgDurationMinutes`

10. **ArticleSelection** - Selected articles for episode
    - `article_id` → `articleId`
    - `is_selected` → `isSelected`

11. **TopicAssignment** - Assign topics to episode
    - `episode_id` → `episodeId`
    - `topic_id` → `topicId`

12. **EpisodeScript** - Episode script response
    - `episode_id` → `episodeId`
    - `segment_scripts` → `segmentScripts`

---

## Implementation Pattern

```python
from pydantic import BaseModel, Field, ConfigDict

class EpisodeRead(BaseModel):
    """Episode response schema."""

    episode_id: int = Field(..., alias="id")
    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int = Field(..., alias="episodeNumber")
    title: str
    description: str
    target_date: str = Field(..., alias="targetDate")
    duration_minutes: int = Field(..., alias="durationMinutes")
    status: str
    audio_file_path: str | None = Field(None, alias="audioFilePath")
    audio_file_size: int | None = Field(None, alias="audioFileSize")
    created_date: str = Field(..., alias="createdDate")
    updated_date: str = Field(..., alias="updatedDate")
    completed_date: str | None = Field(None, alias="completedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class EpisodeSegment(BaseModel):
    """Episode segment response schema."""

    segment_id: int = Field(..., alias="segmentId")
    episode_id: int = Field(..., alias="episodeId")
    caster_id: int = Field(..., alias="casterId")
    segment_type: str = Field(..., alias="segmentType")
    sequence_number: int = Field(..., alias="sequenceNumber")
    script: str
    audio_file_path: str | None = Field(None, alias="audioFilePath")
    duration: float | None = None
    created_date: str = Field(..., alias="createdDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

## Summary

| File | Models | Fields with Aliases |
|------|--------|-------------------|
| episode.py | 12 | ~50 |

**Note**: Episodes is the most complex API with full lifecycle tracking. Pay special attention to:
- Episode status state machine fields
- Segment types and sequencing
- Generation progress tracking
