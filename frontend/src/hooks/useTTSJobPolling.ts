/**
 * React hook for polling TTS job status
 * Polls every 5 seconds until job is completed or failed
 */

import { useState, useEffect, useCallback } from "react";
import { ttsJobsAPI } from "@/src/lib/api/tts-jobs";
import type { TTSJobResponse } from "@/src/lib/api/tts-jobs";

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
