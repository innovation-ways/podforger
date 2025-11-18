/**
 * Tests for DowngradeDialog component
 * Coverage target: 80%+
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { DowngradeDialog } from '@/components/tier/DowngradeDialog';
import { useDowngradePreview } from '@/hooks/useTierData';
import { useRouter } from 'next/navigation';

vi.mock('@/hooks/useTierData');
vi.mock('next/navigation');

describe('DowngradeDialog', () => {
  const mockPush = vi.fn();
  const mockOnClose = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(useRouter).mockReturnValue({
      push: mockPush,
    } as any);
  });

  it('does not render when isOpen is false', () => {
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: null,
      isLoading: false,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={false} onClose={mockOnClose} />);
    expect(screen.queryByText(/Confirm Downgrade/i)).not.toBeInTheDocument();
  });

  it('renders when isOpen is true', () => {
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: {
        total_affected: 0,
        affected_podcasts: [],
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={true} onClose={mockOnClose} />);
    expect(screen.getByText(/Confirm Downgrade to Free Tier/i)).toBeInTheDocument();
  });

  it('shows loading state while fetching preview', () => {
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: null,
      isLoading: true,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={true} onClose={mockOnClose} />);
    const skeletons = document.querySelectorAll('.animate-pulse');
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it('displays affected podcasts when present', () => {
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: {
        total_affected: 2,
        affected_podcasts: [
          { id: '1', name: 'Podcast 1', will_be_unpublished: false },
          { id: '2', name: 'Podcast 2', will_be_unpublished: true },
        ],
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={true} onClose={mockOnClose} />);
    expect(screen.getByText('Podcast 1')).toBeInTheDocument();
    expect(screen.getByText('Podcast 2')).toBeInTheDocument();
    expect(screen.getByText('Will Unpublish')).toBeInTheDocument();
  });

  it('shows no-impact message when no podcasts affected', () => {
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: {
        total_affected: 0,
        affected_podcasts: [],
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={true} onClose={mockOnClose} />);
    expect(
      screen.getByText(/3 or fewer podcasts, so no podcasts will be affected/i)
    ).toBeInTheDocument();
  });

  it('displays feature loss list', () => {
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: {
        total_affected: 0,
        affected_podcasts: [],
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={true} onClose={mockOnClose} />);
    expect(screen.getByText(/You will lose access to:/i)).toBeInTheDocument();
    expect(screen.getByText(/Public Publishing/i)).toBeInTheDocument();
    expect(screen.getByText(/Advanced Analytics/i)).toBeInTheDocument();
  });

  it('calls onClose when Keep Pro is clicked', async () => {
    const user = userEvent.setup();
    vi.mocked(useDowngradePreview).mockReturnValue({
      preview: { total_affected: 0, affected_podcasts: [] },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<DowngradeDialog isOpen={true} onClose={mockOnClose} />);
    const keepButton = screen.getByRole('button', { name: /keep pro/i });
    
    await user.click(keepButton);

    expect(mockOnClose).toHaveBeenCalled();
  });
});
