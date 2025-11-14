# AI Agent Prompt: Update Podcasts Core API Pydantic Models

**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Target File**: `backend/app/schemas/podcast.py`
**Task**: Add camelCase aliases to 5 podcast models
**Reference**: `docs/reports/contract-extraction/podcasts-core-backend-updates.md`

---

## Objective

Update Podcasts Core API Pydantic models for camelCase support.

---

## Models to Update (5 total)

### File: backend/app/schemas/podcast.py

1. **PodcastCreate** - Create podcast request
   - `user_id` → `userId`
   - `topic_keywords` → `topicKeywords`
   - `target_duration_minutes` → `targetDurationMinutes`
   - `episode_frequency` → `episodeFrequency`

2. **PodcastRead** - Podcast response
   - `podcast_id` → `id` (contract uses 'id')
   - `user_id` → `userId`
   - `topic_keywords` → `topicKeywords`
   - `target_duration_minutes` → `targetDurationMinutes`
   - `episode_frequency` → `episodeFrequency`
   - `is_active` → `isActive`
   - `created_date` → `createdDate`
   - `updated_date` → `updatedDate`

3. **PodcastUpdate** - Update podcast
   - `topic_keywords` → `topicKeywords`
   - `target_duration_minutes` → `targetDurationMinutes`
   - `episode_frequency` → `episodeFrequency`
   - `is_active` → `isActive`

4. **PodcastSummary** - Podcast summary (list view)
   - `podcast_id` → `id`
   - `user_id` → `userId`
   - `episode_count` → `episodeCount`
   - `last_episode_date` → `lastEpisodeDate`
   - `created_date` → `createdDate`

5. **PodcastStats** - Podcast statistics
   - `total_episodes` → `totalEpisodes`
   - `total_duration_minutes` → `totalDurationMinutes`
   - `avg_duration_minutes` → `avgDurationMinutes`
   - `last_episode_date` → `lastEpisodeDate`

---

## Implementation Pattern

```python
from pydantic import BaseModel, Field, ConfigDict

class PodcastRead(BaseModel):
    """Podcast response schema."""

    podcast_id: int = Field(..., alias="id")
    user_id: int = Field(..., alias="userId")
    title: str
    description: str
    language: str
    topic_keywords: list[str] = Field(..., alias="topicKeywords")
    target_duration_minutes: int = Field(..., alias="targetDurationMinutes")
    episode_frequency: str = Field(..., alias="episodeFrequency")
    is_active: bool = Field(..., alias="isActive")
    created_date: str = Field(..., alias="createdDate")
    updated_date: str = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

## Summary

| File | Models | Fields with Aliases |
|------|--------|-------------------|
| podcast.py | 5 | ~25 |

**Note**: Podcast ID uses alias `id` not `podcastId` in contract.
