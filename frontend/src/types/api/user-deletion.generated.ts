/**
 * User Deletion API Types
 * F092: User Profile Deletion
 *
 * TypeScript types for account deletion functionality.
 * Mirrors backend schema from backend/app/schemas/user_deletion.py
 */

// ============================================================================
// Request Types
// ============================================================================

/**
 * Request body for account deletion
 */
export interface DeleteAccountRequest {
  /** User's current password for verification */
  password: string;
  /** Optional reason for leaving */
  reason?: string;
}

// ============================================================================
// Response Types
// ============================================================================

/**
 * Response after successful account deletion
 */
export interface DeleteAccountResponse {
  /** Success status */
  success: boolean;
  /** Confirmation message */
  message: string;
  /** Timestamp when account was deleted (ISO 8601 format) */
  deletedAt: string;
}

/**
 * Error response for deletion failures
 */
export interface DeleteAccountErrorResponse {
  /** Error message */
  detail: string | DeleteAccountErrorDetail;
}

/**
 * Structured error detail
 */
export interface DeleteAccountErrorDetail {
  /** Error code (e.g., 'active_subscription', 'invalid_password') */
  error: string;
  /** Human-readable message */
  message: string;
  /** Subscription end date if blocked by subscription */
  subscription_end_date?: string;
}

// ============================================================================
// State Types
// ============================================================================

/**
 * Deletion eligibility status for UI display
 */
export interface DeletionEligibility {
  /** Whether user can delete their account */
  canDelete: boolean;
  /** Reason if deletion is blocked */
  blockedReason?: 'active_subscription' | 'admin_user' | 'pending_operations';
  /** Additional context for the block */
  blockedMessage?: string;
  /** Date when subscription ends (if blocked by subscription) */
  subscriptionEndDate?: string;
}

// ============================================================================
// Form State Types
// ============================================================================

/**
 * State for the deletion confirmation form
 */
export interface DeleteAccountFormState {
  /** Current password input */
  password: string;
  /** Confirmation text input ("DELETE MY ACCOUNT") */
  confirmText: string;
  /** Optional reason for leaving */
  reason: string;
  /** Form submission error */
  error: string | null;
  /** Password validation error */
  passwordError: string | null;
  /** Confirmation text validation error */
  confirmError: string | null;
}

/**
 * Validation result for deletion form
 */
export interface DeleteAccountValidation {
  /** Overall form validity */
  isValid: boolean;
  /** Password field errors */
  passwordErrors: string[];
  /** Confirmation text errors */
  confirmErrors: string[];
}
