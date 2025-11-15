# AI Agent Prompt: Update Frontend for Audio API Contract

**Contract**: `api-contracts/v1/audio-api.yaml`
**Generated Types**: `frontend/src/types/api/audio.generated.ts`
**Reference**: `docs/reports/contract-extraction/audio-frontend-compliance.md`

---

## Objective

Fix snake_case → camelCase field names and use generated types.

---

## Files to Update

### 1. Frontend Audio Components (if they exist)

**Search for audio-related files**:
```bash
rg "audio|Audio" frontend/src --type ts -l
```

**Common fixes**:
- `file_path` → `filePath`
- `file_size` → `fileSize`
- `created_date` → `createdDate`
- `job_id` → `jobId`
- `episode_id` → `episodeId`
- `is_complete` → `isComplete`

---

## Import Generated Types

```typescript
import {
  AudioFileMetadata,
  AudioProcessingJob,
  AudioProcessingStatus,
  AudioConcatenationRequest,
  AudioNormalizationRequest
} from '@/types/api/audio.generated';
```

---

## Testing

```bash
cd frontend
npm run typecheck  # Should pass
rg "file_path|file_size|job_id" src/ --type ts  # Should return 0 results
```

---

**Reference**: See `docs/reports/contract-extraction/audio-frontend-compliance.md` for complete mismatch list.
