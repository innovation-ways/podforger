# AI Agent Prompt: Update RSS Sources API Pydantic Models

**Contract**: `api-contracts/v1/rss-sources-api.yaml`
**Target File**: `backend/app/schemas/rss_source.py`
**Task**: Add camelCase aliases to RSS source models
**Reference**: `docs/reports/contract-extraction/rss-sources-backend-updates.md`

---

## Objective

Update RSS Sources API Pydantic models for camelCase support.

---

## Models to Update

### File: backend/app/schemas/rss_source.py

1. **RSSSourceCreate** - Create RSS source request
   - `podcast_id` → `podcastId`
   - `feed_url` → `feedUrl`
   - `is_active` → `isActive`
   - `fetch_limit` → `fetchLimit`

2. **RSSSourceRead** - RSS source response
   - `rss_id` → `rssId` (or just `id`)
   - `podcast_id` → `podcastId`
   - `feed_url` → `feedUrl`
   - `is_active` → `isActive`
   - `fetch_limit` → `fetchLimit`
   - `last_fetch_date` → `lastFetchDate`
   - `last_fetch_status` → `lastFetchStatus`
   - `created_date` → `createdDate`
   - `updated_date` → `updatedDate`

3. **RSSSourceUpdate** - Update RSS source
   - `feed_url` → `feedUrl`
   - `is_active` → `isActive`
   - `fetch_limit` → `fetchLimit`

4. **RSSFetchJob** - Fetch job tracking
   - `job_id` → `jobId`
   - `rss_id` → `rssId`
   - `started_at` → `startedAt`
   - `completed_at` → `completedAt`
   - `articles_fetched` → `articlesFetched`

---

## Implementation Pattern

```python
from pydantic import BaseModel, Field, ConfigDict, HttpUrl

class RSSSourceRead(BaseModel):
    """RSS source response schema."""

    rss_id: int = Field(..., alias="id")  # Contract uses 'id'
    podcast_id: int = Field(..., alias="podcastId")
    feed_url: HttpUrl = Field(..., alias="feedUrl")
    is_active: bool = Field(..., alias="isActive")
    fetch_limit: int = Field(..., alias="fetchLimit")
    last_fetch_date: str | None = Field(None, alias="lastFetchDate")
    last_fetch_status: str | None = Field(None, alias="lastFetchStatus")
    created_date: str = Field(..., alias="createdDate")
    updated_date: str = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

## Summary

| File | Models | Fields with Aliases |
|------|--------|-------------------|
| rss_source.py | 4-6 | ~20 |

**Note**: Check if contract uses `id` or `rssId` for the primary key field.
