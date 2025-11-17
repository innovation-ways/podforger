# TTS Jobs API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/tts-jobs-api.yaml`
**Frontend Scanned**: `frontend/src/`
**Contract Standard**: camelCase field naming

---

## Summary

- **Total Endpoints in Contract**: 4
- **Frontend API Calls Found**: 0
- **CRITICAL Issues (Field Name Mismatches)**: 0
- **HIGH Issues (Missing Fields)**: 0
- **MEDIUM Issues**: 0
- **Compliance Status**: ✅ N/A (No frontend implementation yet)

---

## Finding: No Frontend Implementation

**Status**: ✅ **GOOD NEWS** - No compliance issues detected

After scanning the entire frontend codebase, **no frontend code was found that calls the TTS Jobs API**. This means:

✅ **Zero technical debt** - No existing mismatches to fix
✅ **Clean slate** - Frontend can be built correctly from the start
✅ **Contract-first ready** - Can implement frontend using generated types

---

## Search Results

### Search #1: API Call Patterns
```bash
# Searched for: /jobs, tts-job, tts_job (case-insensitive)
# Location: /home/user/podforger/frontend
# Result: No files found
```

**Interpretation**: No frontend components, services, or API client code exist for TTS Jobs.

---

## Next Steps for Frontend Development

When frontend implementation begins, follow these steps to ensure compliance:

### 1. Generate TypeScript Types from Contract

```bash
# Install type generator (if not already installed)
npm install --save-dev openapi-typescript

# Generate types from contract
npx openapi-typescript api-contracts/v1/tts-jobs-api.yaml \
  --output frontend/src/types/tts-jobs-api.generated.ts
```

**Expected Output** (`frontend/src/types/tts-jobs-api.generated.ts`):
```typescript
/**
 * Auto-generated from api-contracts/v1/tts-jobs-api.yaml
 * DO NOT EDIT MANUALLY
 */

export interface CreateTTSJobRequest {
  segmentId: number;
  scriptText: string;
  voiceFiles: string[];
  numSpeakers: number;
  languageCode?: string;
}

export interface CreateTTSJobResponse {
  jobId: number;
  status: "pending";
  message: string;
}

export interface TTSJobResponse {
  jobId: number;
  segmentId: number;
  status: "pending" | "processing" | "completed" | "failed";
  audioFilePath: string | null;
  audioDurationSeconds: number | null;
  audioFileSizeBytes: number | null;
  errorMessage: string | null;
  retryCount: number;
  maxRetries: number;
  submittedAt: string;
  startedAt: string | null;
  completedAt: string | null;
  processingTimeSeconds: number | null;
}

export interface RetryJobResponse {
  jobId: number;
  status: "pending";
  message: string;
}

export interface ListTTSJobsResponse {
  jobs: TTSJobResponse[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface ErrorResponse {
  detail: string;
}
```

---

### 2. Create Type-Safe API Client

**File**: `frontend/src/lib/api/tts-jobs.ts`

```typescript
import {
  CreateTTSJobRequest,
  CreateTTSJobResponse,
  TTSJobResponse,
  ListTTSJobsResponse,
  RetryJobResponse,
  ErrorResponse,
} from "@/types/tts-jobs-api.generated";

const TTS_API_BASE = process.env.NEXT_PUBLIC_TTS_API_URL || "http://localhost:8001";

/**
 * TTS Jobs API Client
 * All types are auto-generated from OpenAPI contract
 */
export class TTSJobsAPIClient {
  /**
   * Submit TTS job (async, returns jobId immediately)
   */
  async createJob(request: CreateTTSJobRequest): Promise<CreateTTSJobResponse> {
    const response = await fetch(`${TTS_API_BASE}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request), // ✅ TypeScript validates camelCase fields
    });

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      throw new Error(error.detail);
    }

    return response.json();
  }

  /**
   * Poll job status (use for completion checking)
   */
  async getJobStatus(jobId: number): Promise<TTSJobResponse> {
    const response = await fetch(`${TTS_API_BASE}/jobs/${jobId}`);

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      throw new Error(error.detail);
    }

    return response.json();
  }

  /**
   * List jobs with optional filtering
   */
  async listJobs(params?: {
    status?: "pending" | "processing" | "completed" | "failed";
    segmentId?: number;
    page?: number;
    pageSize?: number;
  }): Promise<ListTTSJobsResponse> {
    const queryParams = new URLSearchParams();
    if (params?.status) queryParams.append("status", params.status);
    if (params?.segmentId) queryParams.append("segmentId", params.segmentId.toString());
    if (params?.page) queryParams.append("page", params.page.toString());
    if (params?.pageSize) queryParams.append("pageSize", params.pageSize.toString());

    const url = `${TTS_API_BASE}/jobs?${queryParams.toString()}`;
    const response = await fetch(url);

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      throw new Error(error.detail);
    }

    return response.json();
  }

  /**
   * Retry failed job
   */
  async retryJob(jobId: number): Promise<RetryJobResponse> {
    const response = await fetch(`${TTS_API_BASE}/jobs/${jobId}/retry`, {
      method: "POST",
    });

    if (!response.ok) {
      const error: ErrorResponse = await response.json();
      throw new Error(error.detail);
    }

    return response.json();
  }
}

export const ttsJobsAPI = new TTSJobsAPIClient();
```

---

### 3. Example React Component with Type Safety

**File**: `frontend/src/components/tts/TTSJobMonitor.tsx`

```typescript
"use client";

