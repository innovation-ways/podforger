/**
 * Unit Tests: useAuth Hook
 *
 * F070: NextAuth.js Migration
 *
 * Tests for the authentication hook that uses NextAuth.js session.
 * Verifies all authentication flows use session cookies, not localStorage.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';

// Mock next-auth/react
const mockSignIn = vi.fn();
const mockSignOut = vi.fn();
const mockUseSession = vi.fn();

vi.mock('next-auth/react', () => ({
  useSession: () => mockUseSession(),
  signIn: (...args: unknown[]) => mockSignIn(...args),
  signOut: (...args: unknown[]) => mockSignOut(...args),
}));

// Mock next/navigation
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
    replace: vi.fn(),
    back: vi.fn(),
  }),
}));

// Mock API client
vi.mock('@/lib/api/client', () => ({
  apiClient: vi.fn(),
}));

// Import after mocks
import { useAuth, useLogin, useLogout, useRegister, useResetPassword, useConfirmResetPassword } from '@/lib/hooks/useAuth';
import type { AuthUser } from '@/lib/hooks/useAuth';
import { AUTH_ENDPOINTS } from '@/lib/api/endpoints';

describe('useAuth hook', () => {
  let queryClient: QueryClient;

  const createWrapper = () => {
    return function Wrapper({ children }: { children: React.ReactNode }) {
      return React.createElement(
        QueryClientProvider,
        { client: queryClient },
        children
      );
    };
  };

  const mockUser: AuthUser = {
    id: '123',
    email: 'test@example.com',
    name: 'Test User',
    firstName: 'Test',
    lastName: 'User',
    tier: 'free',
    isVerified: true,
    isActive: true,
    isSuperuser: false,
    role: 'user',
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
          gcTime: 0,
        },
      },
    });
    vi.clearAllMocks();
    mockUseSession.mockReturnValue({
      data: null,
      status: 'unauthenticated',
    });
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('useAuth', () => {
    it('returns loading state while session is loading', () => {
      mockUseSession.mockReturnValue({
        data: undefined,
        status: 'loading',
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);
      expect(result.current.isAuthenticated).toBe(false);
      expect(result.current.user).toBeUndefined();
    });

    it('returns authenticated state when session exists', () => {
      mockUseSession.mockReturnValue({
        data: { user: mockUser },
        status: 'authenticated',
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(false);
      expect(result.current.isAuthenticated).toBe(true);
      expect(result.current.user).toEqual(mockUser);
    });

    it('returns unauthenticated state when no session', () => {
      mockUseSession.mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(false);
      expect(result.current.isAuthenticated).toBe(false);
      expect(result.current.user).toBeUndefined();
    });

    it('signIn calls NextAuth signIn with credentials', async () => {
      mockUseSession.mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });

      mockSignIn.mockResolvedValue({ ok: true, error: null });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        const response = await result.current.signIn('test@example.com', 'password123');
        expect(response.ok).toBe(true);
      });

      expect(mockSignIn).toHaveBeenCalledWith('credentials', {
        email: 'test@example.com',
        password: 'password123',
        redirect: false,
      });
    });

    it('signIn returns error when credentials are invalid', async () => {
      mockUseSession.mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });

      mockSignIn.mockResolvedValue({ ok: false, error: 'CredentialsSignin' });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        const response = await result.current.signIn('test@example.com', 'wrongpassword');
        expect(response.ok).toBe(false);
        expect(response.error).toBe('CredentialsSignin');
      });
    });

    it('signIn redirects to dashboard on success', async () => {
      mockUseSession.mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });

      mockSignIn.mockResolvedValue({ ok: true, error: null });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.signIn('test@example.com', 'password123');
      });

      expect(mockPush).toHaveBeenCalledWith('/dashboard');
    });

    it('signOut calls NextAuth signOut', async () => {
      mockUseSession.mockReturnValue({
        data: { user: mockUser },
        status: 'authenticated',
      });

      mockSignOut.mockResolvedValue(undefined);

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.signOut();
      });

      expect(mockSignOut).toHaveBeenCalledWith({ redirect: false });
      expect(mockPush).toHaveBeenCalledWith('/auth/signin');
    });

    it('signInWithGoogle calls NextAuth signIn with google provider', async () => {
      mockUseSession.mockReturnValue({
        data: null,
        status: 'unauthenticated',
      });

      mockSignIn.mockResolvedValue(undefined);

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.signInWithGoogle();
      });

      expect(mockSignIn).toHaveBeenCalledWith('google', {
        callbackUrl: '/dashboard',
      });
    });
  });

  describe('useLogin mutation', () => {
    it('calls NextAuth signIn and redirects on success', async () => {
      mockSignIn.mockResolvedValue({ ok: true, error: null });

      const { result } = renderHook(() => useLogin(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          email: 'test@example.com',
          password: 'password123',
        });
      });

      expect(mockSignIn).toHaveBeenCalledWith('credentials', {
        email: 'test@example.com',
        password: 'password123',
        redirect: false,
      });
    });

    it('throws error when login fails', async () => {
      mockSignIn.mockResolvedValue({ ok: false, error: 'CredentialsSignin' });

      const { result } = renderHook(() => useLogin(), {
        wrapper: createWrapper(),
      });

      await expect(
        act(async () => {
          await result.current.mutateAsync({
            email: 'test@example.com',
            password: 'wrongpassword',
          });
        })
      ).rejects.toThrow('Invalid email or password');
    });
  });

  describe('useLogout mutation', () => {
    it('calls API logout and NextAuth signOut', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue({});
      mockSignOut.mockResolvedValue(undefined);

      const { result } = renderHook(() => useLogout(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync();
      });

      expect(vi.mocked(apiClient)).toHaveBeenCalled();
      expect(mockSignOut).toHaveBeenCalledWith({ redirect: false });
    });

    it('continues signOut even if API logout fails', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockRejectedValue(new Error('API Error'));
      mockSignOut.mockResolvedValue(undefined);

      const { result } = renderHook(() => useLogout(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync();
      });

      // Should still call signOut even if API fails
      expect(mockSignOut).toHaveBeenCalledWith({ redirect: false });
    });

    it('clears query cache on logout', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue({});
      mockSignOut.mockResolvedValue(undefined);

      const clearSpy = vi.spyOn(queryClient, 'clear');

      const { result } = renderHook(() => useLogout(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync();
      });

      await waitFor(() => {
        expect(clearSpy).toHaveBeenCalled();
      });
    });
  });

  describe('useResetPassword mutation (forgot password)', () => {
    it('calls forgot-password endpoint with email', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue({ message: 'If that email exists, a password reset link was sent.' });

      const { result } = renderHook(() => useResetPassword(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({ email: 'test@example.com' });
      });

      expect(vi.mocked(apiClient)).toHaveBeenCalledWith(
        AUTH_ENDPOINTS.FORGOT_PASSWORD,
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ email: 'test@example.com' }),
        })
      );
    });

    it('succeeds even if email does not exist (prevents enumeration)', async () => {
      const { apiClient } = await import('@/lib/api/client');
      // Backend always returns success to prevent email enumeration
      vi.mocked(apiClient).mockResolvedValue({ message: 'If that email exists, a password reset link was sent.' });

      const { result } = renderHook(() => useResetPassword(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        const response = await result.current.mutateAsync({ email: 'nonexistent@example.com' });
        expect(response).toBeDefined();
      });

      expect(result.current.isSuccess).toBe(true);
    });
  });

  describe('useConfirmResetPassword mutation (reset with token)', () => {
    it('calls reset-password endpoint with token and new password', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue({ message: 'Password reset successful.' });

      const { result } = renderHook(() => useConfirmResetPassword(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          token: 'valid-reset-token-12345678901234567890',
          new_password: 'NewSecure123!',
        });
      });

      expect(vi.mocked(apiClient)).toHaveBeenCalledWith(
        AUTH_ENDPOINTS.RESET_PASSWORD,
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            token: 'valid-reset-token-12345678901234567890',
            new_password: 'NewSecure123!',
          }),
        })
      );
    });

    it('throws error when token is invalid', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockRejectedValue(new Error('Invalid or expired token'));

      const { result } = renderHook(() => useConfirmResetPassword(), {
        wrapper: createWrapper(),
      });

      await expect(
        act(async () => {
          await result.current.mutateAsync({
            token: 'invalid-token-123456789012345678901',
            new_password: 'NewSecure123!',
          });
        })
      ).rejects.toThrow('Invalid or expired token');
    });

    it('throws error when token is expired', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockRejectedValue(new Error('Token has expired'));

      const { result } = renderHook(() => useConfirmResetPassword(), {
        wrapper: createWrapper(),
      });

      await expect(
        act(async () => {
          await result.current.mutateAsync({
            token: 'expired-token-12345678901234567890',
            new_password: 'NewSecure123!',
          });
        })
      ).rejects.toThrow('Token has expired');
    });

    it('returns success state after successful password reset', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue({ message: 'Password reset successful.' });

      const { result } = renderHook(() => useConfirmResetPassword(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          token: 'valid-reset-token-12345678901234567890',
          new_password: 'NewSecure123!',
        });
      });

      expect(result.current.isSuccess).toBe(true);
    });
  });

  describe('Security: No localStorage usage', () => {
    it('useAuth does not access localStorage for tokens', () => {
      const getItemSpy = vi.spyOn(Storage.prototype, 'getItem');
      const setItemSpy = vi.spyOn(Storage.prototype, 'setItem');

      mockUseSession.mockReturnValue({
        data: { user: mockUser },
        status: 'authenticated',
      });

      renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      // Verify no localStorage access for auth tokens
      const tokenCalls = [...getItemSpy.mock.calls, ...setItemSpy.mock.calls]
        .flat()
        .filter((arg) =>
          typeof arg === 'string' &&
          (arg.includes('token') || arg.includes('jwt') || arg.includes('access'))
        );

      expect(tokenCalls).toHaveLength(0);

      getItemSpy.mockRestore();
      setItemSpy.mockRestore();
    });
  });
});
