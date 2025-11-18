const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
// Auth endpoints are at root level, not under /api/v1
const AUTH_BASE_URL = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';

export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    message?: string
  ) {
    super(message || statusText);
    this.name = 'ApiError';
  }
}

export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  // Only auth endpoints go to root URL, all others (including /users) go to /api/v1
  const isAuthEndpoint = endpoint.startsWith('/auth');
  const baseUrl = isAuthEndpoint ? AUTH_BASE_URL : API_BASE_URL;
  const url = `${baseUrl}${endpoint}`;

  try {
    // Get token from localStorage if available
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;

    // Build headers object from options
    const customHeaders = options?.headers || {};
    const headers: Record<string, string> = {};

    // Copy custom headers
    if (customHeaders instanceof Headers) {
      customHeaders.forEach((value, key) => {
        headers[key] = value;
      });
    } else if (Array.isArray(customHeaders)) {
      customHeaders.forEach(([key, value]) => {
        headers[key] = value;
      });
    } else {
      Object.assign(headers, customHeaders);
    }

    // Only set Content-Type if not already set and body is not FormData
    // For FormData, browser needs to set Content-Type with boundary automatically
    const hasContentType = Object.keys(headers).some(key => key.toLowerCase() === 'content-type');
    const isFormData = options?.body instanceof FormData;
    if (!hasContentType && !isFormData) {
      headers['Content-Type'] = 'application/json';
    }

    // Add Authorization header if token exists
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(url, {
      ...options,
      headers,
      credentials: 'include', // Send cookies (JWT)
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));

      // Handle email verification required error (403 with email_not_verified)
      if (
        response.status === 403 &&
        typeof errorData.detail === 'object' &&
        errorData.detail?.error === 'email_not_verified'
      ) {
        // Dispatch custom event to show verification modal
        if (typeof window !== 'undefined') {
          window.dispatchEvent(
            new CustomEvent('show-verification-modal', {
              detail: {
                userEmail: errorData.detail.user_email,
              },
            })
          );
        }
      }

      // Handle FastAPI validation errors (detail is an array)
      let errorMessage = errorData.message || response.statusText;
      if (Array.isArray(errorData.detail)) {
        // Format validation errors
        errorMessage = errorData.detail
          .map((err: any) => err.msg || err.message)
          .join(', ');
      } else if (typeof errorData.detail === 'string') {
        errorMessage = errorData.detail;
      } else if (typeof errorData.detail === 'object' && errorData.detail?.message) {
        errorMessage = errorData.detail.message;
      }

      throw new ApiError(
        response.status,
        response.statusText,
        errorMessage
      );
    }

    // Handle empty responses (e.g., 204 No Content from logout endpoint)
    const contentType = response.headers.get('content-type');
    if (response.status === 204 || !contentType?.includes('application/json')) {
      return {} as T;
    }

    return response.json();
  } catch (error) {
    // Handle network errors
    if (error instanceof ApiError) {
      throw error;
    }
    // Network or fetch error
    console.error('API Client Error:', { url, error });
    throw new Error(
      `Failed to connect to server. Please check if the API is running at ${baseUrl}`
    );
  }
}
