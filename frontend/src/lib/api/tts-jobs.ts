/**
 * TTS Jobs API Client
 * Auto-generated types from api-contracts/v1/tts-jobs-api.yaml
 * All field names are camelCase (matching contract)
 */

import type { components } from "@/src/types/api/tts-jobs.generated";

// Type aliases for better readability
export type CreateTTSJobRequest = components["schemas"]["CreateTTSJobRequest"];
export type CreateTTSJobResponse =
  components["schemas"]["CreateTTSJobResponse"];
export type TTSJobResponse = components["schemas"]["TTSJobResponse"];
export type RetryJobResponse = components["schemas"]["RetryJobResponse"];
export type ListTTSJobsResponse = components["schemas"]["ListTTSJobsResponse"];
export type ErrorResponse = components["schemas"]["ErrorResponse"];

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
