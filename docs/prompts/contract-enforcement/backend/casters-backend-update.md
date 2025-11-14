# AI Agent Prompt: Update Casters API Pydantic Models

**Contract**: `api-contracts/v1/casters-api.yaml`
**Target File**: `backend/app/schemas/caster.py`
**Task**: Add camelCase aliases to caster models
**Reference**: `docs/reports/contract-extraction/casters-backend-updates.md`

---

## Objective

Update Casters API Pydantic models for camelCase support.

---

## Models to Update

### File: backend/app/schemas/caster.py

1. **CasterCreate** - Create caster request
   - `podcast_id` → `podcastId`
   - `voice_id` → `voiceId`
   - `gender_preference` → `genderPreference`
   - `age_range` → `ageRange`
   - `speaking_rate` → `speakingRate`

2. **CasterRead** - Caster response
   - `caster_id` → `casterId` (or just `id`)
   - `podcast_id` → `podcastId`
   - `voice_id` → `voiceId`
   - `gender_preference` → `genderPreference`
   - `age_range` → `ageRange`
   - `speaking_rate` → `speakingRate`
   - `created_date` → `createdDate`
   - `updated_date` → `updatedDate`

3. **CasterUpdate** - Update caster
   - `voice_id` → `voiceId`
   - `speaking_rate` → `speakingRate`

4. **VoicePreview** - Voice preview request/response
   - `voice_id` → `voiceId`
   - `sample_text` → `sampleText`
   - `audio_url` → `audioUrl`

---

## Implementation Pattern

```python
from pydantic import BaseModel, Field, ConfigDict

class CasterRead(BaseModel):
    """Caster response schema."""

    caster_id: int = Field(..., alias="id")  # Contract uses 'id'
    podcast_id: int = Field(..., alias="podcastId")
    name: str
    voice_id: str = Field(..., alias="voiceId")
    personality: str
    gender_preference: str | None = Field(None, alias="genderPreference")
    age_range: str | None = Field(None, alias="ageRange")
    speaking_rate: float = Field(..., alias="speakingRate")
    created_date: str = Field(..., alias="createdDate")
    updated_date: str = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

## Summary

| File | Models | Fields with Aliases |
|------|--------|-------------------|
| caster.py | 4-6 | ~15 |
