# AI Agent Prompt: Implement Frontend for TTS Jobs API Contract

**Contract**: `api-contracts/v1/tts-jobs-api.yaml`
**Generated Types**: `frontend/src/types/api/tts-jobs.generated.ts`
**Task**: Create type-safe frontend implementation from scratch
**Standard**: OpenAPI contract uses camelCase, all frontend code must match

---

## Objective

Implement frontend code for the TTS Jobs API using auto-generated types from the OpenAPI contract. Since no frontend implementation currently exists, this is a **greenfield implementation** with contract-first approach.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/tts-jobs.generated`
- ✅ Use camelCase field names (matching contract)
- ✅ Create type-safe API client
- ✅ Implement job polling/monitoring components
- ✅ Handle all job states (pending, processing, completed, failed)
- ✅ Provide retry functionality for failed jobs
- ✅ Implement pagination for job lists

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import type {
  CreateTTSJobRequest,
  CreateTTSJobResponse,
  TTSJobResponse,
  RetryJobResponse,
  ListTTSJobsResponse,
  ErrorResponse
} from '@/types/api/tts-jobs.generated';
```

---

## Files to Create

### Summary
- **1 API client file** (type-safe fetch wrapper)
- **3 React components** (job monitor, job list, job retry button)
- **1 React hook** (job polling logic)
- **Total new code**: ~600 lines

---

## File 1: `frontend/src/lib/api/tts-jobs.ts` (API Client)

**Purpose**: Type-safe API client for all TTS Jobs endpoints
**Location**: Create new file at `/home/user/podforger/frontend/src/lib/api/tts-jobs.ts`

**Full File Content**:
```typescript
/**
 * TTS Jobs API Client
 * Auto-generated types from api-contracts/v1/tts-jobs-api.yaml
 * All field names are camelCase (matching contract)
 */

import type {
  CreateTTSJobRequest,
  CreateTTSJobResponse,
  TTSJobResponse,
  RetryJobResponse,
  ListTTSJobsResponse,
  ErrorResponse,
} from "@/types/api/tts-jobs.generated";

const TTS_API_BASE =
  process.env.NEXT_PUBLIC_TTS_API_URL || "http://localhost:8001";

/**
 * TTS Jobs API Client
 * Handles async audio generation job lifecycle
 */
export class TTSJobsAPIClient {
  /**
   * Submit TTS job (async, returns jobId immediately)
   *
   * @param request - Job creation request
   * @returns Job creation response with jobId
   * @throws Error if validation fails or server error
   *
   * @example
   * const response = await ttsJobsAPI.createJob({
   *   segmentId: 123,
   *   scriptText: "Welcome to the podcast",
   *   voiceFiles: ["voice_alex.wav", "voice_sam.wav"],
   *   numSpeakers: 2,
   *   languageCode: "en",
   * });
   * console.log(`Job created with ID: ${response.jobId}`);
   */
  async createJob(
    request: CreateTTSJobRequest
  ): Promise<CreateTTSJobResponse> {
    const response = await fetch(`${TTS_API_BASE}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request), // ✅ TypeScript validates camelCase fields
    });

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      throw new Error(`Failed to create TTS job: ${error.detail}`);
    }

    return response.json();
  }

  /**
   * Poll job status (use for completion checking)
   *
   * @param jobId - Unique TTS job ID
   * @returns Current job status and metadata
   * @throws Error if job not found or server error
   *
   * @example
   * const job = await ttsJobsAPI.getJobStatus(456);
   * if (job.status === "completed") {
   *   console.log(`Audio ready at: ${job.audioFilePath}`);
   * }
   */
  async getJobStatus(jobId: number): Promise<TTSJobResponse> {
    const response = await fetch(`${TTS_API_BASE}/jobs/${jobId}`);

    if (!response.ok) {
      if (response.status === 404) {
        throw new Error(`TTS job ${jobId} not found`);
      }
      const error: ErrorResponse = await response.json();
      throw new Error(`Failed to get job status: ${error.detail}`);
    }

    return response.json();
  }

  /**
   * List jobs with optional filtering and pagination
   *
   * @param params - Query parameters for filtering and pagination
   * @returns Paginated list of jobs
   * @throws Error if validation fails or server error
   *
   * @example
   * // Get all pending jobs
   * const response = await ttsJobsAPI.listJobs({ status: "pending" });
   * console.log(`Found ${response.total} pending jobs`);
   *
   * @example
   * // Get jobs for a specific segment
   * const response = await ttsJobsAPI.listJobs({
   *   segmentId: 123,
   *   page: 1,
   *   pageSize: 20,
   * });
   */
  async listJobs(params?: {
    status?: "pending" | "processing" | "completed" | "failed";
    segmentId?: number;
    page?: number;
    pageSize?: number;
  }): Promise<ListTTSJobsResponse> {
    const queryParams = new URLSearchParams();
    if (params?.status) queryParams.append("status", params.status);
    if (params?.segmentId)
      queryParams.append("segmentId", params.segmentId.toString());
    if (params?.page) queryParams.append("page", params.page.toString());
    if (params?.pageSize)
      queryParams.append("pageSize", params.pageSize.toString());

    const url = `${TTS_API_BASE}/jobs${
      queryParams.toString() ? `?${queryParams.toString()}` : ""
    }`;
    const response = await fetch(url);

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      throw new Error(`Failed to list jobs: ${error.detail}`);
    }

    return response.json();
  }

  /**
   * Retry failed job
   *
   * @param jobId - Unique TTS job ID to retry
   * @returns Retry response confirming job reset
   * @throws Error if job cannot be retried or server error
   *
   * @example
   * const response = await ttsJobsAPI.retryJob(456);
   * console.log(response.message); // "Job reset for retry"
   */
  async retryJob(jobId: number): Promise<RetryJobResponse> {
    const response = await fetch(`${TTS_API_BASE}/jobs/${jobId}/retry`, {
      method: "POST",
    });

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      if (response.status === 400) {
        // Job cannot be retried (not failed, or max retries exceeded)
        throw new Error(error.detail);
      }
      throw new Error(`Failed to retry job: ${error.detail}`);
    }

    return response.json();
  }
}

