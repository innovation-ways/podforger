# AI Agent Prompt: Implement Frontend for Articles API Contract

**Contract**: `api-contracts/v1/articles-api.yaml`
**Generated Types**: `frontend/src/types/api/articles.generated.ts`
**Task**: Create NEW frontend implementation using generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Implement the Articles API frontend integration from scratch using camelCase field names (as defined in the OpenAPI contract) and auto-generated TypeScript types.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/articles.generated`
- ✅ Create API client module with camelCase field names
- ✅ Create React hook for unclassified article count
- ✅ Create UI component to display unclassified count badge
- ✅ Use camelCase throughout (matching contract)
- ✅ Implement proper error handling and loading states

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import type {
  paths,
  components,
} from '@/types/api/articles.generated';

// Extract specific types
type UnclassifiedCountResponse = components['schemas']['UnclassifiedCountResponse'];
type GetUnclassifiedCountParams = paths['/api/v1/articles/unclassified/count']['get']['parameters']['query'];
type ErrorResponse = components['schemas']['ErrorResponse'];
```

---

## Files to Create

### Summary
- **1 API client module** (new file)
- **1 React Query hook** (new file)
- **1 UI component** (new file)
- **1 API endpoint constants update** (existing file)
- **Total**: 3 new files + 1 file update

---

## File 1: `frontend/lib/api/articles.ts` (NEW FILE)

**Purpose**: API client for Articles API endpoints

**Full File Content**:
```typescript
/**
 * Articles API Client
 *
 * Provides type-safe access to article-related endpoints.
 * Auto-generated types from: api-contracts/v1/articles-api.yaml
 */

import { apiClient } from './client';
import type {
  paths,
  components
} from '@/types/api/articles.generated';

// Extract types from generated schema
type UnclassifiedCountResponse = components['schemas']['UnclassifiedCountResponse'];
type GetUnclassifiedCountParams = paths['/api/v1/articles/unclassified/count']['get']['parameters']['query'];
type ErrorResponse = components['schemas']['ErrorResponse'];

export interface ArticlesApi {
  /**
   * Get count of unclassified articles for a podcast
   *
   * @param params - Query parameters with podcastId
   * @returns Promise with unclassified article count
   * @throws Error with ErrorResponse structure on failure
   *
   * @example
   * ```typescript
   * const result = await articlesApi.getUnclassifiedCount({ podcastId: 123 });
   * console.log(result.count); // 42
   * ```
   */
  getUnclassifiedCount: (params: GetUnclassifiedCountParams) => Promise<UnclassifiedCountResponse>;
}

/**
 * Articles API implementation
 */
export const articlesApi: ArticlesApi = {
  getUnclassifiedCount: async (params: GetUnclassifiedCountParams): Promise<UnclassifiedCountResponse> => {
    try {
      // ✅ Using camelCase in query parameter (matches contract)
      const response = await apiClient.get<UnclassifiedCountResponse>(
        '/api/v1/articles/unclassified/count',
        {
          params: {
            podcastId: params.podcastId, // ✅ camelCase
          },
        }
      );
      return response.data;
    } catch (error: any) {
      // Re-throw with proper error structure
      if (error.response?.data) {
        const errorData = error.response.data as ErrorResponse;
        throw new Error(errorData.detail || 'Failed to get unclassified count');
      }
      throw new Error('Network error: Failed to get unclassified count');
    }
  },
};

// Export types for use in components
export type {
  UnclassifiedCountResponse,
  GetUnclassifiedCountParams,
  ErrorResponse
};
```

---

## File 2: `frontend/lib/hooks/useUnclassifiedCount.ts` (NEW FILE)

**Purpose**: React Query hook for fetching unclassified article count

