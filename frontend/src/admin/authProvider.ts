/**
 * React-Admin Auth Provider
 *
 * F070: NextAuth.js Migration
 * Uses NextAuth session with FastAPI access token for authentication.
 *
 * Note: The admin panel integrates with NextAuth.js session.
 * Admin login redirects to the main NextAuth sign-in page.
 * API calls use Bearer token from session.accessToken.
 */

import { AuthProvider } from 'react-admin';
import type { components } from '@/src/types/api/auth.generated';

type UserResponse = components['schemas']['UserResponse'];

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// Store user data in memory (session-scoped, not persisted)
let currentUser: UserResponse | null = null;

/**
 * Helper function to get NextAuth session via API endpoint
 * Note: We fetch directly from /api/auth/session instead of using getSession()
 * because the Admin app is not wrapped with SessionProvider
 */
async function getNextAuthSession(): Promise<{ accessToken?: string; user?: { role?: string } } | null> {
  try {
    const response = await fetch('/api/auth/session');
    if (response.ok) {
      const session = await response.json();
      // Check if session has user data (empty session returns {})
      if (session && session.user) {
        return session;
      }
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Helper function to get authorization headers from NextAuth session
 */
async function getAuthHeaders(): Promise<HeadersInit> {
  const session = await getNextAuthSession();
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
  };
  if (session?.accessToken) {
    headers['Authorization'] = `Bearer ${session.accessToken}`;
  }
  return headers;
}

export const authProvider: AuthProvider = {
  /**
   * Called when user attempts to log in
   * Admin login now redirects to NextAuth sign-in page
   */
  login: async () => {
    // Redirect to NextAuth sign-in page
    // After successful login, user will be redirected back
    window.location.href = '/auth/signin?callbackUrl=/admin';
    return Promise.resolve();
  },

  /**
   * Called when user clicks logout
   * Calls NextAuth signOut endpoint
   */
  logout: async () => {
    currentUser = null;
    // Redirect to NextAuth sign-out
    window.location.href = '/api/auth/signout?callbackUrl=/';
    return Promise.resolve();
  },

  /**
   * Called when API returns 401 or 403
   */
  checkError: async ({ status }: { status: number }) => {
    if (status === 401 || status === 403) {
      currentUser = null;
      return Promise.reject();
    }
    return Promise.resolve();
  },

  /**
   * Called when user navigates to protected page
   * Verifies NextAuth session and checks admin role
   */
  checkAuth: async () => {
    try {
      // First check if NextAuth session exists
      const session = await getNextAuthSession();
      if (!session?.accessToken) {
        currentUser = null;
        return Promise.reject();
      }

      // Verify session by calling the API with Bearer token
      const headers = await getAuthHeaders();
      const response = await fetch(`${apiUrl}/users/me`, {
        method: 'GET',
        credentials: 'include',
        headers,
      });

      if (!response.ok) {
        currentUser = null;
        return Promise.reject();
      }

      const user: UserResponse = await response.json();

      // Check if user has admin role or is superuser
      // Cast role to string to handle backend roles that may not be in generated types
      const userRole = user.role as string;
      if (userRole !== 'admin' && userRole !== 'superadmin' && !user.isSuperuser) {
        currentUser = null;
        return Promise.reject({ message: 'Access denied. Admin privileges required.' });
      }

      // Store user in memory
      currentUser = user;
      return Promise.resolve();
    } catch (error) {
      currentUser = null;
      return Promise.reject();
    }
  },

  /**
   * Called to get user identity
   */
  getIdentity: async () => {
    if (currentUser) {
      return Promise.resolve({
        id: currentUser.id,
        fullName: currentUser.firstName && currentUser.lastName
          ? `${currentUser.firstName} ${currentUser.lastName}`
          : currentUser.email,
        avatar: undefined,
      });
    }

    // Try to fetch user if not in memory
    try {
      const headers = await getAuthHeaders();
      const response = await fetch(`${apiUrl}/users/me`, {
        method: 'GET',
        credentials: 'include',
        headers,
      });

      if (response.ok) {
        const user: UserResponse = await response.json();
        currentUser = user;
        return Promise.resolve({
          id: user.id,
          fullName: user.firstName && user.lastName
            ? `${user.firstName} ${user.lastName}`
            : user.email,
          avatar: undefined,
        });
      }
    } catch {
      // Ignore errors
    }

    return Promise.reject();
  },

  /**
   * Called to get user permissions
   */
  getPermissions: async () => {
    if (currentUser) {
      return Promise.resolve(currentUser.role);
    }

    // Try to fetch user if not in memory
    try {
      const headers = await getAuthHeaders();
      const response = await fetch(`${apiUrl}/users/me`, {
        method: 'GET',
        credentials: 'include',
        headers,
      });

      if (response.ok) {
        const user: UserResponse = await response.json();
        currentUser = user;
        return Promise.resolve(user.role);
      }
    } catch {
      // Ignore errors
    }

    return Promise.reject();
  },
};
