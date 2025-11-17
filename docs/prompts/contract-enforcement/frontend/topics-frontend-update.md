# AI Agent Prompt: Update Frontend for Topics API Contract Compliance

**Contract**: `api-contracts/v1/topics-api.yaml`
**Generated Types**: `frontend/src/types/api/topics.generated.ts`
**Task**: Fix all snake_case field name mismatches and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/topics.generated`
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Remove manual type definitions (use generated types)
- ✅ Update all API calls to use correct field names
- ✅ Update component references to use camelCase
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  TopicCreateRequest,
  TopicUpdateRequest,
  TopicResponse,
  TopicListResponse,
  ErrorResponse,
  ValidationErrorResponse
} from '@/types/api/topics.generated';
```

---

## Files to Update

### Summary
- **1 type definition file** (episode.ts - update EpisodeTopic interface)
- **3 component files** (TopicsOverview, TopicSummary, TopicResearchModal)
- **1 API endpoints file** (add Topics API endpoints)
- **Total changes**: ~11 field name conversions + 3 component updates

---

## File 1: `frontend/lib/types/episode.ts`

**Issues**:
- Line 62-68: EpisodeTopic uses snake_case (incompatible with contract)
- Missing 8 fields present in TopicResponse contract

### Current Type (snake_case):
```typescript
export interface EpisodeTopic {
  topic_id: number;          // ❌ snake_case (should be topicId)
  title: string;             // ✅ OK
  description: string;       // ✅ OK
  is_manual: boolean;        // ❌ snake_case (should be isManual → topicSource)
  research_sources: ResearchSource[];  // ❌ Not in Topics API contract
}
```

### Required Fix - Option 1 (Recommended): Use Generated Type
```typescript
// Import generated type instead of manual definition
import type { TopicResponse } from '@/types/api/topics.generated';

// If you need to add episode-specific fields, extend the type
export interface EpisodeTopic extends TopicResponse {
  // Add any episode-specific fields here if needed
  // Note: research_sources is NOT in the Topics API contract
  // This likely comes from a different API (Episode Details API)
}

// Or if no extensions needed, just use TopicResponse directly:
export type EpisodeTopic = TopicResponse;
```

### Required Fix - Option 2: Update Manual Definition
```typescript
export interface EpisodeTopic {
  topicId: number;              // ✅ camelCase (matches contract)
  podcastId: number;            // ✅ camelCase
  title: string;                // ✅ OK
  description: string | null;   // ✅ OK (nullable)
  topicSource: 'manual' | 'llm' | 'search';  // ✅ camelCase (replaces is_manual)
  isUsed: boolean;              // ✅ camelCase
  usedInEpisodeId: number | null; // ✅ camelCase
  status: 'active' | 'used' | 'archived';  // ✅ camelCase
  relevanceScore: number | null;  // ✅ camelCase
  sourceArticleCount: number;   // ✅ camelCase
  createdDate: string;          // ✅ camelCase (ISO 8601)
}
```

**Note**: `research_sources` field does NOT exist in the Topics API contract. This appears to be from a different endpoint (Episode Details API). If this field is needed, it should come from a separate API call or be part of an extended type.

**Recommendation**: Use Option 1 (import generated type) to ensure automatic updates when contract changes.

---

## File 2: `frontend/components/episodes/TopicsOverview.tsx`

**Issues**:
- Lines 62, 66, 68, 78: Uses `topic.topic_id` (snake_case)
- Line 78: Uses `topic.is_manual` (snake_case boolean)

### Current Code (lines 60-100):
```typescript
import type { EpisodeTopic } from '@/lib/types/episode';

export function TopicsOverview({ topics }: TopicsOverviewProps) {
  const [expandedTopics, setExpandedTopics] = useState<Set<number>>(new Set());

  const toggleTopic = (topicId: number) => {
    // ... toggle logic ...
  };

  return (
    <div className="space-y-2">
      {topics.map((topic) => {
        const isExpanded = expandedTopics.has(topic.topic_id);  // ❌ WRONG

        return (
          <Card
            key={topic.topic_id}  // ❌ WRONG
            className="overflow-hidden"
            data-testid={`topic-card-${topic.topic_id}`}  // ❌ WRONG
          >
            <CardContent className="p-4">
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-medium text-slate-900 dark:text-white">
                      {topic.title}
                    </h4>
                    {topic.is_manual && (  // ❌ WRONG
                      <Badge variant="secondary" className="text-xs">
                        Manual
                      </Badge>
                    )}
                  </div>
                  {/* ... */}
                </div>
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
```

