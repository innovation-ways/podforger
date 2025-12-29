/**
 * Tests for GenerateConfirmDialog component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { GenerateConfirmDialog } from '@/components/schedules/GenerateConfirmDialog';

describe('GenerateConfirmDialog', () => {
  const defaultProps = {
    podcastTitle: 'Test Podcast',
    onConfirm: vi.fn(),
    onCancel: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders without crashing', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByText('Generate Episode')).toBeInTheDocument();
  });

  it('displays the podcast title in the message', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByText(/Test Podcast/)).toBeInTheDocument();
  });

  it('displays the confirmation message', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByText(/This will use your quota credits/)).toBeInTheDocument();
  });

  it('renders cancel and confirm buttons', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByTestId('cancel-btn')).toBeInTheDocument();
    expect(screen.getByTestId('confirm-btn')).toBeInTheDocument();
  });

  it('calls onCancel when cancel button is clicked', async () => {
    const user = userEvent.setup();
    render(<GenerateConfirmDialog {...defaultProps} />);

    await user.click(screen.getByTestId('cancel-btn'));
    expect(defaultProps.onCancel).toHaveBeenCalledTimes(1);
  });

  it('calls onConfirm when confirm button is clicked', async () => {
    const user = userEvent.setup();
    render(<GenerateConfirmDialog {...defaultProps} />);

    await user.click(screen.getByTestId('confirm-btn'));
    expect(defaultProps.onConfirm).toHaveBeenCalledTimes(1);
  });

  it('calls onCancel when backdrop is clicked', async () => {
    const user = userEvent.setup();
    render(<GenerateConfirmDialog {...defaultProps} />);

    await user.click(screen.getByTestId('dialog-backdrop'));
    expect(defaultProps.onCancel).toHaveBeenCalledTimes(1);
  });

  it('has correct dialog role and aria attributes', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);

    const dialog = screen.getByRole('dialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(dialog).toHaveAttribute('aria-labelledby', 'confirm-dialog-title');
  });

  it('has the correct title element with id', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);

    const title = screen.getByText('Generate Episode');
    expect(title).toHaveAttribute('id', 'confirm-dialog-title');
  });

  it('displays cancel button with correct text', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByText('Cancel')).toBeInTheDocument();
  });

  it('displays confirm button with correct text', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByText('Generate')).toBeInTheDocument();
  });

  it('has data-testid for testing', () => {
    render(<GenerateConfirmDialog {...defaultProps} />);
    expect(screen.getByTestId('generate-confirm-dialog')).toBeInTheDocument();
  });

  it('escapes podcast title properly', () => {
    const propsWithQuotes = {
      ...defaultProps,
      podcastTitle: 'The "Best" Podcast',
    };
    render(<GenerateConfirmDialog {...propsWithQuotes} />);
    expect(screen.getByText(/The "Best" Podcast/)).toBeInTheDocument();
  });
});
