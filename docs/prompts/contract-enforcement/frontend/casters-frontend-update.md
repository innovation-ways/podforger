# AI Agent Prompt: Update Frontend for Casters API Contract

**Contract**: `api-contracts/v1/casters-api.yaml`
**Generated Types**: `frontend/src/types/api/casters.generated.ts`
**Reference**: `docs/reports/contract-extraction/casters-frontend-mismatches.md`

---

## Objective

Fix Casters field names to use camelCase.

---

## Files to Update

### 1. frontend/src/admin/resources/casters/

**Common fixes**:
- `caster_id` → `id` (or `casterId`)
- `podcast_id` → `podcastId`
- `voice_id` → `voiceId`
- `gender_preference` → `genderPreference`
- `age_range` → `ageRange`
- `speaking_rate` → `speakingRate`
- `created_date` → `createdDate`
- `updated_date` → `updatedDate`
- `sample_text` → `sampleText`
- `audio_url` → `audioUrl`

---

## React-Admin Components

```typescript
import { CasterRead } from '@/types/api/casters.generated';

// CasterList.tsx
<Datagrid>
  <TextField source="id" />
  <TextField source="name" />
  <TextField source="voiceId" />  {/* was: voice_id */}
  <TextField source="personality" />
  <NumberField source="speakingRate" />  {/* was: speaking_rate */}
  <DateField source="createdDate" />  {/* was: created_date */}
</Datagrid>
```

---

## Testing

```bash
cd frontend
npm run typecheck
rg "caster_id|voice_id|speaking_rate|gender_preference" src/admin/resources/casters --type ts
```

**Expected**: 0 results
