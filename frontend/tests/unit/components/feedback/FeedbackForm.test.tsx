/**
 * 🔴 RED PHASE: FeedbackForm Component Tests
 *
 * Tests for the feedback form component
 * from F080 User Feedback System
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { FeedbackForm } from '@/components/feedback/FeedbackForm';

// Mock useSession from next-auth
vi.mock('next-auth/react', () => ({
  useSession: vi.fn(() => ({
    data: null,
    status: 'unauthenticated',
  })),
}));

// Mock the feedback hook
const mockMutate = vi.fn();
vi.mock('@/lib/hooks/useFeedback', () => ({
  useSubmitFeedback: vi.fn(() => ({
    mutate: mockMutate,
    isPending: false,
    isError: false,
    isSuccess: false,
    reset: vi.fn(),
  })),
}));

describe('FeedbackForm', () => {
  const mockOnSuccess = vi.fn();
  const mockOnCancel = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    it('should render email field', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    });

    it('should render message field for feedback type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByLabelText(/message/i)).toBeInTheDocument();
    });

    it('should render cancel button', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();
    });

    it('should render submit button', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /submit feedback/i })).toBeInTheDocument();
    });
  });

  describe('Field Visibility by Type', () => {
    it('should show subject field for contact type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="contact"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByLabelText(/subject/i)).toBeInTheDocument();
    });

    it('should show subject field for issue type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="issue"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByLabelText(/subject/i)).toBeInTheDocument();
    });

    it('should hide subject field for feedback type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.queryByLabelText(/subject/i)).not.toBeInTheDocument();
    });

    it('should hide subject field for newsletter type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="newsletter"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.queryByLabelText(/subject/i)).not.toBeInTheDocument();
    });

    it('should hide subject field for waitlist type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="waitlist"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.queryByLabelText(/subject/i)).not.toBeInTheDocument();
    });

    it('should hide message field for newsletter type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="newsletter"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.queryByLabelText(/message/i)).not.toBeInTheDocument();
    });

    it('should show message field for waitlist type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="waitlist"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      // Message should be shown but optional for waitlist
      expect(screen.getByLabelText(/message.*optional/i)).toBeInTheDocument();
    });
  });

  describe('Authentication Behavior', () => {
    it('should auto-fill email for authenticated users', async () => {
      const { useSession } = await import('next-auth/react');
      vi.mocked(useSession).mockReturnValue({
        data: {
          user: { email: 'user@example.com', name: 'Test User' },
          expires: '2099-01-01',
        },
        status: 'authenticated',
        update: vi.fn(),
      });

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const emailInput = screen.getByLabelText(/email/i);
      expect(emailInput).toHaveValue('user@example.com');
    });

    it('should disable email field for authenticated users', async () => {
      const { useSession } = await import('next-auth/react');
      vi.mocked(useSession).mockReturnValue({
        data: {
          user: { email: 'user@example.com', name: 'Test User' },
          expires: '2099-01-01',
        },
        status: 'authenticated',
        update: vi.fn(),
      });

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const emailInput = screen.getByLabelText(/email/i);
      expect(emailInput).toBeDisabled();
    });

    it('should enable email field for anonymous users', async () => {
      const { useSession } = await import('next-auth/react');
      vi.mocked(useSession).mockReturnValue({
        data: null,
        status: 'unauthenticated',
        update: vi.fn(),
      });

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const emailInput = screen.getByLabelText(/email/i);
      expect(emailInput).not.toBeDisabled();
    });
  });

  describe('Validation', () => {
    it('should validate email format', async () => {
      const { useSession } = await import('next-auth/react');
      vi.mocked(useSession).mockReturnValue({
        data: null,
        status: 'unauthenticated',
        update: vi.fn(),
      });

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const emailInput = screen.getByLabelText(/email/i);
      const submitButton = screen.getByRole('button', { name: /submit feedback/i });

      await userEvent.type(emailInput, 'invalid-email');
      await userEvent.type(screen.getByLabelText(/message/i), 'Test message');
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText(/invalid email/i)).toBeInTheDocument();
      });
    });

    it('should require message for non-newsletter types', async () => {
      const { useSession } = await import('next-auth/react');
      vi.mocked(useSession).mockReturnValue({
        data: null,
        status: 'unauthenticated',
        update: vi.fn(),
      });

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const emailInput = screen.getByLabelText(/email/i);
      const submitButton = screen.getByRole('button', { name: /submit feedback/i });

      await userEvent.type(emailInput, 'user@example.com');
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText(/message is required/i)).toBeInTheDocument();
      });
    });
  });

  describe('Form Submission', () => {
    it('should call onSuccess after successful submit', async () => {
      const { useSubmitFeedback } = await import('@/lib/hooks/useFeedback');
      const { useSession } = await import('next-auth/react');

      vi.mocked(useSession).mockReturnValue({
        data: null,
        status: 'unauthenticated',
        update: vi.fn(),
      });

      // Make mutate call onSuccess callback
      vi.mocked(useSubmitFeedback).mockReturnValue({
        mutate: vi.fn((data, options) => {
          options?.onSuccess?.();
        }),
        isPending: false,
        isError: false,
        isSuccess: false,
        reset: vi.fn(),
        mutateAsync: vi.fn(),
        data: undefined,
        error: null,
        variables: undefined,
        context: undefined,
        failureCount: 0,
        failureReason: null,
        status: 'idle',
        submittedAt: 0,
        isPaused: false,
      } as any);

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const emailInput = screen.getByLabelText(/email/i);
      const messageInput = screen.getByLabelText(/message/i);
      const submitButton = screen.getByRole('button', { name: /submit feedback/i });

      await userEvent.type(emailInput, 'user@example.com');
      await userEvent.type(messageInput, 'Test feedback message');
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(mockOnSuccess).toHaveBeenCalled();
      });
    });

    it('should call onCancel when cancel button clicked', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      const cancelButton = screen.getByRole('button', { name: /cancel/i });
      fireEvent.click(cancelButton);

      expect(mockOnCancel).toHaveBeenCalled();
    });
  });

  describe('Submit Button Labels', () => {
    it('should show "Subscribe" for newsletter type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="newsletter"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /subscribe/i })).toBeInTheDocument();
    });

    it('should show "Notify Me" for waitlist type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="waitlist"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /notify me/i })).toBeInTheDocument();
    });

    it('should show "Report Issue" for issue type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="issue"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /report issue/i })).toBeInTheDocument();
    });

    it('should show "Send Message" for contact type', () => {
      renderWithProviders(
        <FeedbackForm
          feedbackType="contact"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /send message/i })).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    it('should show "Submitting..." when pending', async () => {
      const { useSubmitFeedback } = await import('@/lib/hooks/useFeedback');
      vi.mocked(useSubmitFeedback).mockReturnValue({
        mutate: mockMutate,
        isPending: true,
        isError: false,
        isSuccess: false,
        reset: vi.fn(),
      } as any);

      renderWithProviders(
        <FeedbackForm
          feedbackType="feedback"
          onSuccess={mockOnSuccess}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByRole('button', { name: /submitting/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /submitting/i })).toBeDisabled();
    });
  });
});
