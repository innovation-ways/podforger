/**
 * 🔴 RED PHASE: FeedbackButton Component Tests
 *
 * Tests for the reusable feedback button component
 * from F080 User Feedback System
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { FeedbackButton } from '@/components/feedback/FeedbackButton';

// Mock the FeedbackModal to avoid testing it here
vi.mock('@/components/feedback/FeedbackModal', () => ({
  FeedbackModal: vi.fn(({ open, feedbackType, productInterest }) => (
    open ? (
      <div data-testid="feedback-modal" data-type={feedbackType} data-product={productInterest}>
        Mock Modal
      </div>
    ) : null
  )),
}));

describe('FeedbackButton', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should render with default text', () => {
    renderWithProviders(<FeedbackButton />);

    expect(screen.getByRole('button')).toBeInTheDocument();
    expect(screen.getByText('Send Feedback')).toBeInTheDocument();
  });

  it('should render custom buttonText', () => {
    renderWithProviders(<FeedbackButton buttonText="Contact Us" />);

    expect(screen.getByText('Contact Us')).toBeInTheDocument();
  });

  it('should render children instead of default content', () => {
    renderWithProviders(
      <FeedbackButton>
        <span data-testid="custom-child">Custom Content</span>
      </FeedbackButton>
    );

    expect(screen.getByTestId('custom-child')).toBeInTheDocument();
    expect(screen.queryByText('Send Feedback')).not.toBeInTheDocument();
  });

  it('should open modal on click', async () => {
    renderWithProviders(<FeedbackButton />);

    const button = screen.getByRole('button');
    expect(screen.queryByTestId('feedback-modal')).not.toBeInTheDocument();

    fireEvent.click(button);

    expect(screen.getByTestId('feedback-modal')).toBeInTheDocument();
  });

  it('should pass type prop to modal', async () => {
    renderWithProviders(<FeedbackButton type="issue" />);

    fireEvent.click(screen.getByRole('button'));

    const modal = screen.getByTestId('feedback-modal');
    expect(modal).toHaveAttribute('data-type', 'issue');
  });

  it('should pass productInterest to modal', async () => {
    renderWithProviders(
      <FeedbackButton type="waitlist" productInterest="creator_tier" />
    );

    fireEvent.click(screen.getByRole('button'));

    const modal = screen.getByTestId('feedback-modal');
    expect(modal).toHaveAttribute('data-product', 'creator_tier');
  });

  it('should apply variant prop to button', () => {
    renderWithProviders(<FeedbackButton variant="outline" />);

    const button = screen.getByRole('button');
    // Check that variant class is applied (button should have outline styling)
    expect(button.className).toMatch(/outline|border/i);
  });

  it('should apply size prop to button', () => {
    renderWithProviders(<FeedbackButton size="sm" />);

    const button = screen.getByRole('button');
    expect(button).toBeInTheDocument();
    // Button should be rendered with sm size
  });

  it('should apply className prop', () => {
    renderWithProviders(<FeedbackButton className="custom-class" />);

    const button = screen.getByRole('button');
    expect(button).toHaveClass('custom-class');
  });

  it('should render icon-only button with size="icon"', () => {
    renderWithProviders(
      <FeedbackButton size="icon" variant="ghost">
        <svg data-testid="icon" />
      </FeedbackButton>
    );

    const button = screen.getByRole('button');
    expect(screen.getByTestId('icon')).toBeInTheDocument();
    expect(screen.queryByText('Send Feedback')).not.toBeInTheDocument();
  });

  it('should default type to "feedback"', async () => {
    renderWithProviders(<FeedbackButton />);

    fireEvent.click(screen.getByRole('button'));

    const modal = screen.getByTestId('feedback-modal');
    expect(modal).toHaveAttribute('data-type', 'feedback');
  });

  it('should support different feedback types', async () => {
    const types = ['feedback', 'newsletter', 'waitlist', 'contact', 'issue'] as const;

    for (const type of types) {
      const { unmount } = renderWithProviders(<FeedbackButton type={type} />);

      fireEvent.click(screen.getByRole('button'));

      const modal = screen.getByTestId('feedback-modal');
      expect(modal).toHaveAttribute('data-type', type);

      unmount();
    }
  });
});
