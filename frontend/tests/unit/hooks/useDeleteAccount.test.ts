/**
 * useDeleteAccount Hook Tests
 * F092: User Profile Deletion
 *
 * Tests for the account deletion mutation hook
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import {
  useDeleteAccount,
  parseDeleteAccountError,
  isValidDeleteConfirmation,
} from '@/lib/hooks/useDeleteAccount';

// Mock the API client
vi.mock('@/lib/api/user-deletion', () => ({
  deleteAccount: vi.fn(),
}));

// Mock next-auth
vi.mock('next-auth/react', () => ({
  signOut: vi.fn(() => Promise.resolve()),
}));

describe('useDeleteAccount', () => {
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

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    queryClient.clear();
  });

  describe('mutation behavior', () => {
    it('should call deleteAccount API with password', async () => {
      const { deleteAccount } = await import('@/lib/api/user-deletion');
      vi.mocked(deleteAccount).mockResolvedValue({
        success: true,
        message: 'Account deleted successfully',
      });

      const { result } = renderHook(() => useDeleteAccount(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({ password: 'testpassword123' });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(deleteAccount).toHaveBeenCalledWith('testpassword123', undefined);
    });

    it('should call deleteAccount API with password and reason', async () => {
      const { deleteAccount } = await import('@/lib/api/user-deletion');
      vi.mocked(deleteAccount).mockResolvedValue({
        success: true,
        message: 'Account deleted successfully',
      });

      const { result } = renderHook(() => useDeleteAccount(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          password: 'testpassword123',
          reason: 'Moving to another service',
        });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(deleteAccount).toHaveBeenCalledWith(
        'testpassword123',
        'Moving to another service'
      );
    });

    it('should sign out and redirect on success', async () => {
      const { deleteAccount } = await import('@/lib/api/user-deletion');
      const { signOut } = await import('next-auth/react');

      vi.mocked(deleteAccount).mockResolvedValue({
        success: true,
        message: 'Account deleted successfully',
      });

      const { result } = renderHook(() => useDeleteAccount(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({ password: 'testpassword123' });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(signOut).toHaveBeenCalledWith({
        callbackUrl: '/auth/signin?deleted=true',
        redirect: true,
      });
    });

    it('should clear query cache on success', async () => {
      const { deleteAccount } = await import('@/lib/api/user-deletion');
      vi.mocked(deleteAccount).mockResolvedValue({
        success: true,
        message: 'Account deleted successfully',
      });

      const clearSpy = vi.spyOn(queryClient, 'clear');

      const { result } = renderHook(() => useDeleteAccount(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({ password: 'testpassword123' });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(clearSpy).toHaveBeenCalled();
    });

    it('should handle API errors', async () => {
      const { deleteAccount } = await import('@/lib/api/user-deletion');
      vi.mocked(deleteAccount).mockRejectedValue({
        status: 401,
        message: 'Invalid password',
      });

      const { result } = renderHook(() => useDeleteAccount(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({ password: 'wrongpassword' });
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
    });
  });
});

describe('parseDeleteAccountError', () => {
  it('should parse 401 invalid password error', () => {
    const error = { status: 401, message: 'Invalid password' };
    const result = parseDeleteAccountError(error as Error & { status?: number });

    expect(result.type).toBe('invalid_password');
    expect(result.message).toContain('password');
  });

  it('should parse 400 active subscription error', () => {
    const error = {
      status: 400,
      detail: {
        error: 'active_subscription',
        message: 'You have an active subscription',
        subscription_end_date: '2025-12-31',
      },
    };
    const result = parseDeleteAccountError(error as Error & { status?: number; detail?: object });

    expect(result.type).toBe('active_subscription');
    expect(result.subscriptionEndDate).toBe('2025-12-31');
  });

  it('should parse 500 server error', () => {
    const error = { status: 500, message: 'Internal server error' };
    const result = parseDeleteAccountError(error as Error & { status?: number });

    expect(result.type).toBe('server_error');
  });

  it('should handle unknown errors', () => {
    const error = { message: 'Network error' };
    const result = parseDeleteAccountError(error as Error);

    expect(result.type).toBe('unknown');
    expect(result.message).toBe('Network error');
  });
});

describe('isValidDeleteConfirmation', () => {
  it('should return true for exact match', () => {
    expect(isValidDeleteConfirmation('DELETE MY ACCOUNT')).toBe(true);
  });

  it('should return true for lowercase match', () => {
    expect(isValidDeleteConfirmation('delete my account')).toBe(true);
  });

  it('should return true for mixed case match', () => {
    expect(isValidDeleteConfirmation('Delete My Account')).toBe(true);
  });

  it('should handle extra whitespace', () => {
    expect(isValidDeleteConfirmation('  DELETE MY ACCOUNT  ')).toBe(true);
  });

  it('should return false for wrong text', () => {
    expect(isValidDeleteConfirmation('DELETE')).toBe(false);
    expect(isValidDeleteConfirmation('delete account')).toBe(false);
    expect(isValidDeleteConfirmation('')).toBe(false);
  });
});