/**
 * Singleton API client instance
 * Use this for all TTS Jobs API calls
 */
export const ttsJobsAPI = new TTSJobsAPIClient();
```

**Features**:
- ✅ Full TypeScript type safety
- ✅ All field names are camelCase
- ✅ JSDoc documentation for all methods
- ✅ Error handling with typed error responses
- ✅ Query parameter construction for list endpoint
- ✅ Singleton pattern for easy importing

---

## File 2: `frontend/src/hooks/useTTSJobPolling.ts` (Polling Hook)

**Purpose**: React hook for polling TTS job status until completion
**Location**: Create new file at `/home/user/podforger/frontend/src/hooks/useTTSJobPolling.ts`

**Full File Content**:
```typescript
/**
 * React hook for polling TTS job status
 * Polls every 5 seconds until job is completed or failed
 */

import { useState, useEffect, useCallback } from "react";
import { ttsJobsAPI } from "@/lib/api/tts-jobs";
import type { TTSJobResponse } from "@/types/api/tts-jobs.generated";

interface UseTTSJobPollingOptions {
  /** TTS job ID to poll */
  jobId: number | null;
  /** Polling interval in milliseconds (default: 5000ms) */
  interval?: number;
  /** Callback when job completes successfully */
  onComplete?: (job: TTSJobResponse) => void;
  /** Callback when job fails */
  onError?: (error: string, job: TTSJobResponse | null) => void;
  /** Whether to start polling immediately (default: true) */
  enabled?: boolean;
}

interface UseTTSJobPollingReturn {
  /** Current job status */
  job: TTSJobResponse | null;
  /** Whether currently polling */
  isPolling: boolean;
  /** Whether job is completed */
  isCompleted: boolean;
  /** Whether job has failed */
  isFailed: boolean;
  /** Error message if any */
  error: string | null;
  /** Manually start polling */
  startPolling: () => void;
  /** Manually stop polling */
  stopPolling: () => void;
  /** Retry failed job */
  retry: () => Promise<void>;
}

