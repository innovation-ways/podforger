# AI Agent Prompt: Update Frontend for Podcasts Core API Contract

**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Generated Types**: `frontend/src/types/api/podcasts-core.generated.ts`
**Reference**: `docs/reports/contract-extraction/podcasts-core-frontend-mismatches.md`

---

## Objective

Fix Podcasts Core field names to use camelCase.

---

## Files to Update

### 1. frontend/src/admin/resources/podcasts/

**Common fixes**:
- `podcast_id` → `id`
- `user_id` → `userId`
- `topic_keywords` → `topicKeywords`
- `target_duration_minutes` → `targetDurationMinutes`
- `episode_frequency` → `episodeFrequency`
- `is_active` → `isActive`
- `created_date` → `createdDate`
- `updated_date` → `updatedDate`
- `episode_count` → `episodeCount`
- `last_episode_date` → `lastEpisodeDate`
- `total_episodes` → `totalEpisodes`
- `total_duration_minutes` → `totalDurationMinutes`
- `avg_duration_minutes` → `avgDurationMinutes`

---

## React-Admin Components

```typescript
import { PodcastRead, PodcastSummary } from '@/types/api/podcasts-core.generated';

// PodcastList.tsx
<Datagrid>
  <TextField source="id" />
  <TextField source="title" />
  <ArrayField source="topicKeywords">  {/* was: topic_keywords */}
    <SingleFieldList><ChipField source="keyword" /></SingleFieldList>
  </ArrayField>
  <NumberField source="targetDurationMinutes" />  {/* was: target_duration_minutes */}
  <TextField source="episodeFrequency" />  {/* was: episode_frequency */}
  <BooleanField source="isActive" />  {/* was: is_active */}
  <NumberField source="episodeCount" />  {/* was: episode_count */}
  <DateField source="createdDate" />  {/* was: created_date */}
</Datagrid>
```

---

## Testing

```bash
cd frontend
npm run typecheck
rg "podcast_id|topic_keywords|episode_frequency|is_active" src/admin/resources/podcasts --type ts
```

**Expected**: 0 results
