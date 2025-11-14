# AI Agent Prompt: Update Frontend for Episodes API Contract

**Contract**: `api-contracts/v1/episodes-api.yaml`
**Generated Types**: `frontend/src/types/api/episodes.generated.ts`
**Reference**: `docs/reports/contract-extraction/episodes-frontend-mismatches.md`

---

## Objective

Fix Episodes field names to use camelCase. Episodes is the largest and most complex API.

---

## Files to Update

### 1. frontend/src/admin/resources/episodes/

**Common fixes** (50+ field conversions):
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
- `segment_id` → `segmentId`
- `caster_id` → `casterId`
- `segment_type` → `segmentType`
- `sequence_number` → `sequenceNumber`
- `current_stage` → `currentStage`
- `is_complete` → `isComplete`
- `error_message` → `errorMessage`
- `total_episodes` → `totalEpisodes`
- `completed_episodes` → `completedEpisodes`
- `failed_episodes` → `failedEpisodes`
- `avg_duration_minutes` → `avgDurationMinutes`
- `article_id` → `articleId`
- `is_selected` → `isSelected`
- `topic_id` → `topicId`
- `segment_scripts` → `segmentScripts`

---

## React-Admin Components

```typescript
import {
  EpisodeRead,
  EpisodeSummary,
  EpisodeSegment
} from '@/types/api/episodes.generated';

// EpisodeList.tsx
<Datagrid>
  <TextField source="id" />
  <TextField source="title" />
  <NumberField source="episodeNumber" />  {/* was: episode_number */}
  <DateField source="targetDate" />  {/* was: target_date */}
  <NumberField source="durationMinutes" />  {/* was: duration_minutes */}
  <ChipField source="status" />
  <DateField source="createdDate" />  {/* was: created_date */}
</Datagrid>

// EpisodeSegmentList.tsx
<Datagrid>
  <TextField source="segmentId" />  {/* was: segment_id */}
  <TextField source="segmentType" />  {/* was: segment_type */}
  <NumberField source="sequenceNumber" />  {/* was: sequence_number */}
  <TextField source="casterId" />  {/* was: caster_id */}
</Datagrid>
```

---

## Generation Flow Components

```typescript
// Episode generation request
const generateEpisode = async (podcastId: number, targetDate: string) => {
  const response = await fetch('/api/v1/episodes/generate', {
    method: 'POST',
    body: JSON.stringify({
      podcastId,  // ✅ camelCase
      targetDate  // ✅ camelCase
    })
  });
};

// Check generation status
const checkStatus = async (episodeId: number) => {
  const response = await fetch(`/api/v1/episodes/${episodeId}/status`);
  const status: EpisodeGenerationStatus = await response.json();
  console.log(status.currentStage, status.isComplete);  // ✅ camelCase
};
```

---

## Testing

```bash
cd frontend
npm run typecheck
rg "episode_id|podcast_id|segment_type|audio_file|current_stage" src/admin/resources/episodes --type ts
```

**Expected**: 0 results (all converted to camelCase)

---

**Note**: Episodes API is critical for the application - test thoroughly after changes!