/**
 * Hook for polling TTS job status
 *
 * @example
 * const { job, isCompleted, isFailed, retry } = useTTSJobPolling({
 *   jobId: 456,
 *   onComplete: (job) => {
 *     console.log(`Audio ready: ${job.audioFilePath}`);
 *   },
 *   onError: (error) => {
 *     console.error(`TTS failed: ${error}`);
 *   },
 * });
 */
export function useTTSJobPolling({
  jobId,
  interval = 5000,
  onComplete,
  onError,
  enabled = true,
}: UseTTSJobPollingOptions): UseTTSJobPollingReturn {
  const [job, setJob] = useState<TTSJobResponse | null>(null);
  const [isPolling, setIsPolling] = useState(enabled);
  const [error, setError] = useState<string | null>(null);

  const isCompleted = job?.status === "completed";
  const isFailed = job?.status === "failed";

  const startPolling = useCallback(() => {
    setIsPolling(true);
  }, []);

  const stopPolling = useCallback(() => {
    setIsPolling(false);
  }, []);

  const retry = useCallback(async () => {
    if (!jobId) return;

    try {
      await ttsJobsAPI.retryJob(jobId);
      setError(null);
      startPolling(); // Resume polling after retry
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Retry failed";
      setError(errorMsg);
      onError?.(errorMsg, job);
    }
  }, [jobId, job, onError, startPolling]);

  useEffect(() => {
    if (!jobId || !isPolling) return;

    const pollStatus = async () => {
      try {
        const status = await ttsJobsAPI.getJobStatus(jobId);
        setJob(status);

        // Stop polling when completed or failed
        if (status.status === "completed") {
          setIsPolling(false);
          onComplete?.(status);
        } else if (status.status === "failed") {
          setIsPolling(false);
          onError?.(status.errorMessage || "TTS generation failed", status);
        }
      } catch (err) {
        const errorMsg =
          err instanceof Error ? err.message : "Failed to fetch job status";
        setError(errorMsg);
        setIsPolling(false);
        onError?.(errorMsg, null);
      }
    };

    // Initial poll
    pollStatus();

    // Poll at interval
    const intervalId = setInterval(pollStatus, interval);

    return () => clearInterval(intervalId);
  }, [jobId, isPolling, interval, onComplete, onError]);

  return {
    job,
    isPolling,
    isCompleted,
    isFailed,
    error,
    startPolling,
    stopPolling,
    retry,
  };
}
```

**Features**:
- ✅ Automatic polling with configurable interval
- ✅ Auto-stops when job completes or fails
- ✅ Manual start/stop controls
- ✅ Retry functionality for failed jobs
- ✅ TypeScript type safety with generated types
- ✅ Callback hooks for completion and errors

---

## File 3: `frontend/src/components/tts/TTSJobMonitor.tsx` (Job Monitor Component)

**Purpose**: React component to display and monitor TTS job status
**Location**: Create new file at `/home/user/podforger/frontend/src/components/tts/TTSJobMonitor.tsx`

**Full File Content**:
```typescript
"use client";

import { useTTSJobPolling } from "@/hooks/useTTSJobPolling";
import type { TTSJobResponse } from "@/types/api/tts-jobs.generated";

interface TTSJobMonitorProps {
  /** TTS job ID to monitor */
  jobId: number;
  /** Callback when audio generation completes */
  onComplete?: (audioPath: string, job: TTSJobResponse) => void;
  /** Callback when job fails */
  onError?: (error: string) => void;
  /** Whether to show detailed metadata (default: false) */
  showDetails?: boolean;
}

/**
 * TTS Job Monitor Component
 * Displays job status and polls for completion
 *
 * @example
 * <TTSJobMonitor
 *   jobId={456}
 *   onComplete={(path) => console.log(`Audio ready: ${path}`)}
 *   onError={(error) => console.error(error)}
 *   showDetails={true}
 * />
 */
