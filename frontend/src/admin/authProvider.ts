/**
 * React-Admin Auth Provider
 *
 * F071: NextAuth.js Migration Cleanup
 * Uses NextAuth session for authentication - NO Bearer tokens.
 * Session validated server-side by API proxy.
 */

import { AuthProvider } from 'react-admin';

/**
 * Helper function to get NextAuth session via API endpoint
 */
async function getNextAuthSession(): Promise<{
  user?: { role?: string; isSuperuser?: boolean };
} | null> {
  try {
    const response = await fetch('/api/auth/session');
    if (response.ok) {
      const session = await response.json();
      if (session && session.user) {
        return session;
      }
    }
    return null;
  } catch {
    return null;
  }
}

export const authProvider: AuthProvider = {
  /**
   * Called when user attempts to log in.
   * Redirects to NextAuth sign-in page.
   */
  login: async () => {
    window.location.href = '/auth/signin?callbackUrl=/admin';
    return Promise.resolve();
  },

  /**
   * Called when user clicks logout.
   */
  logout: async () => {
    window.location.href = '/api/auth/signout?callbackUrl=/';
    return Promise.resolve();
  },

  /**
   * Called when API returns 401 or 403.
   */
  checkError: async ({ status }: { status: number }) => {
    if (status === 401 || status === 403) {
      return Promise.reject();
    }
    return Promise.resolve();
  },

  /**
   * Called when user navigates to protected page.
   * Validates session and checks admin role.
   */
  checkAuth: async () => {
    const session = await getNextAuthSession();

    if (!session?.user) {
      return Promise.reject();
    }

    // Check admin role from session
    const userRole = session.user.role as string;
    const isSuperuser = session.user.isSuperuser;

    if (userRole !== 'admin' && userRole !== 'superadmin' && !isSuperuser) {
      return Promise.reject({ message: 'Admin access required' });
    }

    return Promise.resolve();
  },

  /**
   * Called to get user identity.
   */
  getIdentity: async () => {
    const session = await getNextAuthSession();

    if (!session?.user) {
      return Promise.reject();
    }

    return Promise.resolve({
      id: (session.user as any).id || 'unknown',
      fullName: (session.user as any).email || 'Admin User',
      avatar: undefined,
    });
  },

  /**
   * Called to get user permissions.
   */
  getPermissions: async () => {
    const session = await getNextAuthSession();

    if (!session?.user) {
      return Promise.reject();
    }

    return Promise.resolve(session.user.role);
  },
};
