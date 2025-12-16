/**
 * Authentication Hook
 *
 * F070: NextAuth.js Migration
 *
 * This hook provides authentication state and methods using NextAuth.js.
 * All authentication is handled via httpOnly session cookies - NO localStorage usage.
 *
 * Security: JWT tokens are stored in httpOnly cookies, eliminating XSS token theft.
 */

'use client';

import {
  useSession,
  signIn as nextAuthSignIn,
  signOut as nextAuthSignOut,
  getSession,
} from 'next-auth/react';
import { useRouter } from 'next/navigation';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { AUTH_ENDPOINTS, USER_ENDPOINTS } from '@/lib/api/endpoints';
import type {
  ConfirmResetPasswordRequest,
  RegisterRequest,
  ResetPasswordRequest,
  User,
  UserUpdateRequest,
} from '@/lib/api/types';

/**
 * User type from NextAuth session
 */
export interface AuthUser {
  id: string;
  email: string;
  name?: string | null;
  firstName?: string | null;
  lastName?: string | null;
  tier: string;
  isVerified: boolean;
  isActive?: boolean;
  isSuperuser?: boolean;
  role: string;
}

/**
 * Sign-in result type
 */
export interface SignInResult {
  ok: boolean;
  error?: string;
}

/**
 * Main authentication hook
 *
 * Provides:
 * - Current user state from session
 * - Authentication status
 * - Loading state
 * - Sign in/out methods
 *
 * @returns Authentication state and methods
 */
export function useAuth() {
  const { data: session, status } = useSession();
  const router = useRouter();

  /**
   * Sign in with email and password
   *
   * @param email - User's email address
   * @param password - User's password
   * @returns Result indicating success or failure
   */
  const signIn = async (
    email: string,
    password: string
  ): Promise<SignInResult> => {
    const result = await nextAuthSignIn('credentials', {
      email,
      password,
      redirect: false,
    });

    if (result?.error) {
      return { ok: false, error: result.error };
    }

    if (result?.ok) {
      router.push('/dashboard');
      return { ok: true };
    }

    return { ok: false, error: 'Unknown error occurred' };
  };

  /**
   * Sign in with Google OAuth
   * Redirects to Google login page
   */
  const signInWithGoogle = async (): Promise<void> => {
    await nextAuthSignIn('google', {
      callbackUrl: '/dashboard',
    });
  };

  /**
   * Sign out the current user
   * Clears session cookie and redirects to login
   */
  const signOut = async (): Promise<void> => {
    await nextAuthSignOut({
      redirect: false,
    });
    router.push('/auth/signin');
  };

  return {
    user: session?.user as AuthUser | undefined,
    isAuthenticated: !!session?.user,
    isLoading: status === 'loading',
    signIn,
    signInWithGoogle,
    signOut,
  };
}

/**
 * Register mutation hook
 *
 * Creates a new user account and automatically signs them in.
 */
export function useRegister() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: RegisterRequest) => {
      // Step 1: Register the user via API
      const user = await apiClient<User>(AUTH_ENDPOINTS.REGISTER, {
        method: 'POST',
        body: JSON.stringify(data),
      });

      // Step 2: Sign in via NextAuth to create session cookie
      const result = await nextAuthSignIn('credentials', {
        email: data.email,
        password: data.password,
        redirect: false,
      });

      if (result?.error) {
        throw new Error('Registration succeeded but login failed');
      }

      // Step 3: Wait for session to be fully established (F071 FIX)
      // This matches the signin page behavior
      console.log('[Register] Login successful, waiting for session...');
      const session = await getSession();
      console.log('[Register] Session confirmed:', session?.user?.email);

      // Small delay to ensure cookie is propagated
      await new Promise(resolve => setTimeout(resolve, 500));

      return user;
    },
    onSuccess: () => {
      // Clear any cached queries
      queryClient.invalidateQueries({ queryKey: ['user', 'preferences'] });
      queryClient.invalidateQueries({ queryKey: ['user', 'profile'] });

      // F071 FIX: Use full page navigation to ensure middleware sees the session cookie
      // This matches the signin page behavior - router.push doesn't work reliably
      console.log('[Register] Performing full page navigation to: /dashboard');
      window.location.href = '/dashboard';
    },
  });
}

/**
 * Login mutation hook
 *
 * Signs in a user with email and password using NextAuth.
 */
export function useLogin() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: { email: string; password: string }) => {
      const result = await nextAuthSignIn('credentials', {
        email: data.email,
        password: data.password,
        redirect: false,
      });

      if (result?.error) {
        throw new Error(result.error === 'CredentialsSignin'
          ? 'Invalid email or password'
          : result.error);
      }

      return result;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['user', 'preferences'] });
      queryClient.invalidateQueries({ queryKey: ['user', 'profile'] });
      router.push('/dashboard');
    },
  });
}

/**
 * Logout mutation hook
 *
 * Signs out the current user and clears all cached data.
 */
export function useLogout() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      // Call backend logout endpoint to invalidate server session
      await apiClient(AUTH_ENDPOINTS.LOGOUT, {
        method: 'POST',
      }).catch(() => {
        // Ignore errors from logout endpoint
      });

      // Sign out from NextAuth (clears session cookie)
      await nextAuthSignOut({
        redirect: false,
      });
    },
    onSuccess: () => {
      queryClient.clear();
      router.push('/auth/signin');
    },
  });
}

/**
 * Request password reset mutation hook
 *
 * Initiates password reset flow by sending email with reset link.
 * Calls POST /auth/forgot-password with email.
 */
export function useResetPassword() {
  return useMutation({
    mutationFn: (data: ResetPasswordRequest) =>
      apiClient(AUTH_ENDPOINTS.FORGOT_PASSWORD, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  });
}

/**
 * Confirm password reset mutation hook
 *
 * Resets password using a valid token from reset email.
 * Calls POST /auth/reset-password with token and new_password.
 */
export function useConfirmResetPassword() {
  return useMutation({
    mutationFn: (data: ConfirmResetPasswordRequest) =>
      apiClient(AUTH_ENDPOINTS.RESET_PASSWORD, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  });
}

/**
 * Update user mutation hook
 *
 * Updates the current user's profile.
 */
export function useUpdateUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: UserUpdateRequest) => {
      return apiClient<User>(USER_ENDPOINTS.UPDATE_ME, {
        method: 'PATCH',
        body: JSON.stringify(data),
      });
    },
    onSuccess: (updatedUser) => {
      // Note: Session will be refreshed on next useSession call
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
    },
  });
}

/**
 * Resend verification email mutation hook
 */
export function useResendVerificationEmail() {
  return useMutation({
    mutationFn: async () => {
      return apiClient<{ message: string }>(AUTH_ENDPOINTS.RESEND_VERIFICATION, {
        method: 'POST',
      });
    },
  });
}
