/**
 * RegisterForm Component Unit Tests
 *
 * Tests for Google OAuth button visibility based on provider availability.
 * Ensures the Google button is only shown when the Google provider is configured.
 *
 * Issue: Google OAuth button was shown even when GOOGLE_CLIENT_ID/SECRET were not configured,
 * causing nothing to happen when clicked.
 *
 * Fix: Conditionally render the Google button based on available providers from NextAuth.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';

// Mock next-auth/react - will be configured per test
const mockGetProviders = vi.fn();
const mockSignIn = vi.fn();

vi.mock('next-auth/react', () => ({
  getProviders: () => mockGetProviders(),
  signIn: (...args: unknown[]) => mockSignIn(...args),
  useSession: vi.fn(() => ({
    data: null,
    status: 'unauthenticated',
  })),
}));

// Mock the register hook
vi.mock('@/lib/hooks/useAuth', () => ({
  useRegister: vi.fn(() => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    error: null,
  })),
}));

// Import after mocks
import { RegisterForm } from '@/components/auth/RegisterForm';

describe('RegisterForm', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Google OAuth Button Visibility', () => {
    it('should NOT show Google button when Google provider is not available', async () => {
      // Only credentials provider available (no Google)
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<RegisterForm />);

      // Wait for providers to load
      await waitFor(() => {
        expect(mockGetProviders).toHaveBeenCalled();
      });

      // Google button should not be present
      expect(screen.queryByTestId('google-signup-button')).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /continue with google/i })).not.toBeInTheDocument();
    });

    it('should show Google button when Google provider is available', async () => {
      // Both credentials and Google providers available
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
        google: {
          id: 'google',
          name: 'Google',
          type: 'oauth',
          signinUrl: '/api/auth/signin/google',
          callbackUrl: '/api/auth/callback/google',
        },
      });

      renderWithProviders(<RegisterForm />);

      // Wait for providers to load and button to appear
      await waitFor(() => {
        expect(screen.getByTestId('google-signup-button')).toBeInTheDocument();
      });
    });

    it('should show loading state while fetching providers', async () => {
      // Delay the provider response
      mockGetProviders.mockImplementation(() => new Promise(() => {})); // Never resolves

      renderWithProviders(<RegisterForm />);

      // Should show a loading indicator
      // During loading, a div with spinner is shown
      const loadingContainer = document.querySelector('.animate-spin');
      expect(loadingContainer).toBeInTheDocument();
    });
  });

  describe('Divider Text', () => {
    it('should show "Sign up with email" when Google is not available', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<RegisterForm />);

      await waitFor(() => {
        expect(screen.getByText(/sign up with email/i)).toBeInTheDocument();
      });
    });

    it('should show "Or continue with email" when Google is available', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
        google: {
          id: 'google',
          name: 'Google',
          type: 'oauth',
          signinUrl: '/api/auth/signin/google',
          callbackUrl: '/api/auth/callback/google',
        },
      });

      renderWithProviders(<RegisterForm />);

      await waitFor(() => {
        expect(screen.getByText(/or continue with email/i)).toBeInTheDocument();
      });
    });
  });

  describe('Email/Password Form', () => {
    it('should always show email field', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<RegisterForm />);

      await waitFor(() => {
        expect(screen.getByTestId('email-input')).toBeInTheDocument();
      });
    });

    it('should always show password fields', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<RegisterForm />);

      await waitFor(() => {
        expect(screen.getByTestId('password-input')).toBeInTheDocument();
        expect(screen.getByTestId('confirm-password-input')).toBeInTheDocument();
      });
    });

    it('should always show sign up button', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<RegisterForm />);

      await waitFor(() => {
        expect(screen.getByTestId('register-button')).toBeInTheDocument();
      });
    });
  });
});
