/**
 * DeleteAccountSection Component Tests
 * F092: User Profile Deletion
 *
 * Tests for the danger zone account deletion component
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { DeleteAccountSection } from '@/components/settings/DeleteAccountSection';

// Mock the hooks
vi.mock('@/lib/hooks/useDeleteAccount', () => ({
  useDeleteAccount: vi.fn(),
  parseDeleteAccountError: vi.fn((error) => ({
    type: error.status === 401 ? 'invalid_password' : 'unknown',
    message: error.message || 'An error occurred',
  })),
  isValidDeleteConfirmation: vi.fn((text) =>
    text.trim().toUpperCase() === 'DELETE MY ACCOUNT'
  ),
}));

vi.mock('@/lib/hooks/useUserTier', () => ({
  useUserTier: vi.fn(() => ({
    tier: 'free',
    isPro: false,
    isFree: true,
    isCreator: false,
    canPublishPublicly: false,
    isLoading: false,
    error: null,
  })),
}));

vi.mock('next-auth/react', () => ({
  signOut: vi.fn(),
}));

describe('DeleteAccountSection', () => {
  let queryClient: QueryClient;
  const mockMutate = vi.fn();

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

    // Default mock for useDeleteAccount
    const { useDeleteAccount } = require('@/lib/hooks/useDeleteAccount');
    vi.mocked(useDeleteAccount).mockReturnValue({
      mutate: mockMutate,
      isPending: false,
      isSuccess: false,
      isError: false,
      error: null,
    });
  });

  afterEach(() => {
    queryClient.clear();
  });

  describe('Initial Render', () => {
    it('should render the danger zone section', () => {
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      expect(screen.getByTestId('delete-account-section')).toBeInTheDocument();
      expect(screen.getByText('Danger Zone')).toBeInTheDocument();
      expect(screen.getByText('Permanently delete your account and all data')).toBeInTheDocument();
    });

    it('should render the delete button', () => {
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      expect(screen.getByTestId('delete-account-button')).toBeInTheDocument();
      expect(screen.getByText('Delete My Account')).toBeInTheDocument();
    });

    it('should display warning text', () => {
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      expect(
        screen.getByText(/Deleting your account is permanent/i)
      ).toBeInTheDocument();
    });

    it('should not show paid tier warning for free users', () => {
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      expect(
        screen.queryByText(/You are on a paid plan/i)
      ).not.toBeInTheDocument();
    });
  });

  describe('Pro User Warning', () => {
    it('should show paid tier warning for Pro users', () => {
      const { useUserTier } = require('@/lib/hooks/useUserTier');
      vi.mocked(useUserTier).mockReturnValue({
        tier: 'pro',
        isPro: true,
        isFree: false,
        isCreator: false,
        canPublishPublicly: true,
        isLoading: false,
        error: null,
      });

      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      expect(
        screen.getByText(/You are on a paid plan/i)
      ).toBeInTheDocument();
    });
  });

  describe('Dialog Flow', () => {
    it('should open dialog when delete button is clicked', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));

      expect(screen.getByText('Delete Your Account?')).toBeInTheDocument();
    });

    it('should show data to be deleted in warning step', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));

      expect(screen.getByText(/Your profile information/i)).toBeInTheDocument();
      expect(screen.getByText(/All podcasts you created/i)).toBeInTheDocument();
      expect(screen.getByText(/All episodes and their audio files/i)).toBeInTheDocument();
    });

    it('should proceed to confirmation step when clicking proceed', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      expect(screen.getByText('Confirm Deletion')).toBeInTheDocument();
      expect(screen.getByTestId('delete-password-input')).toBeInTheDocument();
      expect(screen.getByTestId('confirm-text-input')).toBeInTheDocument();
    });

    it('should close dialog and reset state when cancelled', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByText('Cancel'));

      await waitFor(() => {
        expect(screen.queryByText('Delete Your Account?')).not.toBeInTheDocument();
      });
    });

    it('should go back from confirmation to warning step', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));
      await user.click(screen.getByText('Back'));

      expect(screen.getByText('Delete Your Account?')).toBeInTheDocument();
    });
  });

  describe('Form Validation', () => {
    it('should disable delete button when password is empty', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      await user.type(screen.getByTestId('confirm-text-input'), 'DELETE MY ACCOUNT');

      expect(screen.getByTestId('confirm-delete-button')).toBeDisabled();
    });

    it('should disable delete button when confirmation text is wrong', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      await user.type(screen.getByTestId('delete-password-input'), 'password123');
      await user.type(screen.getByTestId('confirm-text-input'), 'wrong text');

      expect(screen.getByTestId('confirm-delete-button')).toBeDisabled();
    });

    it('should enable delete button when all fields are valid', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      await user.type(screen.getByTestId('delete-password-input'), 'password123');
      await user.type(screen.getByTestId('confirm-text-input'), 'DELETE MY ACCOUNT');

      expect(screen.getByTestId('confirm-delete-button')).not.toBeDisabled();
    });

    it('should show validation error for incorrect confirmation text', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      await user.type(screen.getByTestId('confirm-text-input'), 'wrong');

      expect(screen.getByText(/Text doesn't match/i)).toBeInTheDocument();
    });
  });

  describe('Deletion Process', () => {
    it('should call mutate with password and reason when submitting', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      await user.type(screen.getByTestId('delete-password-input'), 'password123');
      await user.type(screen.getByTestId('confirm-text-input'), 'DELETE MY ACCOUNT');
      await user.type(screen.getByTestId('delete-reason-input'), 'Moving on');

      await user.click(screen.getByTestId('confirm-delete-button'));

      expect(mockMutate).toHaveBeenCalledWith(
        { password: 'password123', reason: 'Moving on' },
        expect.any(Object)
      );
    });

    it('should show loading state during deletion', async () => {
      const { useDeleteAccount } = require('@/lib/hooks/useDeleteAccount');
      vi.mocked(useDeleteAccount).mockReturnValue({
        mutate: mockMutate,
        isPending: true,
        isSuccess: false,
        isError: false,
        error: null,
      });

      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      expect(screen.getByText('Deleting...')).toBeInTheDocument();
    });
  });

  describe('Error Handling', () => {
    it('should display password error message', async () => {
      const user = userEvent.setup();
      mockMutate.mockImplementation((_data, options) => {
        options?.onError?.({
          status: 401,
          message: 'Invalid password',
        });
      });

      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      await user.type(screen.getByTestId('delete-password-input'), 'wrongpassword');
      await user.type(screen.getByTestId('confirm-text-input'), 'DELETE MY ACCOUNT');

      await user.click(screen.getByTestId('confirm-delete-button'));

      await waitFor(() => {
        expect(screen.getByText(/The password you entered is incorrect/i)).toBeInTheDocument();
      });
    });
  });

  describe('Accessibility', () => {
    it('should have proper form labels', async () => {
      const user = userEvent.setup();
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      await user.click(screen.getByTestId('delete-account-button'));
      await user.click(screen.getByTestId('proceed-button'));

      expect(screen.getByLabelText(/Enter your password to confirm/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/Why are you leaving/i)).toBeInTheDocument();
    });

    it('should have data-testid attributes for E2E testing', () => {
      render(<DeleteAccountSection />, { wrapper: createWrapper() });

      expect(screen.getByTestId('delete-account-section')).toBeInTheDocument();
      expect(screen.getByTestId('delete-account-button')).toBeInTheDocument();
    });
  });
});
