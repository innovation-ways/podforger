/**
 * CreatorModeBanner Unit Tests (F091)
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CreatorModeBanner } from '@/components/landing/CreatorModeBanner';
import { submitFeedback } from '@/lib/api/feedback';

// Mock the feedback API
jest.mock('@/lib/api/feedback', () => ({
  submitFeedback: jest.fn(),
}));

// Mock sonner toast
jest.mock('sonner', () => ({
  toast: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

import { toast } from 'sonner';

describe('CreatorModeBanner', () => {
  const mockSubmitFeedback = submitFeedback as jest.Mock;

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders the banner with correct content', () => {
    render(<CreatorModeBanner />);
    expect(screen.getByText('Creator Mode Coming Soon')).toBeInTheDocument();
    expect(
      screen.getByText('Full editorial control. Edit scripts, curate stories, publish anywhere.')
    ).toBeInTheDocument();
  });

  it('renders the Notify Me button', () => {
    render(<CreatorModeBanner />);
    expect(screen.getByTestId('creator-mode-notify-button')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Notify Me' })).toBeInTheDocument();
  });

  it('opens modal when Notify Me button is clicked', async () => {
    const user = userEvent.setup();
    render(<CreatorModeBanner />);

    await user.click(screen.getByTestId('creator-mode-notify-button'));

    expect(screen.getByTestId('creator-mode-modal')).toBeInTheDocument();
    expect(screen.getByText('Get Notified')).toBeInTheDocument();
  });

  it('renders email input in modal', async () => {
    const user = userEvent.setup();
    render(<CreatorModeBanner />);

    await user.click(screen.getByTestId('creator-mode-notify-button'));

    const emailInput = screen.getByTestId('creator-mode-email-input');
    expect(emailInput).toBeInTheDocument();
    expect(emailInput).toHaveAttribute('type', 'email');
    expect(emailInput).toBeRequired();
  });

  it('closes modal when Cancel button is clicked', async () => {
    const user = userEvent.setup();
    render(<CreatorModeBanner />);

    await user.click(screen.getByTestId('creator-mode-notify-button'));
    expect(screen.getByTestId('creator-mode-modal')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Cancel' }));

    await waitFor(() => {
      expect(screen.queryByTestId('creator-mode-modal')).not.toBeInTheDocument();
    });
  });

  it('submits email successfully', async () => {
    const user = userEvent.setup();
    mockSubmitFeedback.mockResolvedValueOnce({ id: 1 });

    render(<CreatorModeBanner />);

    await user.click(screen.getByTestId('creator-mode-notify-button'));
    await user.type(screen.getByTestId('creator-mode-email-input'), 'test@example.com');
    await user.click(screen.getByTestId('creator-mode-submit-button'));

    await waitFor(() => {
      expect(mockSubmitFeedback).toHaveBeenCalledWith({
        feedbackType: 'creator_alert',
        message: 'Creator Mode notification signup: test@example.com',
        email: 'test@example.com',
      });
    });

    expect(toast.success).toHaveBeenCalledWith(
      "You're on the list! We'll notify you when Creator Mode launches."
    );
  });

  it('shows error toast on submission failure', async () => {
    const user = userEvent.setup();
    mockSubmitFeedback.mockRejectedValueOnce(new Error('Network error'));

    render(<CreatorModeBanner />);

    await user.click(screen.getByTestId('creator-mode-notify-button'));
    await user.type(screen.getByTestId('creator-mode-email-input'), 'test@example.com');
    await user.click(screen.getByTestId('creator-mode-submit-button'));

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith('Something went wrong. Please try again.');
    });
  });

  it('disables submit button while submitting', async () => {
    const user = userEvent.setup();
    let resolvePromise: (value: unknown) => void;
    const promise = new Promise((resolve) => {
      resolvePromise = resolve;
    });
    mockSubmitFeedback.mockReturnValueOnce(promise);

    render(<CreatorModeBanner />);

    await user.click(screen.getByTestId('creator-mode-notify-button'));
    await user.type(screen.getByTestId('creator-mode-email-input'), 'test@example.com');
    await user.click(screen.getByTestId('creator-mode-submit-button'));

    expect(screen.getByTestId('creator-mode-submit-button')).toBeDisabled();
    expect(screen.getByText('Submitting...')).toBeInTheDocument();

    // Resolve the promise
    resolvePromise!({ id: 1 });

    await waitFor(() => {
      expect(screen.queryByTestId('creator-mode-modal')).not.toBeInTheDocument();
    });
  });

  it('applies custom className when provided', () => {
    render(<CreatorModeBanner className="custom-class" />);
    const banner = screen.getByTestId('creator-mode-banner');
    expect(banner).toHaveClass('custom-class');
  });

  it('has the correct test id', () => {
    render(<CreatorModeBanner />);
    expect(screen.getByTestId('creator-mode-banner')).toBeInTheDocument();
  });

  describe('Layout Fixes - Dark Mode Visibility', () => {
    it('renders Notify Me button with primary variant for dark mode visibility', () => {
      render(<CreatorModeBanner />);
      const button = screen.getByTestId('creator-mode-notify-button');

      // Button should have primary colors for visibility in dark mode
      expect(button).toHaveClass('bg-primary');
      expect(button).toHaveClass('text-primary-foreground');
    });

    it('Notify Me button has hover styles', () => {
      render(<CreatorModeBanner />);
      const button = screen.getByTestId('creator-mode-notify-button');

      expect(button).toHaveClass('hover:bg-primary/90');
    });
  });
});