export function TTSJobMonitor({
  jobId,
  onComplete,
  onError,
  showDetails = false,
}: TTSJobMonitorProps) {
  const { job, isPolling, isCompleted, isFailed, retry } = useTTSJobPolling({
    jobId,
    onComplete: (job) => {
      if (job.audioFilePath) {
        onComplete?.(job.audioFilePath, job);
      }
    },
    onError: (error) => {
      onError?.(error);
    },
  });

  if (!job) {
    return (
      <div className="flex items-center space-x-2 text-gray-600">
        <div className="animate-spin h-4 w-4 border-2 border-blue-500 border-t-transparent rounded-full" />
        <span>Loading job status...</span>
      </div>
    );
  }

  return (
    <div className="space-y-3 p-4 border border-gray-200 rounded-lg">
      {/* Job Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <span className="text-sm font-medium text-gray-700">
            TTS Job #{job.jobId}
          </span>
          <span className="text-xs text-gray-500">
            Segment #{job.segmentId}
          </span>
        </div>
        <StatusBadge status={job.status} />
      </div>

      {/* Polling Indicator */}
      {isPolling && (
        <div className="flex items-center space-x-2 text-sm text-blue-600">
          <div className="animate-spin h-3 w-3 border-2 border-blue-600 border-t-transparent rounded-full" />
          <span>Polling for updates...</span>
        </div>
      )}

      {/* Processing Status */}
      {job.status === "processing" && job.startedAt && (
        <div className="text-sm text-gray-600">
          <div>⏳ Processing audio generation...</div>
          <div className="text-xs text-gray-500 mt-1">
            Started: {new Date(job.startedAt).toLocaleTimeString()}
          </div>
        </div>
      )}

      {/* Completed Status */}
      {isCompleted && (
        <div className="space-y-2">
          <div className="text-sm text-green-600 font-medium">
            ✅ Audio generation completed
          </div>
          {job.audioFilePath && (
            <div className="text-xs text-gray-600 bg-gray-50 p-2 rounded">
              <div className="font-mono break-all">{job.audioFilePath}</div>
            </div>
          )}
          {showDetails && (
            <div className="grid grid-cols-2 gap-2 text-xs text-gray-600">
              <div>
                <span className="font-medium">Duration:</span>{" "}
                {job.audioDurationSeconds?.toFixed(1)}s
              </div>
              <div>
                <span className="font-medium">Size:</span>{" "}
                {formatBytes(job.audioFileSizeBytes)}
              </div>
              <div>
                <span className="font-medium">Processing Time:</span>{" "}
                {job.processingTimeSeconds?.toFixed(1)}s
              </div>
              <div>
                <span className="font-medium">Completed:</span>{" "}
                {job.completedAt &&
                  new Date(job.completedAt).toLocaleTimeString()}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Failed Status */}
      {isFailed && (
        <div className="space-y-2">
          <div className="text-sm text-red-600 font-medium">
            ❌ Audio generation failed
          </div>
          {job.errorMessage && (
            <div className="text-xs text-red-600 bg-red-50 p-2 rounded">
              {job.errorMessage}
            </div>
          )}
          <div className="flex items-center justify-between text-xs text-gray-600">
            <span>
              Retry {job.retryCount} / {job.maxRetries}
            </span>
            {job.retryCount < job.maxRetries && (
              <button
                onClick={retry}
                className="px-3 py-1 bg-blue-500 text-white rounded hover:bg-blue-600 transition-colors"
              >
                Retry Job
              </button>
            )}
          </div>
        </div>
      )}

      {/* Pending Status */}
      {job.status === "pending" && (
        <div className="text-sm text-gray-600">
          <div>⏳ Job queued, waiting for worker...</div>
          <div className="text-xs text-gray-500 mt-1">
            Submitted: {new Date(job.submittedAt).toLocaleTimeString()}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Status badge component
 */
function StatusBadge({
  status,
}: {
  status: "pending" | "processing" | "completed" | "failed";
}) {
  const styles = {
    pending: "bg-gray-100 text-gray-700",
    processing: "bg-blue-100 text-blue-700",
    completed: "bg-green-100 text-green-700",
    failed: "bg-red-100 text-red-700",
  };

  return (
    <span
      className={`px-2 py-1 text-xs font-medium rounded ${
        styles[status] || styles.pending
      }`}
    >
      {status}
    </span>
  );
}

/**
 * Format bytes to human-readable size
 */
function formatBytes(bytes: number | null): string {
  if (bytes === null) return "N/A";
  if (bytes === 0) return "0 B";

  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
}
```

**Features**:
- ✅ Real-time status updates via polling hook
- ✅ Visual status indicators (badges, spinners)
- ✅ Detailed metadata display (optional)
- ✅ Retry button for failed jobs
- ✅ Formatted timestamps and file sizes
- ✅ Type-safe with generated types

---

## Field Naming Compliance Checklist

When implementing frontend code, ensure:

### ✅ **All request bodies use camelCase**:
```typescript
// ✅ CORRECT
const request: CreateTTSJobRequest = {
  segmentId: 123,        // camelCase
  scriptText: "...",      // camelCase
  voiceFiles: ["..."],    // camelCase
  numSpeakers: 2,         // camelCase
  languageCode: "en",     // camelCase
};

// ❌ WRONG (will be rejected by backend)
const request = {
  segment_id: 123,        // snake_case
  script_text: "...",      // snake_case
  voice_files: ["..."],    // snake_case
  num_speakers: 2,         // snake_case
  language_code: "en",     // snake_case
};
```

### ✅ **All response handling uses camelCase**:
```typescript
// ✅ CORRECT
const job: TTSJobResponse = await ttsJobsAPI.getJobStatus(456);
console.log(job.audioFilePath);           // camelCase
console.log(job.processingTimeSeconds);   // camelCase
console.log(job.retryCount);              // camelCase

// ❌ WRONG (TypeScript will error)
console.log(job.audio_file_path);         // snake_case - compile error
console.log(job.processing_time_seconds); // snake_case - compile error
console.log(job.retry_count);             // snake_case - compile error
```

### ✅ **All query parameters use camelCase**:
```typescript
// ✅ CORRECT
await ttsJobsAPI.listJobs({
  pageSize: 20,    // camelCase
  segmentId: 123,  // camelCase
});

// ❌ WRONG
await ttsJobsAPI.listJobs({
  page_size: 20,    // snake_case
  segment_id: 123,  // snake_case
});
```

---

## Testing Requirements

After implementing the frontend code, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to field names

### 2. Import Check
```bash
# Verify generated types are imported
rg "from '@/types/api/tts-jobs.generated'" src/ --type ts
```

**Expected**: At least 3 files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (TTS fields)
rg "\.segment_id|\.script_text|\.voice_files|\.num_speakers|\.audio_file_path|\.retry_count|\.max_retries|\.submitted_at|\.started_at|\.completed_at|\.processing_time_seconds" src/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. Integration Test
```typescript
// Test complete flow: create job → poll status → handle completion
import { ttsJobsAPI } from "@/lib/api/tts-jobs";

async function testTTSFlow() {
  // Create job
  const createResponse = await ttsJobsAPI.createJob({
    segmentId: 123,
    scriptText: "Test script text",
    voiceFiles: ["voice_test.wav"],
    numSpeakers: 1,
    languageCode: "en",
  });

  console.log(`Job created: ${createResponse.jobId}`);

  // Poll status
  let attempts = 0;
  while (attempts < 20) {
    const job = await ttsJobsAPI.getJobStatus(createResponse.jobId);
    console.log(`Status: ${job.status}`);

    if (job.status === "completed") {
      console.log(`✅ Audio ready: ${job.audioFilePath}`);
      break;
    } else if (job.status === "failed") {
      console.error(`❌ Failed: ${job.errorMessage}`);
      break;
    }

    await new Promise((resolve) => setTimeout(resolve, 5000));
    attempts++;
  }
}
```

---

## Usage Examples

### Example 1: Submit TTS Job and Monitor
```typescript
import { TTSJobMonitor } from "@/components/tts/TTSJobMonitor";
import { ttsJobsAPI } from "@/lib/api/tts-jobs";
import { useState } from "react";

function EpisodeSegmentPage({ segmentId }: { segmentId: number }) {
  const [jobId, setJobId] = useState<number | null>(null);

  const handleGenerateAudio = async () => {
    const response = await ttsJobsAPI.createJob({
      segmentId,
      scriptText: "Welcome to today's episode...",
      voiceFiles: ["voice_alex.wav", "voice_sam.wav"],
      numSpeakers: 2,
      languageCode: "en",
    });

    setJobId(response.jobId);
  };

  return (
    <div>
      <button onClick={handleGenerateAudio}>Generate Audio</button>

      {jobId && (
        <TTSJobMonitor
          jobId={jobId}
          onComplete={(path) => console.log(`Audio ready: ${path}`)}
          onError={(error) => console.error(`Error: ${error}`)}
          showDetails={true}
        />
      )}
    </div>
  );
}
```

### Example 2: List Failed Jobs and Retry
```typescript
import { ttsJobsAPI } from "@/lib/api/tts-jobs";

async function retryAllFailedJobs() {
  // Get all failed jobs
  const response = await ttsJobsAPI.listJobs({
    status: "failed",
    pageSize: 100,
  });

  console.log(`Found ${response.total} failed jobs`);

  // Retry each job
  for (const job of response.jobs) {
    if (job.retryCount < job.maxRetries) {
      try {
        await ttsJobsAPI.retryJob(job.jobId);
        console.log(`✅ Retried job ${job.jobId}`);
      } catch (error) {
        console.error(`❌ Cannot retry job ${job.jobId}: ${error}`);
      }
    } else {
      console.warn(`⚠️ Job ${job.jobId} exceeded max retries`);
    }
  }
}
```

### Example 3: Use Polling Hook Directly
```typescript
import { useTTSJobPolling } from "@/hooks/useTTSJobPolling";

function AudioGenerationStatus({ jobId }: { jobId: number }) {
  const { job, isCompleted, isFailed, retry } = useTTSJobPolling({
    jobId,
    interval: 3000, // Poll every 3 seconds
    onComplete: (job) => {
      alert(`Audio ready: ${job.audioFilePath}`);
    },
    onError: (error) => {
      alert(`Generation failed: ${error}`);
    },
  });

  if (!job) return <div>Loading...</div>;

  return (
    <div>
      <h3>Job #{job.jobId}</h3>
      <p>Status: {job.status}</p>

      {isCompleted && <p>✅ Done! Duration: {job.audioDurationSeconds}s</p>}

      {isFailed && (
        <div>
          <p>❌ Failed: {job.errorMessage}</p>
          <button onClick={retry}>Retry</button>
        </div>
      )}
    </div>
  );
}
```

---

## Critical Rules

**DO NOT**:
- ❌ Use snake_case field names anywhere
- ❌ Create manual type definitions (always use generated types)
- ❌ Hardcode API URLs (use environment variables)
- ❌ Poll indefinitely (implement max attempts or timeout)

**DO**:
- ✅ Always import types from generated file
- ✅ Use camelCase for all fields
- ✅ Handle all error cases
- ✅ Implement proper TypeScript types
- ✅ Add loading states and error messages
- ✅ Use the polling hook for automatic status updates

---

## Summary of Changes

| File | Purpose | Lines of Code |
|------|---------|---------------|
| `lib/api/tts-jobs.ts` | API client | ~170 |
| `hooks/useTTSJobPolling.ts` | Polling hook | ~130 |
| `components/tts/TTSJobMonitor.tsx` | Job monitor UI | ~200 |
| **TOTAL** | **3 new files** | **~500 lines** |

---

## Expected Outcome

After implementing these files:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ Automatic polling handles async job lifecycle
8. ✅ Users can monitor and retry TTS jobs

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/tts-jobs-api.yaml`
- **Generated Types**: `frontend/src/types/api/tts-jobs.generated.ts`
- **Frontend Status**: No existing implementation (greenfield)
- **Backend Updates**: `docs/prompts/contract-enforcement/backend/tts-backend-update.md`

---

**Agent Instructions**: Read this entire document, then create all 3 frontend files with the exact code specified above. Use the generated types from `@/types/api/tts-jobs.generated` and ensure all field names are camelCase. Implement proper error handling, loading states, and TypeScript type safety throughout.