**Full File Content**:
```typescript
/**
 * React Query hook for unclassified article count
 *
 * Fetches the count of unclassified articles for a given podcast.
 * Used to show badges/counters in the UI indicating how many articles
 * need classification before episode generation can proceed.
 */

import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { articlesApi, type UnclassifiedCountResponse } from '@/lib/api/articles';

export interface UseUnclassifiedCountOptions {
  /**
   * Podcast ID to check unclassified articles for
   */
  podcastId: number;

  /**
   * Whether to enable automatic refetching
   * @default true
   */
  enabled?: boolean;

  /**
   * Refetch interval in milliseconds
   * @default 30000 (30 seconds)
   */
  refetchInterval?: number;
}

export interface UseUnclassifiedCountReturn extends UseQueryResult<UnclassifiedCountResponse, Error> {
  /**
   * Unclassified article count (convenience accessor)
   */
  count: number | undefined;
}

/**
 * Hook to fetch unclassified article count for a podcast
 *
 * @param options - Hook options with podcastId
 * @returns Query result with count data and loading/error states
 *
 * @example
 * ```typescript
 * function MyComponent({ podcastId }: { podcastId: number }) {
 *   const { count, isLoading, error } = useUnclassifiedCount({ podcastId });
 *
 *   if (isLoading) return <span>Loading...</span>;
 *   if (error) return <span>Error: {error.message}</span>;
 *
 *   return <span>{count} unclassified articles</span>;
 * }
 * ```
 */
export function useUnclassifiedCount(
  options: UseUnclassifiedCountOptions
): UseUnclassifiedCountReturn {
  const {
    podcastId,
    enabled = true,
    refetchInterval = 30000, // Default: refetch every 30 seconds
  } = options;

  const query = useQuery({
    queryKey: ['articles', 'unclassified-count', podcastId],
    queryFn: async () => {
      return await articlesApi.getUnclassifiedCount({
        podcastId // ✅ camelCase parameter
      });
    },
    enabled: enabled && !!podcastId && podcastId > 0,
    refetchInterval,
    staleTime: 15000, // Consider data stale after 15 seconds
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
  });

  return {
    ...query,
    count: query.data?.count,
  };
}
```

---

## File 3: `frontend/components/articles/UnclassifiedBadge.tsx` (NEW FILE)

**Purpose**: UI component to display unclassified article count

**Full File Content**:
```typescript
/**
 * UnclassifiedBadge Component
 *
 * Displays a badge showing the count of unclassified articles for a podcast.
 * Updates automatically every 30 seconds.
 */

import React from 'react';
import { useUnclassifiedCount } from '@/lib/hooks/useUnclassifiedCount';
import { Badge } from '@/components/ui/badge';
import { Loader2, AlertCircle, FileText } from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

export interface UnclassifiedBadgeProps {
  /**
   * Podcast ID to check unclassified articles for
   */
  podcastId: number;

  /**
   * Whether to show the badge when count is 0
   * @default false
   */
  showWhenZero?: boolean;

  /**
   * Custom class name for styling
   */
  className?: string;

  /**
   * Variant style for the badge
   * @default "default"
   */
  variant?: 'default' | 'secondary' | 'destructive' | 'outline';
}

/**
 * Badge component showing unclassified article count
 *
 * @example
 * ```typescript
 * // Show badge in podcast list
 * <UnclassifiedBadge podcastId={123} />
 *
 * // Show even when count is 0
 * <UnclassifiedBadge podcastId={123} showWhenZero />
 *
 * // Custom styling
 * <UnclassifiedBadge
 *   podcastId={123}
 *   variant="destructive"
 *   className="ml-2"
 * />
 * ```
 */
export function UnclassifiedBadge({
  podcastId,
  showWhenZero = false,
  className,
  variant = 'default',
}: UnclassifiedBadgeProps) {
  const { count, isLoading, error } = useUnclassifiedCount({
    podcastId,
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  // Loading state
  if (isLoading) {
    return (
      <Badge variant="outline" className={className}>
        <Loader2 className="mr-1 h-3 w-3 animate-spin" />
        <span className="text-xs">Loading...</span>
      </Badge>
    );
  }

  // Error state
  if (error) {
    return (
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger>
            <Badge variant="destructive" className={className}>
              <AlertCircle className="mr-1 h-3 w-3" />
              <span className="text-xs">Error</span>
            </Badge>
          </TooltipTrigger>
          <TooltipContent>
            <p className="text-xs">{error.message}</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    );
  }

  // Don't show if count is 0 and showWhenZero is false
  if (!showWhenZero && count === 0) {
    return null;
  }

  // Determine badge variant based on count
  const badgeVariant = count === 0 ? 'secondary' : variant;

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger>
          <Badge variant={badgeVariant} className={className}>
            <FileText className="mr-1 h-3 w-3" />
            <span className="text-xs font-semibold">{count ?? 0}</span>
          </Badge>
        </TooltipTrigger>
        <TooltipContent>
          <p className="text-xs">
            {count === 0
              ? 'All articles classified'
              : count === 1
              ? '1 unclassified article'
              : `${count} unclassified articles`}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            Articles need classification before episode generation
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

/**
 * Compact version of UnclassifiedBadge (number only, no icon)
 */
export function UnclassifiedCount({
  podcastId,
  className,
}: Pick<UnclassifiedBadgeProps, 'podcastId' | 'className'>) {
  const { count, isLoading } = useUnclassifiedCount({ podcastId });

  if (isLoading) {
    return <span className={className}>...</span>;
  }

  return (
    <span className={className}>
      {count ?? 0}
    </span>
  );
}
```