### Required Fix:
```typescript
import type { TopicResponse } from '@/types/api/topics.generated';

interface TopicsOverviewProps {
  topics: TopicResponse[];  // ✅ Use generated type
}

export function TopicsOverview({ topics }: TopicsOverviewProps) {
  const [expandedTopics, setExpandedTopics] = useState<Set<number>>(new Set());

  const toggleTopic = (topicId: number) => {
    // ... toggle logic unchanged ...
  };

  return (
    <div className="space-y-2">
      {topics.map((topic) => {
        const isExpanded = expandedTopics.has(topic.topicId);  // ✅ CORRECT

        return (
          <Card
            key={topic.topicId}  // ✅ CORRECT
            className="overflow-hidden"
            data-testid={`topic-card-${topic.topicId}`}  // ✅ CORRECT
          >
            <CardContent className="p-4">
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-medium text-slate-900 dark:text-white">
                      {topic.title}
                    </h4>
                    {topic.topicSource === 'manual' && (  // ✅ CORRECT
                      <Badge variant="secondary" className="text-xs">
                        Manual
                      </Badge>
                    )}
                    {/* Optional: Show additional metadata */}
                    {topic.isUsed && (
                      <Badge variant="outline" className="text-xs">
                        Used
                      </Badge>
                    )}
                    {topic.relevanceScore && (
                      <span className="text-xs text-slate-500">
                        Score: {topic.relevanceScore}
                      </span>
                    )}
                  </div>
                  {/* ... */}
                </div>
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
```

**Changes**:
- `topic.topic_id` → `topic.topicId` (3 places)
- `topic.is_manual` → `topic.topicSource === 'manual'`
- Import `TopicResponse` from generated types
- Added optional badges for `isUsed` and `relevanceScore`

---

## File 3: `frontend/components/episodes/TopicSummary.tsx`

**File to check**: `/home/user/podforger/frontend/components/episodes/TopicSummary.tsx`

**Search for snake_case patterns**:
```bash
rg "topic_id|is_manual" frontend/components/episodes/TopicSummary.tsx
```

**Expected Fix Pattern**:
```typescript
import type { TopicResponse } from '@/types/api/topics.generated';

interface TopicSummaryProps {
  topic: TopicResponse;  // ✅ Use generated type
}

export function TopicSummary({ topic }: TopicSummaryProps) {
  return (
    <div>
      <h3>{topic.title}</h3>  {/* ✅ OK */}
      <p>{topic.description}</p>  {/* ✅ OK */}
      {topic.topicSource === 'manual' && <Badge>Manual</Badge>}  {/* ✅ CORRECT */}
      <span>Relevance: {topic.relevanceScore || 'N/A'}</span>  {/* ✅ CORRECT */}
    </div>
  );
}
```

---

## File 4: `frontend/components/episodes/TopicResearchModal.tsx`

**File to check**: `/home/user/podforger/frontend/components/episodes/TopicResearchModal.tsx`

**Note**: This component references `research_sources` which is NOT in the Topics API contract. This field likely comes from the Episode Details API.

**Expected Fix Pattern**:
```typescript
import type { TopicResponse } from '@/types/api/topics.generated';

// Extend if episode-specific fields needed
interface EpisodeTopicWithResearch extends TopicResponse {
  researchSources?: Array<{  // ✅ camelCase if from Episode API
    sourceId: number;
    url: string;
    title: string;
    description: string;
    retrievedAt: string;
  }>;
}

interface TopicResearchModalProps {
  topic: EpisodeTopicWithResearch;
  open: boolean;
  onClose: () => void;
}

export function TopicResearchModal({ topic, open, onClose }: TopicResearchModalProps) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{topic.title}</DialogTitle>  {/* ✅ OK */}
          <p>{topic.description}</p>  {/* ✅ OK */}
        </DialogHeader>

        {topic.researchSources && topic.researchSources.length > 0 && (  // ✅ CORRECT
          <div>
            <h4>Research Sources ({topic.sourceArticleCount})</h4>  {/* ✅ CORRECT */}
            {topic.researchSources.map((source) => (
              <div key={source.sourceId}>  {/* ✅ CORRECT */}
                <a href={source.url}>{source.title}</a>
              </div>
            ))}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
```

**Changes**:
- Import `TopicResponse` from generated types
- Extend with `researchSources` if needed (from Episode API)
- Update `topic.topic_id` → `topic.topicId`
- Update `source.source_id` → `source.sourceId`
- Update `source.retrieved_at` → `source.retrievedAt`

---

## File 5: `frontend/lib/api/endpoints.ts`

**Issue**: No Topics API endpoints defined

**Required Addition**:
```typescript
export const TOPIC_ENDPOINTS = {
  CREATE: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  LIST: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  DETAIL: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  UPDATE: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  DELETE: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
} as const;
```

---

## Optional: Create Topics API Client

**File**: `frontend/lib/api/topics.ts` (NEW)

