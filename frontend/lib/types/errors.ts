/**
 * Error types for API communication
 *
 * Provides structured error handling for all API interactions
 */

/**
 * HTTP status codes we handle
 */
export type HttpStatusCode =
  | 400  // Bad Request
  | 401  // Unauthorized
  | 403  // Forbidden
  | 404  // Not Found
  | 409  // Conflict
  | 413  // Payload Too Large
  | 422  // Unprocessable Entity
  | 500  // Internal Server Error
  | 503; // Service Unavailable

/**
 * Validation error detail from backend (422 responses)
 */
export interface ValidationErrorDetail {
  loc: (string | number)[];                // Field path (e.g., ["body", "title"])
  msg: string;                             // Error message
  type: string;                            // Error type (e.g., "value_error.missing")
}

/**
 * API error response structure from backend
 */
export interface ApiErrorResponse {
  detail: string | ValidationErrorDetail[];
  statusCode: HttpStatusCode;
  timestamp?: string;
}

/**
 * Client-side API error class
 *
 * Wraps backend error responses with helpful utility methods
 */
export class ApiError extends Error {
  constructor(
    public statusCode: HttpStatusCode,
    public detail: string | ValidationErrorDetail[],
    public timestamp?: string
  ) {
    super(typeof detail === 'string' ? detail : 'Validation error');
    this.name = 'ApiError';
  }

  /**
   * Check if error is validation error (422)
   */
  isValidationError(): this is ApiError & { detail: ValidationErrorDetail[] } {
    return this.statusCode === 422 && Array.isArray(this.detail);
  }

  /**
   * Check if error is authentication error (401)
   */
  isAuthError(): boolean {
    return this.statusCode === 401;
  }

  /**
   * Check if error is authorization error (403)
   */
  isForbiddenError(): boolean {
    return this.statusCode === 403;
  }

  /**
   * Check if error is not found error (404)
   */
  isNotFoundError(): boolean {
    return this.statusCode === 404;
  }

  /**
   * Check if error is server error (500, 503)
   */
  isServerError(): boolean {
    return this.statusCode >= 500;
  }

  /**
   * Get user-friendly error message
   */
  getUserMessage(): string {
    if (typeof this.detail === 'string') {
      return this.detail;
    }

    // Format validation errors for users
    const errors = this.detail.map(err => {
      const field = err.loc[err.loc.length - 1];
      return `${field}: ${err.msg}`;
    });
    return errors.join(', ');
  }

  /**
   * Get field-specific errors from validation error
   */
  getFieldErrors(): Record<string, string[]> | null {
    if (!this.isValidationError()) {
      return null;
    }

    const fieldErrors: Record<string, string[]> = {};

    this.detail.forEach(detail => {
      const field = detail.loc[detail.loc.length - 1].toString();
      if (!fieldErrors[field]) {
        fieldErrors[field] = [];
      }
      fieldErrors[field].push(detail.msg);
    });

    return fieldErrors;
  }
}

/**
 * Network error (no response from server)
 */
export class NetworkError extends Error {
  constructor(message: string, public originalError?: unknown) {
    super(message);
    this.name = 'NetworkError';
  }
}

/**
 * Check if error is specific status code
 */
export function isStatusCode(error: unknown, statusCode: HttpStatusCode): boolean {
  return error instanceof ApiError && error.statusCode === statusCode;
}

/**
 * Get user-friendly error message from any error
 */
export function getUserErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.getUserMessage();
  }

  if (error instanceof NetworkError) {
    return 'Network error. Please check your connection and try again.';
  }

  if (error instanceof Error) {
    return error.message;
  }

  return 'An unexpected error occurred. Please try again.';
}

/**
 * Extract field errors from validation error
 */
export function getFieldErrors(error: unknown): Record<string, string[]> | null {
  if (!(error instanceof ApiError) || !error.isValidationError()) {
    return null;
  }

  return error.getFieldErrors();
}

/**
 * Log error for monitoring/debugging
 */
export function logError(error: unknown, context?: string): void {
  const timestamp = new Date().toISOString();
  const contextStr = context ? `[${context}]` : '';

  if (error instanceof ApiError) {
    console.error(
      `${timestamp} ${contextStr} API Error ${error.statusCode}:`,
      error.detail
    );
  } else if (error instanceof NetworkError) {
    console.error(
      `${timestamp} ${contextStr} Network Error:`,
      error.message,
      error.originalError
    );
  } else {
    console.error(`${timestamp} ${contextStr} Unknown Error:`, error);
  }

  // In production, send to error tracking service (e.g., Sentry)
  if (typeof window !== 'undefined' && process.env.NODE_ENV === 'production') {
    // TODO: Integrate with error tracking service
  }
}
