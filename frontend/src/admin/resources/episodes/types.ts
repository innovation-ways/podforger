/**
 * TypeScript types for Episodes CRUD.
 *
 * Matches backend Pydantic schemas for type safety.
 * All types use camelCase per frontend conventions.
 */

/**
 * Episode Status enum - matches backend EpisodeStatus
 */
export enum EpisodeStatus {
  PENDING = "pending",
  GENERATING_CONTENT = "generating_content",
  GENERATING_TOPICS = "generating_topics",
  WRITING_SCRIPT = "writing_script",
  GENERATING_AUDIO = "generating_audio",
  PROCESSING_AUDIO = "processing_audio",
  CONCATENATING_AUDIO = "concatenating_audio",
  COMPLETED = "completed",
  FAILED = "failed",
  CANCELLED = "cancelled",
  ARCHIVED = "archived",
}

/**
 * Episode resource from API
 */
export interface Episode {
  id: number;
  podcastId: number;
  episodeNumber: number;
  title?: string;
  description?: string;
  status: EpisodeStatus;
  audioFilePath?: string;
  durationSeconds?: number;
  fileSizeBytes?: number;
  createdAt: string; // ISO 8601 timestamp
  updatedAt: string; // ISO 8601 timestamp
}

/**
 * Request payload for creating new episode
 */
export interface EpisodeCreateRequest {
  podcastId: number;
  episodeNumber?: number; // Auto-assigned if not provided
  title?: string;
  status?: EpisodeStatus; // Defaults to pending
}

/**
 * Request payload for updating episode
 */
export interface EpisodeUpdateRequest {
  title?: string;
  description?: string;
  status?: EpisodeStatus; // Use state transition endpoint for workflow
}

/**
 * Request payload for manual state transition
 */
export interface StateTransitionRequest {
  newState: EpisodeStatus;
  reason?: string;
}

/**
 * Request payload for bulk state update
 */
export interface BulkStateUpdateRequest {
  episodeIds: number[];
  newState: EpisodeStatus;
  reason?: string;
}

/**
 * Request payload for bulk delete
 */
export interface BulkDeleteRequest {
  episodeIds: number[];
}

/**
 * Response from state transition endpoint
 */
export interface StateTransitionResponse {
  episode: Episode;
  previousState: EpisodeStatus;
  transitionReason?: string;
}

/**
 * Response from bulk operations
 */
export interface BulkOperationResponse {
  success: boolean;
  affectedCount: number;
  episodeIds: number[];
}

/**
 * List response with pagination
 */
export interface EpisodeListResponse {
  data: Episode[];
  total: number;
  page: number;
  pageSize: number;
}

/**
 * Filters for episode list
 */
export interface EpisodeFilters {
  podcastId?: number;
  status?: EpisodeStatus;
}

/**
 * Props for EpisodeStatusBadge component
 */
export interface EpisodeStatusBadgeProps {
  status: EpisodeStatus;
}

/**
 * Props for StateTransitionDialog component
 */
export interface StateTransitionDialogProps {
  episode: Episode;
  open: boolean;
  onClose: () => void;
  onTransition: (newState: EpisodeStatus, reason?: string) => Promise<void>;
}

/**
 * Props for RetryButton component
 */
export interface RetryButtonProps {
  episode: Episode;
  onRetry: () => Promise<void>;
  disabled?: boolean;
}

/**
 * Props for BulkActionButtons component
 */
export interface BulkActionButtonsProps {
  selectedIds: number[];
  onBulkDelete: (ids: number[]) => Promise<void>;
  onBulkStateUpdate: (ids: number[], newState: EpisodeStatus, reason?: string) => Promise<void>;
}

/**
 * Status badge color mapping
 */
export const STATUS_COLORS: Record<EpisodeStatus, string> = {
  [EpisodeStatus.PENDING]: "default",
  [EpisodeStatus.GENERATING_CONTENT]: "processing",
  [EpisodeStatus.GENERATING_TOPICS]: "processing",
  [EpisodeStatus.WRITING_SCRIPT]: "processing",
  [EpisodeStatus.GENERATING_AUDIO]: "processing",
  [EpisodeStatus.PROCESSING_AUDIO]: "processing",
  [EpisodeStatus.CONCATENATING_AUDIO]: "processing",
  [EpisodeStatus.COMPLETED]: "success",
  [EpisodeStatus.FAILED]: "error",
  [EpisodeStatus.CANCELLED]: "warning",
  [EpisodeStatus.ARCHIVED]: "default",
};

