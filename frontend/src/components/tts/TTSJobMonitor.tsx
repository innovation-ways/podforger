"use client";

import { useTTSJobPolling } from "@/src/hooks/useTTSJobPolling";
import type { TTSJobResponse } from "@/src/lib/api/tts-jobs";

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
function formatBytes(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined) return "N/A";
  if (bytes === 0) return "0 B";

  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
}
