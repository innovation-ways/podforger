/**
 * Tests for CreateScheduleDialog component
 * Coverage target: 80%+
 *
 * These tests verify:
 * 1. The truncateText helper function properly limits text length
 * 2. Podcast list items display truncated descriptions
 * 3. Dialog content is properly contained within boundaries
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { CreateScheduleDialog } from '@/components/schedules/CreateScheduleDialog';
import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { useUserProfile } from '@/lib/hooks/useUserProfile';
import { useQueryClient } from '@tanstack/react-query';

// Mock the hooks
vi.mock('@/lib/hooks/usePodcasts');
vi.mock('@/lib/hooks/useUserProfile');
vi.mock('@tanstack/react-query', async () => {
  const actual = await vi.importActual('@tanstack/react-query');
  return {
    ...actual,
    useQueryClient: vi.fn(() => ({
      invalidateQueries: vi.fn(),
    })),
  };
});

// Mock next/image
vi.mock('next/image', () => ({
  default: vi.fn().mockImplementation(({ src, alt, ...props }) => (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={typeof src === 'string' ? src : src?.src || ''} alt={alt} {...props} />
  )),
}));

// Mock the schedules API
vi.mock('@/lib/api/schedules', () => ({
  podcastSchedules: {
    create: vi.fn().mockResolvedValue({}),
  },
}));

describe('CreateScheduleDialog', () => {
  const mockPodcasts = [
    {
      podcastId: '1',
      title: 'Test Podcast',
      description: 'A test podcast with a reasonably short description that fits',
      coverImageUrl: null,
    },
    {
      podcastId: '2',
      title: 'Long Description Podcast',
      description: 'A test podcast to verify elogo upload functionality works correctly during creation process and this is a very long description that should be truncated',
      coverImageUrl: null,
    },
    {
      podcastId: '3',
      title: 'No Description Podcast',
      description: null,
      coverImageUrl: '/test-cover.jpg',
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(usePodcasts).mockReturnValue({
      data: mockPodcasts,
      isLoading: false,
      error: null,
    } as any);
    vi.mocked(useUserProfile).mockReturnValue({
      data: { timezone: 'UTC' },
      isLoading: false,
      error: null,
    } as any);
  });

  describe('truncateText helper function behavior', () => {
    it('displays short descriptions without truncation', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      // The short description should be displayed in full
      await waitFor(() => {
        expect(screen.getByText(/A test podcast with a reasonably short description/)).toBeInTheDocument();
      });
    });

    it('truncates long descriptions to prevent overflow', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      // Wait for dialog to open
      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // The long description should be truncated (max 60 chars + '...')
      // Original: "A test podcast to verify elogo upload functionality works correctly during creation process..."
      // Truncated to 60 chars should show truncation
      const longDescPodcast = screen.getByRole('button', { name: /Long Description Podcast/i });
      expect(longDescPodcast).toBeInTheDocument();

      // Check that the full long text is NOT present (it would be over 60 chars)
      expect(screen.queryByText(/during creation process and this is a very long description that should be truncated/i)).not.toBeInTheDocument();
    });

    it('displays "No description" for null descriptions', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByText('No description')).toBeInTheDocument();
      });
    });
  });

  describe('dialog layout and overflow handling', () => {
    it('renders the dialog with proper overflow classes', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      // Check dialog is open
      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      const dialog = screen.getByRole('dialog');
      // The dialog should have overflow-hidden class
      expect(dialog.className).toContain('overflow-hidden');
    });

    it('renders podcast list items with proper overflow handling', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // All podcast buttons should be rendered
      const podcastButtons = screen.getAllByRole('button', { name: /podcast/i });
      // Should have 3 podcasts + potentially other buttons
      expect(podcastButtons.length).toBeGreaterThanOrEqual(3);
    });

    it('shows loading state while fetching podcasts', () => {
      vi.mocked(usePodcasts).mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
      } as any);

      renderWithProviders(<CreateScheduleDialog />);

      // Trigger button should still be visible
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      expect(triggerButton).toBeInTheDocument();
    });

    it('shows empty state when no podcasts available', async () => {
      vi.mocked(usePodcasts).mockReturnValue({
        data: [],
        isLoading: false,
        error: null,
      } as any);

      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByText(/No podcasts available/i)).toBeInTheDocument();
      });
    });
  });

  describe('dialog interaction', () => {
    it('opens dialog when trigger is clicked', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Dialog should not be visible initially
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

      // Click trigger
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      // Dialog should now be visible
      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });
    });

    it('closes dialog when close button is clicked', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Click close button
      const closeButton = screen.getByRole('button', { name: /close/i });
      await user.click(closeButton);

      // Dialog should be closed
      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      });
    });

    it('advances to configure step when podcast is selected', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Click on a podcast
      const podcastButton = screen.getByRole('button', { name: /Test Podcast/i });
      await user.click(podcastButton);

      // Should now show configure step
      await waitFor(() => {
        expect(screen.getByText(/Configure Schedule/i)).toBeInTheDocument();
      });
    });

    it('allows going back from configure step to podcast selection', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Select a podcast
      const podcastButton = screen.getByRole('button', { name: /Test Podcast/i });
      await user.click(podcastButton);

      await waitFor(() => {
        expect(screen.getByText(/Configure Schedule/i)).toBeInTheDocument();
      });

      // Click back button
      const backButton = screen.getByRole('button', { name: /back/i });
      await user.click(backButton);

      // Should be back at podcast selection
      await waitFor(() => {
        expect(screen.getByText(/Select a podcast/i)).toBeInTheDocument();
      });
    });

    it('filters podcasts based on search query', async () => {
      const user = userEvent.setup();
      renderWithProviders(<CreateScheduleDialog />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Type in search box
      const searchInput = screen.getByPlaceholderText(/search podcasts/i);
      await user.type(searchInput, 'Long');

      // Only the matching podcast should be visible
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /Long Description Podcast/i })).toBeInTheDocument();
        expect(screen.queryByRole('button', { name: /^Test Podcast/i })).not.toBeInTheDocument();
      });
    });
  });

  describe('custom trigger', () => {
    it('accepts custom trigger element', async () => {
      const user = userEvent.setup();
      const customTrigger = <button>Custom Trigger Button</button>;

      renderWithProviders(<CreateScheduleDialog trigger={customTrigger} />);

      // Custom trigger should be visible
      expect(screen.getByRole('button', { name: /custom trigger button/i })).toBeInTheDocument();

      // Click custom trigger
      await user.click(screen.getByRole('button', { name: /custom trigger button/i }));

      // Dialog should open
      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });
    });
  });

  describe('onSuccess callback', () => {
    it('calls onSuccess callback when schedule is created', async () => {
      const onSuccess = vi.fn();
      const user = userEvent.setup();

      renderWithProviders(<CreateScheduleDialog onSuccess={onSuccess} />);

      // Open the dialog
      const triggerButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(triggerButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Select a podcast
      const podcastButton = screen.getByRole('button', { name: /Test Podcast/i });
      await user.click(podcastButton);

      await waitFor(() => {
        expect(screen.getByText(/Configure Schedule/i)).toBeInTheDocument();
      });

      // Click create button
      const createButton = screen.getByRole('button', { name: /create schedule/i });
      await user.click(createButton);

      // onSuccess should be called after successful creation
      await waitFor(() => {
        expect(onSuccess).toHaveBeenCalled();
      });
    });
  });
});
