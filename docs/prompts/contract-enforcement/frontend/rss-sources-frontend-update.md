# AI Agent Prompt: Update Frontend for RSS Sources API Contract

**Contract**: `api-contracts/v1/rss-sources-api.yaml`
**Generated Types**: `frontend/src/types/api/rss-sources.generated.ts`
**Reference**: `docs/reports/contract-extraction/rss-sources-frontend-mismatches.md`

---

## Objective

Fix RSS Sources field names to use camelCase.

---

## Files to Update

### 1. frontend/src/admin/resources/rss-sources/

**Common fixes**:
- `rss_id` → `id` (or `rssId` - check contract)
- `podcast_id` → `podcastId`
- `feed_url` → `feedUrl`
- `is_active` → `isActive`
- `fetch_limit` → `fetchLimit`
- `last_fetch_date` → `lastFetchDate`
- `last_fetch_status` → `lastFetchStatus`
- `created_date` → `createdDate`
- `updated_date` → `updatedDate`
- `articles_fetched` → `articlesFetched`

---

## React-Admin Components

```typescript
import { RSSSourceRead } from '@/types/api/rss-sources.generated';

// RSSSourceList.tsx
<Datagrid>
  <TextField source="id" />  {/* was: rss_id */}
  <TextField source="feedUrl" />  {/* was: feed_url */}
  <BooleanField source="isActive" />  {/* was: is_active */}
  <DateField source="lastFetchDate" />  {/* was: last_fetch_date */}
</Datagrid>
```

---

## Testing

```bash
cd frontend
npm run typecheck
rg "rss_id|feed_url|is_active|fetch_limit" src/admin/resources/rss-sources --type ts
```

**Expected**: 0 results (all converted to camelCase)
