/**
 * SignIn Page Unit Tests
 *
 * Tests for Google OAuth button visibility based on provider availability.
 * Ensures the Google button is only shown when the Google provider is configured.
 *
 * Issue: Google OAuth button was shown even when GOOGLE_CLIENT_ID/SECRET were not configured,
 * causing nothing to happen when clicked.
 *
 * Fix: Conditionally render the Google button based on available providers from NextAuth.
 */

import { describe, it, expect, vi, beforeEach, type Mock } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: vi.fn(() => ({
    push: vi.fn(),
    replace: vi.fn(),
    refresh: vi.fn(),
  })),
  useSearchParams: vi.fn(() => ({
    get: vi.fn(() => null),
  })),
}));

// Mock next-auth/react - will be configured per test
const mockGetProviders = vi.fn();
const mockSignIn = vi.fn();
const mockGetSession = vi.fn();

vi.mock('next-auth/react', () => ({
  getProviders: () => mockGetProviders(),
  signIn: (...args: unknown[]) => mockSignIn(...args),
  getSession: () => mockGetSession(),
  useSession: vi.fn(() => ({
    data: null,
    status: 'unauthenticated',
  })),
}));

// Import after mocks
import SignInPage from '@/app/(auth)/auth/signin/page';

describe('SignInPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetSession.mockResolvedValue(null);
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

      renderWithProviders(<SignInPage />);

      // Wait for providers to load
      await waitFor(() => {
        expect(mockGetProviders).toHaveBeenCalled();
      });

      // Google button should not be present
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

      renderWithProviders(<SignInPage />);

      // Wait for providers to load and button to appear
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /continue with google/i })).toBeInTheDocument();
      });
    });

    it('should show loading state while fetching providers', async () => {
      // Delay the provider response
      mockGetProviders.mockImplementation(() => new Promise(() => {})); // Never resolves

      renderWithProviders(<SignInPage />);

      // Should show loading indicator (spinner)
      // The loading state shows an img element (Loader2 icon)
      expect(screen.getByRole('img', { hidden: true })).toBeInTheDocument();
    });
  });

  describe('Divider Text', () => {
    it('should show "Sign in with email" when Google is not available', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<SignInPage />);

      await waitFor(() => {
        expect(screen.getByText(/sign in with email/i)).toBeInTheDocument();
      });
    });

    it('should show "or continue with email" when Google is available', async () => {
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

      renderWithProviders(<SignInPage />);

      await waitFor(() => {
        expect(screen.getByText(/or continue with email/i)).toBeInTheDocument();
      });
    });
  });

  describe('Email/Password Form', () => {
    it('should always show email and password fields', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<SignInPage />);

      await waitFor(() => {
        expect(screen.getByLabelText(/email address/i)).toBeInTheDocument();
        expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
      });
    });

    it('should always show sign in button', async () => {
      mockGetProviders.mockResolvedValue({
        credentials: {
          id: 'credentials',
          name: 'Credentials',
          type: 'credentials',
          signinUrl: '/api/auth/signin/credentials',
          callbackUrl: '/api/auth/callback/credentials',
        },
      });

      renderWithProviders(<SignInPage />);

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /^sign in$/i })).toBeInTheDocument();
      });
    });
  });
});