```typescript
import type {
  TopicCreateRequest,
  TopicUpdateRequest,
  TopicResponse,
  TopicListResponse,
} from '@/types/api/topics.generated';
import { TOPIC_ENDPOINTS } from './endpoints';

/**
 * Create a manual topic for a podcast
 */
export async function createTopic(
  podcastId: number,
  data: TopicCreateRequest,
  token: string
): Promise<TopicResponse> {
  const response = await fetch(TOPIC_ENDPOINTS.CREATE(podcastId), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(data),  // TypeScript validates camelCase
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to create topic');
  }

  return response.json();
}

/**
 * List topics for a podcast with optional filters
 */
export async function listTopics(
  podcastId: number,
  filters?: {
    status?: 'active' | 'used' | 'archived';
    source?: 'manual' | 'llm' | 'search';
    page?: number;
    pageSize?: number;  // ✅ camelCase
  },
  token?: string
): Promise<TopicListResponse> {
  const params = new URLSearchParams();
  if (filters?.status) params.append('status', filters.status);
  if (filters?.source) params.append('source', filters.source);
  if (filters?.page) params.append('page', filters.page.toString());
  if (filters?.pageSize) params.append('pageSize', filters.pageSize.toString());  // ✅ camelCase

  const url = `${TOPIC_ENDPOINTS.LIST(podcastId)}?${params}`;
  const headers: HeadersInit = {};
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(url, { headers });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to list topics');
  }

  return response.json();
}

/**
 * Get topic details
 */
export async function getTopic(
  podcastId: number,
  topicId: number,
  token: string
): Promise<TopicResponse> {
  const response = await fetch(
    TOPIC_ENDPOINTS.DETAIL(podcastId, topicId),
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get topic');
  }

  return response.json();
}

/**
 * Update topic
 */
export async function updateTopic(
  podcastId: number,
  topicId: number,
  data: TopicUpdateRequest,
  token: string
): Promise<TopicResponse> {
  const response = await fetch(
    TOPIC_ENDPOINTS.UPDATE(podcastId, topicId),
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(data),
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to update topic');
  }

  return response.json();
}

/**
 * Delete (archive) topic
 */
export async function deleteTopic(
  podcastId: number,
  topicId: number,
  token: string
): Promise<void> {
  const response = await fetch(
    TOPIC_ENDPOINTS.DELETE(podcastId, topicId),
    {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to delete topic');
  }
}
```

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (Topics-specific):
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case topic field names
rg "topic_id|is_manual|research_sources" \
   components/episodes/ \
   lib/types/ \
   --type ts --type tsx -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: Topic ID Field**
- Find: `topic.topic_id`
- Replace: `topic.topicId`

**Pattern 2: Manual Topic Check**
- Find: `topic.is_manual`
- Replace: `topic.topicSource === 'manual'`

**Pattern 3: Research Sources**
- Find: `research_sources`
- Replace: `researchSources`

**Pattern 4: Source ID**
- Find: `source_id`
- Replace: `sourceId`

**Pattern 5: Retrieved At**
- Find: `retrieved_at`
- Replace: `retrievedAt`

---

## Testing Requirements

After making the changes, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to field names

### 2. Import Check
```bash
# Verify generated types are imported
rg "from '@/types/api/topics.generated'" src/ --type ts
```

**Expected**: At least 3 files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (topics fields)
rg "\.topic_id|\.is_manual|\.research_sources" components/episodes/ --type tsx
```

**Expected**: 0 results (all converted to camelCase)

---

## Validation Steps

1. **Topics Overview**:
   - Component renders without errors
   - Topic cards display correctly
   - Manual/LLM/Search badges show based on `topicSource`
   - Relevance score displays if present
   - No console errors about missing fields

2. **Topic Summary**:
   - Topic details render correctly
   - All fields use camelCase
   - No TypeScript errors

3. **Topic Research Modal**:
   - Modal opens without errors
   - Research sources display (if available)
   - Source IDs and timestamps use camelCase
   - No console errors

4. **API Client** (if created):
   - Test CRUD operations
   - Verify camelCase in network requests
   - Check request/response bodies match contract

---

## Critical Rules

**DO NOT**:
- ❌ Change component functionality or business logic
- ❌ Remove error handling
- ❌ Modify styling or UI layout
- ❌ Change component structure
- ❌ Remove any existing features

**DO**:
- ✅ Only change field names from snake_case to camelCase
- ✅ Import and use generated types
- ✅ Update manual type definitions to extend generated types
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact
- ✅ Add missing fields from contract where appropriate

---

## Summary of Changes

| File | Changes Required | Fields/Updates |
|------|-----------------|----------------|
| lib/types/episode.ts | Update/replace EpisodeTopic | Replace with generated type or update 11 fields |
| TopicsOverview.tsx | Fix field references | topic_id → topicId (3×), is_manual → topicSource |
| TopicSummary.tsx | Fix field references | topic_id → topicId, is_manual → topicSource |
| TopicResearchModal.tsx | Fix field references | topic_id → topicId, source fields |
| lib/api/endpoints.ts | Add Topics endpoints | 5 new endpoint constants |
| lib/api/topics.ts (NEW) | Create API client | 5 CRUD functions |

**Total Files**: 4-6 (depending on whether API client is created)
**Total Field Conversions**: 11+ field references

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ Components work correctly with camelCase
8. ✅ All topic metadata displays properly

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/topics-api.yaml`
- **Generated Types**: `frontend/src/types/api/topics.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/topics-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/topics-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all affected frontend files with the exact changes specified above. Use the generated types from `@/types/api/topics.generated` and replace all snake_case field names with camelCase equivalents. Focus on the 3 main component files and the type definition file. Optionally create the Topics API client for future use.