---

## File 4: `frontend/lib/api/endpoints.ts` (UPDATE EXISTING)

**Purpose**: Add Articles API endpoint constants

**Location**: Find the file that contains API endpoint constants (likely `frontend/lib/api/client.ts` or similar)

**Add to existing file**:
```typescript
/**
 * Articles API endpoints
 */
export const ARTICLE_ENDPOINTS = {
  UNCLASSIFIED_COUNT: '/api/v1/articles/unclassified/count',
} as const;
```

**Alternative** (if endpoints.ts doesn't exist):
Create `frontend/lib/api/endpoints.ts`:
```typescript
/**
 * API Endpoint Constants
 *
 * Centralized endpoint definitions for type safety and maintainability.
 */

/**
 * Articles API endpoints
 */
export const ARTICLE_ENDPOINTS = {
  UNCLASSIFIED_COUNT: '/api/v1/articles/unclassified/count',
} as const;

// Export type for TypeScript
export type ArticleEndpoint = typeof ARTICLE_ENDPOINTS[keyof typeof ARTICLE_ENDPOINTS];
```

---

## Integration Example: Use in Podcast List

**File**: `frontend/components/podcasts/PodcastCard.tsx` (or similar)

**Add UnclassifiedBadge to existing podcast cards**:

```typescript
import { UnclassifiedBadge } from '@/components/articles/UnclassifiedBadge';

export function PodcastCard({ podcast }: { podcast: Podcast }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>{podcast.title}</CardTitle>
          {/* ✅ Add unclassified badge */}
          <UnclassifiedBadge
            podcastId={podcast.id}
            variant="secondary"
          />
        </div>
      </CardHeader>
      <CardContent>
        {/* ... rest of card content ... */}
      </CardContent>
    </Card>
  );
}
```

---

## Integration Example: Use in Episode Generation Form

**File**: `frontend/components/episodes/GenerateEpisodeDialog.tsx` (or similar)

**Show unclassified count before episode generation**:

```typescript
import { useUnclassifiedCount } from '@/lib/hooks/useUnclassifiedCount';
import { Alert, AlertDescription } from '@/components/ui/alert';

export function GenerateEpisodeDialog({ podcastId }: { podcastId: number }) {
  const { count, isLoading } = useUnclassifiedCount({ podcastId });

  return (
    <Dialog>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Generate New Episode</DialogTitle>
        </DialogHeader>

        {/* ✅ Show warning if unclassified articles exist */}
        {!isLoading && count > 0 && (
          <Alert variant="warning">
            <AlertDescription>
              ⚠️ There are <strong>{count} unclassified articles</strong> for this podcast.
              Consider classifying them before generating the episode for better topic discovery.
            </AlertDescription>
          </Alert>
        )}

        {/* ... rest of dialog content ... */}
      </DialogContent>
    </Dialog>
  );
}
```

---

## Testing Requirements

After creating the files, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors

### 2. Import Check
```bash
# Verify generated types are used
rg "from '@/types/api/articles.generated'" src/ --type ts
```

**Expected**: At least 1 file importing generated types (articles.ts)

### 3. camelCase Usage
```bash
# Verify camelCase is used for podcastId
rg "podcastId" src/lib/api/articles.ts src/lib/hooks/useUnclassifiedCount.ts --type ts
```

**Expected**: Multiple matches showing camelCase usage

### 4. No snake_case Usage
```bash
# Verify no snake_case in new files
rg "podcast_id" src/lib/api/articles.ts src/lib/hooks/useUnclassifiedCount.ts src/components/articles/ --type ts
```

**Expected**: 0 results (all should be camelCase)

---

## Manual Testing Steps

### 1. Start Backend Server
```bash
cd /home/user/podforger/backend
uvicorn app.main:app --reload
```

### 2. Start Frontend Development Server
```bash
cd /home/user/podforger/frontend
npm run dev
```

### 3. Test UnclassifiedBadge Component

**Navigate to podcast list/dashboard where you added the badge**

**Expected behavior**:
- ✅ Badge shows loading state initially
- ✅ Badge displays count after loading completes
- ✅ Hovering badge shows tooltip with description
- ✅ Badge updates automatically every 30 seconds
- ✅ Error state shows if API call fails

### 4. Test API Client Directly

**Browser console**:
```javascript
// Import the API client
import { articlesApi } from '@/lib/api/articles';

// Test fetching unclassified count
const result = await articlesApi.getUnclassifiedCount({ podcastId: 1 });
console.log('Unclassified count:', result.count);
```

**Expected console output**:
```
Unclassified count: 42
```

### 5. Test React Hook

**Add temporary debug component**:
```typescript
function DebugUnclassifiedCount() {
  const { count, isLoading, error } = useUnclassifiedCount({ podcastId: 1 });

  return (
    <div>
      <p>Loading: {isLoading ? 'Yes' : 'No'}</p>
      <p>Count: {count}</p>
      <p>Error: {error?.message || 'None'}</p>
    </div>
  );
}
```

---

## Critical Rules

**DO NOT**:
- ❌ Use snake_case field names (podcast_id, article_id, etc.)
- ❌ Create manual TypeScript types that duplicate generated types
- ❌ Hardcode API endpoint URLs (use constants)
- ❌ Skip error handling
- ❌ Skip loading states

**DO**:
- ✅ Use camelCase field names (podcastId)
- ✅ Import and use generated types from articles.generated.ts
- ✅ Implement proper error handling with ErrorResponse type
- ✅ Implement loading states for better UX
- ✅ Use React Query for caching and automatic refetching
- ✅ Add TypeScript JSDoc comments for all public interfaces
- ✅ Use Tooltip component to provide context for badges

---

## File Structure Summary

```
frontend/
├── src/
│   ├── types/
│   │   └── api/
│   │       └── articles.generated.ts        # ✅ Auto-generated (from type-gen script)
│   │
│   ├── lib/
│   │   ├── api/
│   │   │   ├── articles.ts                  # ✅ NEW: API client module
│   │   │   └── endpoints.ts                 # ✅ UPDATE: Add ARTICLE_ENDPOINTS
│   │   │
│   │   └── hooks/
│   │       └── useUnclassifiedCount.ts      # ✅ NEW: React Query hook
│   │
│   └── components/
│       └── articles/
│           └── UnclassifiedBadge.tsx        # ✅ NEW: UI component
```

---

## Summary of Changes

| File | Type | Purpose |
|------|------|---------|
| articles.generated.ts | Auto-generated | TypeScript types from contract |
| articles.ts | NEW | API client with type-safe functions |
| useUnclassifiedCount.ts | NEW | React Query hook for data fetching |
| UnclassifiedBadge.tsx | NEW | UI component for displaying count |
| endpoints.ts | UPDATE | Add ARTICLE_ENDPOINTS constant |

**Total**: 3 new files + 1 update + 1 auto-generated file

---

## Expected Outcome

After implementing these changes:

1. ✅ Frontend sends camelCase requests to backend (`podcastId`)
2. ✅ Frontend receives camelCase responses from backend (`count`)
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ React Query provides caching and automatic refetching
8. ✅ UI components show loading/error states correctly
9. ✅ Unclassified article counts display in podcast list/dashboard
10. ✅ Tooltips provide context to users

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/articles-api.yaml`
- **Generated Types**: `frontend/src/types/api/articles.generated.ts`
- **Frontend Compliance Report**: `docs/reports/contract-extraction/articles-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/articles-backend-updates.md`

---

## Optional Enhancements

### 1. Add to React-Admin Dashboard (if using react-admin)

**File**: `frontend/src/admin/resources/podcasts/PodcastList.tsx`

```typescript
import { UnclassifiedCount } from '@/components/articles/UnclassifiedBadge';

<Datagrid>
  <TextField source="title" />
  <FunctionField
    label="Unclassified"
    render={(record: any) => <UnclassifiedCount podcastId={record.id} />}
  />
  {/* ... other fields ... */}
</Datagrid>
```

### 2. Add Classification Prompt

Show a prompt to classify articles when count is high:

```typescript
function ClassificationPrompt({ podcastId }: { podcastId: number }) {
  const { count } = useUnclassifiedCount({ podcastId });

  if (!count || count < 10) return null;

  return (
    <Alert variant="info">
      <AlertDescription>
        You have {count} unclassified articles.
        <Button variant="link" onClick={() => router.push('/classify')}>
          Classify now
        </Button>
      </AlertDescription>
    </Alert>
  );
}
```

---

**Agent Instructions**: Read this entire document, then create the 3 new files and update the endpoints file as specified above. Use the generated types from `@/types/api/articles.generated` and implement all components with proper TypeScript types, error handling, and loading states. Pay special attention to using camelCase field names throughout.
