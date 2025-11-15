# AI Agent Prompt: Update Podcasts Core API Backend Pydantic Models

**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Target Files**: 4 backend schema files  
**Task**: Add camelCase aliases to 16 Pydantic models (~98 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Podcasts Core API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic

---

## Files to Update

| File | Schemas | Fields | Priority | Time |
|------|---------|--------|----------|------|
| `podcast.py` | 5 | ~35 | CRITICAL | 2-4h |
| `user_podcast.py` | 7 | ~30 | HIGH | 2-3h |
| `public_podcast.py` | 3 | ~25 | HIGH | 1-2h |
| `content_area.py` | 1 | ~8 | MEDIUM | 30min |
| **TOTAL** | **16** | **~98** | - | **6-10h** |

---

## Key Field Mappings

- `podcast_id` → `podcastId`
- `user_id` → `userId`
- `language_code` → `languageCode`
- `target_duration_minutes` → `targetDurationMinutes`
- `topic_focus` → `topicFocus`
- `eligible_host_casters` → `eligibleHostCasters`
- `eligible_guest_casters` → `eligibleGuestCasters`
- `archived_at` → `archivedAt`
- `created_date` → `createdDate`
- `updated_at` → `updatedAt`

---

## Example Pattern

```python
from pydantic import BaseModel, Field, ConfigDict

class PodcastCreate(BaseModel):
    title: str = Field(...)
    language_code: str = Field(default="en", alias="languageCode")
    target_duration_minutes: int = Field(default=15, alias="targetDurationMinutes")
    
    model_config = ConfigDict(populate_by_name=True)
```

---

## Reference

- **Contract**: `api-contracts/v1/podcasts-core-api.yaml`
- **Report**: `docs/reports/contract-extraction/podcasts-core-backend-updates.md`

---

**Agent Instructions**: Update all 16 Pydantic models in 4 schema files. Add Field aliases for all snake_case fields and ConfigDict for dual naming support.
