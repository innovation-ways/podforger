/**
 * Unit tests for CancelSubscriptionDialog component
 *
 * Tests the cancel subscription dialog functionality including:
 * - Dialog rendering and visibility
 * - Cancellation reason selection
 * - Confirm/cancel button interactions
 * - Loading state handling
 */
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { CancelSubscriptionDialog } from '@/components/billing/CancelSubscriptionDialog';

describe('CancelSubscriptionDialog', () => {
  const defaultProps = {
    open: true,
    onClose: vi.fn(),
    onConfirm: vi.fn(),
    accessUntil: '2024-12-31T23:59:59Z',
    isLoading: false,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('rendering', () => {
    it('should render dialog when open is true', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      expect(screen.getByRole('alertdialog')).toBeInTheDocument();
      expect(screen.getByText('Cancel Subscription')).toBeInTheDocument();
    });

    it('should not render dialog when open is false', () => {
      render(<CancelSubscriptionDialog {...defaultProps} open={false} />);

      expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument();
    });

    it('should display access until date formatted correctly', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      // The date should be formatted as "Dec 31, 2024"
      expect(screen.getByText(/Dec 31, 2024/)).toBeInTheDocument();
    });

    it('should display all cancellation reason options', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      expect(screen.getByText('Too expensive')).toBeInTheDocument();
      expect(screen.getByText('Not using it enough')).toBeInTheDocument();
      expect(screen.getByText('Missing features I need')).toBeInTheDocument();
      expect(screen.getByText('Other')).toBeInTheDocument();
    });

    it('should display warning about no refund', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      expect(screen.getByText(/no refund will be issued/i)).toBeInTheDocument();
    });

    it('should display both action buttons', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      expect(screen.getByRole('button', { name: /keep subscription/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /confirm cancellation/i })).toBeInTheDocument();
    });
  });

  describe('interactions', () => {
    it('should call onClose when Keep Subscription button is clicked', async () => {
      const user = userEvent.setup();
      render(<CancelSubscriptionDialog {...defaultProps} />);

      await user.click(screen.getByRole('button', { name: /keep subscription/i }));

      expect(defaultProps.onClose).toHaveBeenCalledTimes(1);
    });

    it('should call onConfirm with undefined when no reason selected', async () => {
      const user = userEvent.setup();
      render(<CancelSubscriptionDialog {...defaultProps} />);

      await user.click(screen.getByRole('button', { name: /confirm cancellation/i }));

      expect(defaultProps.onConfirm).toHaveBeenCalledWith(undefined);
    });

    it('should call onConfirm with selected reason', async () => {
      const user = userEvent.setup();
      render(<CancelSubscriptionDialog {...defaultProps} />);

      // Select a reason
      await user.click(screen.getByLabelText('Too expensive'));

      // Confirm cancellation
      await user.click(screen.getByRole('button', { name: /confirm cancellation/i }));

      expect(defaultProps.onConfirm).toHaveBeenCalledWith('too_expensive');
    });

    it('should allow changing selected reason', async () => {
      const user = userEvent.setup();
      render(<CancelSubscriptionDialog {...defaultProps} />);

      // Select first reason
      await user.click(screen.getByLabelText('Too expensive'));

      // Change to another reason
      await user.click(screen.getByLabelText('Not using it enough'));

      // Confirm cancellation
      await user.click(screen.getByRole('button', { name: /confirm cancellation/i }));

      expect(defaultProps.onConfirm).toHaveBeenCalledWith('not_using');
    });
  });

  describe('loading state', () => {
    it('should show "Canceling..." text when isLoading is true', () => {
      render(<CancelSubscriptionDialog {...defaultProps} isLoading={true} />);

      expect(screen.getByRole('button', { name: /canceling/i })).toBeInTheDocument();
    });

    it('should disable Confirm Cancellation button when isLoading is true', () => {
      render(<CancelSubscriptionDialog {...defaultProps} isLoading={true} />);

      expect(screen.getByRole('button', { name: /canceling/i })).toBeDisabled();
    });

    it('should disable Keep Subscription button when isLoading is true', () => {
      render(<CancelSubscriptionDialog {...defaultProps} isLoading={true} />);

      expect(screen.getByRole('button', { name: /keep subscription/i })).toBeDisabled();
    });
  });

  describe('accessibility', () => {
    it('should have proper dialog role', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      expect(screen.getByRole('alertdialog')).toBeInTheDocument();
    });

    it('should have accessible radio group for reasons', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      expect(screen.getByRole('radiogroup')).toBeInTheDocument();
    });

    it('should have labeled radio options', () => {
      render(<CancelSubscriptionDialog {...defaultProps} />);

      const radioButtons = screen.getAllByRole('radio');
      expect(radioButtons).toHaveLength(4);
    });
  });

  describe('date formatting', () => {
    it('should handle different date formats', () => {
      const props = {
        ...defaultProps,
        accessUntil: '2025-06-15T12:00:00Z',
      };
      render(<CancelSubscriptionDialog {...props} />);

      expect(screen.getByText(/Jun 15, 2025/)).toBeInTheDocument();
    });

    it('should handle ISO date strings', () => {
      const props = {
        ...defaultProps,
        accessUntil: '2024-01-01',
      };
      render(<CancelSubscriptionDialog {...props} />);

      expect(screen.getByText(/Jan 01, 2024/)).toBeInTheDocument();
    });
  });
});