/**
 * User-friendly status labels
 */
export const STATUS_LABELS: Record<EpisodeStatus, string> = {
  [EpisodeStatus.PENDING]: "Pending",
  [EpisodeStatus.GENERATING_CONTENT]: "Generating Content",
  [EpisodeStatus.GENERATING_TOPICS]: "Generating Topics",
  [EpisodeStatus.WRITING_SCRIPT]: "Writing Script",
  [EpisodeStatus.GENERATING_AUDIO]: "Generating Audio",
  [EpisodeStatus.PROCESSING_AUDIO]: "Processing Audio",
  [EpisodeStatus.CONCATENATING_AUDIO]: "Concatenating Audio",
  [EpisodeStatus.COMPLETED]: "Completed",
  [EpisodeStatus.FAILED]: "Failed",
  [EpisodeStatus.CANCELLED]: "Cancelled",
  [EpisodeStatus.ARCHIVED]: "Archived",
};

/**
 * Valid next states for state machine transitions
 */
export const VALID_TRANSITIONS: Record<EpisodeStatus, EpisodeStatus[]> = {
  [EpisodeStatus.PENDING]: [
    EpisodeStatus.GENERATING_CONTENT,
    EpisodeStatus.GENERATING_TOPICS,
    EpisodeStatus.WRITING_SCRIPT,
    EpisodeStatus.GENERATING_AUDIO,
    EpisodeStatus.PROCESSING_AUDIO,
    EpisodeStatus.CONCATENATING_AUDIO,
    EpisodeStatus.COMPLETED,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.GENERATING_CONTENT]: [
    EpisodeStatus.GENERATING_TOPICS,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.GENERATING_TOPICS]: [
    EpisodeStatus.WRITING_SCRIPT,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.WRITING_SCRIPT]: [
    EpisodeStatus.GENERATING_AUDIO,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.GENERATING_AUDIO]: [
    EpisodeStatus.PROCESSING_AUDIO,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.PROCESSING_AUDIO]: [
    EpisodeStatus.CONCATENATING_AUDIO,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.CONCATENATING_AUDIO]: [
    EpisodeStatus.COMPLETED,
    EpisodeStatus.FAILED,
    EpisodeStatus.CANCELLED,
  ],
  [EpisodeStatus.COMPLETED]: [EpisodeStatus.ARCHIVED],
  [EpisodeStatus.FAILED]: [EpisodeStatus.PENDING], // Via retry
  [EpisodeStatus.CANCELLED]: [], // Terminal
  [EpisodeStatus.ARCHIVED]: [], // Terminal
};

/**
 * States that are safe for bulk operations
 */
export const BULK_SAFE_STATES: EpisodeStatus[] = [
  EpisodeStatus.CANCELLED,
  EpisodeStatus.ARCHIVED,
  EpisodeStatus.PENDING,
  EpisodeStatus.FAILED,
];

/**
 * Check if episode status is terminal (no further transitions)
 */
export function isTerminalStatus(status: EpisodeStatus): boolean {
  return status === EpisodeStatus.CANCELLED || status === EpisodeStatus.ARCHIVED;
}

/**
 * Check if episode can be retried
 */
export function isRetryable(status: EpisodeStatus): boolean {
  return status === EpisodeStatus.FAILED;
}

/**
 * Get valid next states for current status
 */
export function getNextStates(status: EpisodeStatus): EpisodeStatus[] {
  return VALID_TRANSITIONS[status] || [];
}

/**
 * Validate state transition
 */
export function canTransition(fromStatus: EpisodeStatus, toStatus: EpisodeStatus): boolean {
  const validNext = VALID_TRANSITIONS[fromStatus] || [];
  return validNext.includes(toStatus);
}

/**
 * Format file size to human-readable string
 */
export function formatFileSize(bytes?: number): string {
  if (!bytes) return "N/A";

  const units = ["B", "KB", "MB", "GB"];
  let size = bytes;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex++;
  }

  return `${size.toFixed(2)} ${units[unitIndex]}`;
}

/**
 * Format duration to MM:SS format
 */
export function formatDuration(seconds?: number): string {
  if (!seconds) return "N/A";

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;

  return `${minutes}:${remainingSeconds.toString().padStart(2, "0")}`;
}
