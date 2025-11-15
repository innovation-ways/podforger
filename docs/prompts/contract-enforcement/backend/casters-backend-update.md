# AI Agent Prompt: Update Casters API Backend Pydantic Models

**Contract**: `api-contracts/v1/casters-api.yaml`

## Key Field Mappings
- `caster_id` → `casterId`
- `caster_name` → `casterName`
- `voice_id` → `voiceId`
- `voice_filename` → `voiceFilename`
- `personality_traits` → `personalityTraits`
- `speaking_style` → `speakingStyle`
- `is_active` → `isActive`
- `created_date` → `createdDate`

## Files to Update
- `backend/app/schemas/caster.py`

## Reference
- **Report**: `docs/reports/contract-extraction/casters-backend-updates.md`
