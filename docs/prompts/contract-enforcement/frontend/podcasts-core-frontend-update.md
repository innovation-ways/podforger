# AI Agent Prompt: Update Frontend for Podcasts Core API

**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Generated Types**: `frontend/src/types/api/podcasts-core.generated.ts`

---

## Field Mappings

- `podcast_id` → `podcastId`
- `language_code` → `languageCode`
- `target_duration_minutes` → `targetDurationMinutes`
- `topic_focus` → `topicFocus`
- `eligible_host_casters` → `eligibleHostCasters`
- `eligible_guest_casters` → `eligibleGuestCasters`
- `created_date` → `createdDate`
- `updated_at` → `updatedAt`

---

## Example Updates

**React-Admin Source Attributes**:
```typescript
// Before
<TextField source="podcast_id" />
<TextField source="language_code" />

// After  
<TextField source="podcastId" />
<TextField source="languageCode" />
```

**API Calls**:
```typescript
// Before
{ language_code: "en", target_duration_minutes: 20 }

// After
{ languageCode: "en", targetDurationMinutes: 20 }
```

---

## Files to Update

- `frontend/src/pages/Podcasts/PodcastList.tsx`
- `frontend/src/pages/Podcasts/PodcastCreate.tsx`
- `frontend/src/pages/Podcasts/PodcastEdit.tsx`

---

**Agent Instructions**: Replace all snake_case field names with camelCase. Update React-Admin source attributes. Import and use generated types.