import { useState, useEffect } from "react";
import { ttsJobsAPI } from "@/lib/api/tts-jobs";
import { TTSJobResponse } from "@/types/tts-jobs-api.generated";

interface Props {
  jobId: number;
  onComplete: (audioPath: string) => void;
  onError: (error: string) => void;
}

export function TTSJobMonitor({ jobId, onComplete, onError }: Props) {
  const [job, setJob] = useState<TTSJobResponse | null>(null);
  const [polling, setPolling] = useState(true);

  useEffect(() => {
    if (!polling) return;

    const pollStatus = async () => {
      try {
        const status = await ttsJobsAPI.getJobStatus(jobId);
        setJob(status);

        // Stop polling when completed or failed
        if (status.status === "completed") {
          setPolling(false);
          if (status.audioFilePath) {
            onComplete(status.audioFilePath); // ✅ Type-safe access
          }
        } else if (status.status === "failed") {
          setPolling(false);
          onError(status.errorMessage || "TTS generation failed"); // ✅ Type-safe access
        }
      } catch (error) {
        setPolling(false);
        onError(error instanceof Error ? error.message : "Unknown error");
      }
    };

    // Poll every 5 seconds
    const interval = setInterval(pollStatus, 5000);
    pollStatus(); // Initial poll

    return () => clearInterval(interval);
  }, [jobId, polling, onComplete, onError]);

  if (!job) {
    return <div>Loading job status...</div>;
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="font-medium">Job #{job.jobId}</span>
        <span className={`badge ${getStatusColor(job.status)}`}>
          {job.status}
        </span>
      </div>

      {job.status === "processing" && job.startedAt && (
        <div className="text-sm text-gray-600">
          Processing for {calculateDuration(job.startedAt)} seconds...
        </div>
      )}

      {job.status === "completed" && (
        <div className="text-sm text-green-600">
          ✅ Completed in {job.processingTimeSeconds?.toFixed(1)}s
          <br />
          Duration: {job.audioDurationSeconds?.toFixed(1)}s
          <br />
          Size: {formatBytes(job.audioFileSizeBytes)}
        </div>
      )}

      {job.status === "failed" && (
        <div className="text-sm text-red-600">
          ❌ {job.errorMessage}
          <br />
          Retry {job.retryCount} / {job.maxRetries}
        </div>
      )}
    </div>
  );
}

function getStatusColor(status: string): string {
  switch (status) {
    case "pending": return "bg-gray-200";
    case "processing": return "bg-blue-200";
    case "completed": return "bg-green-200";
    case "failed": return "bg-red-200";
    default: return "bg-gray-200";
  }
}

function calculateDuration(startedAt: string): number {
  return Math.floor((Date.now() - new Date(startedAt).getTime()) / 1000);
}

function formatBytes(bytes: number | null): string {
  if (bytes === null) return "N/A";
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}
```

---

### 4. Field Naming Compliance Checklist

When implementing frontend code, ensure:

✅ **All request bodies use camelCase**:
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

✅ **All response handling uses camelCase**:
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

✅ **All query parameters use camelCase**:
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

## Backend Compatibility

The backend needs to be updated to **accept camelCase from frontend** while using snake_case internally. See:

- **Backend Adaptation Plan**: `docs/reports/contract-extraction/tts-jobs-backend-updates.md`

Backend will use Pydantic `Field(alias="camelCase")` to accept camelCase from frontend and map to snake_case database columns.

---

## Benefits of Contract-First Approach

Since no frontend code exists yet, the TTS Jobs API can be implemented **correctly from day one**:

✅ **Type Safety**: Auto-generated TypeScript types prevent field name errors
✅ **No Refactoring**: No existing code to fix
✅ **Single Source of Truth**: Contract defines both frontend and backend
✅ **No Mismatches**: camelCase standard enforced from the start
✅ **Fast Development**: Copy-paste examples from this report

---

## Validation Checklist

Before deploying frontend code:

- [ ] TypeScript types generated from contract
- [ ] API client uses generated types
- [ ] All request bodies use camelCase
- [ ] All response handling uses camelCase
- [ ] Query parameters use camelCase
- [ ] TypeScript compilation passes with no errors
- [ ] Backend updated to accept camelCase (see backend updates plan)
- [ ] Integration test verifies frontend-backend compatibility

---

## Contract Reference

**OpenAPI Contract**: `api-contracts/v1/tts-jobs-api.yaml`
**Validation Status**: ✅ PASSED (`openapi-spec-validator`)
**Field Naming Standard**: camelCase (all fields)
**Backend Compatibility**: Requires Pydantic alias updates (see backend updates plan)

---

## Conclusion

**Status**: ✅ **READY FOR FRONTEND IMPLEMENTATION**

The TTS Jobs API contract has been extracted with camelCase field naming. Since no frontend implementation exists yet:

1. ✅ **Zero compliance issues** - No existing code to fix
2. ✅ **Contract validated** - OpenAPI spec is valid
3. ✅ **Types ready** - Can generate TypeScript types immediately
4. ✅ **Examples provided** - Copy-paste ready code samples
5. ⚠️ **Backend update required** - Pydantic models need alias support (see next section)

**Next Step**: Update backend Pydantic models to accept camelCase (see `tts-jobs-backend-updates.md`)

---

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Contract Version**: v1
