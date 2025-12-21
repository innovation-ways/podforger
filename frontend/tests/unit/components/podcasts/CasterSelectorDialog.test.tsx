/**
 * CasterSelectorDialog Component Tests
 *
 * Tests for the caster selector dialog in podcast edit form:
 * - Dialog open/close functionality
 * - Host mode single selection
 * - Guest mode multiple selection
 * - Search filtering
 * - Max selections limit
 * - Loading and error states
 * - Voice preview functionality
 */

import React from 'react';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi, describe, test, expect, beforeEach, afterEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CasterSelectorDialog } from '@/components/podcasts/CasterSelectorDialog';
import type { CasterReference } from '@/lib/types/wizard';

// Mock framer-motion
vi.mock('framer-motion', () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
    button: ({ children, initial, animate, exit, whileHover, whileTap, ...props }: any) => (
      <button {...props}>{children}</button>
    ),
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: ({ src, alt, onError, ...props }: any) => (
    <img src={src} alt={alt} onError={onError} {...props} />
  ),
}));

// Mock casters API
const mockCastersApi = {
  listReferences: vi.fn(),
  getAvatarUrl: (id: number) => `/api/v1/podcasts/casters/references/${id}/avatar`,
  getVoiceSampleUrl: (id: number) => `/api/casters/${id}/voice-sample`,
};

vi.mock('@/lib/api/wizard-api', () => ({
  castersApi: mockCastersApi,
}));

// Test fixtures
const mockCasters: CasterReference[] = [
  {
    casterRefId: 1,
    casterName: 'Alex Sterling',
    casterBio: 'Veteran tech journalist with over 15 years of experience.',
    personalityTraits: 'Professional, authoritative, trustworthy',
    expertiseAreas: ['Artificial Intelligence', 'Machine Learning'],
    languageCode: 'en',
    voiceProvider: 'vibevoice',
    hasVoiceSample: true,
  },
  {
    casterRefId: 2,
    casterName: 'Dr. William Hayes',
    casterBio: 'Academic researcher specializing in quantum computing.',
    personalityTraits: 'Methodical, insightful, analytical',
    expertiseAreas: ['Quantum Computing', 'Physics'],
    languageCode: 'en',
    voiceProvider: 'vibevoice',
    hasVoiceSample: true,
  },
  {
    casterRefId: 3,
    casterName: 'Sarah Chen',
    casterBio: 'Startup founder and tech entrepreneur.',
    personalityTraits: 'Energetic, innovative, direct',
    expertiseAreas: ['Entrepreneurship', 'Startups'],
    languageCode: 'en',
    voiceProvider: 'vibevoice',
    hasVoiceSample: false,
  },
  {
    casterRefId: 4,
    casterName: 'Marcus Johnson',
    casterBio: 'Cybersecurity expert and consultant.',
    personalityTraits: 'Cautious, thorough, practical',
    expertiseAreas: ['Cybersecurity', 'Data Privacy'],
    languageCode: 'en',
    voiceProvider: 'vibevoice',
    hasVoiceSample: true,
  },
];

// Helper to create QueryClient wrapper
const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('CasterSelectorDialog', () => {
  const mockOnOpenChange = vi.fn();
  const mockOnSelect = vi.fn();
  const mockOnToggle = vi.fn();
  const mockOnConfirm = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    mockCastersApi.listReferences.mockResolvedValue({ casters: mockCasters });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('Dialog Behavior', () => {
    test('should render dialog when open is true', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Select Host')).toBeInTheDocument();
      });
    });

    test('should not render content when open is false', () => {
      render(
        <CasterSelectorDialog
          open={false}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.queryByText('Select Host')).not.toBeInTheDocument();
    });

    test('should show correct title for host mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Select Host')).toBeInTheDocument();
        expect(screen.getByText('Choose the main voice for your podcast')).toBeInTheDocument();
      });
    });

    test('should show correct title for guest mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
          maxSelections={10}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Select Guests')).toBeInTheDocument();
        expect(screen.getByText('Select up to 10 guest casters')).toBeInTheDocument();
      });
    });
  });

  describe('Loading State', () => {
    test('should show loading spinner while fetching casters', async () => {
      // Make the API hang
      mockCastersApi.listReferences.mockImplementation(
        () => new Promise(() => {})
      );

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Loading casters...')).toBeInTheDocument();
      });
    });
  });

  describe('Error State', () => {
    test('should show error message when fetch fails', async () => {
      mockCastersApi.listReferences.mockRejectedValue(new Error('Network error'));

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Failed to load casters')).toBeInTheDocument();
        expect(screen.getByText('Please try again later')).toBeInTheDocument();
      });
    });
  });

  describe('Host Mode Selection', () => {
    test('should display all available casters', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
        expect(screen.getByText('Dr. William Hayes')).toBeInTheDocument();
        expect(screen.getByText('Sarah Chen')).toBeInTheDocument();
        expect(screen.getByText('Marcus Johnson')).toBeInTheDocument();
      });
    });

    test('should call onSelect and close dialog when caster is clicked in host mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      // Find and click the Alex Sterling card
      const alexCard = screen.getByText('Alex Sterling').closest('button');
      if (alexCard) {
        fireEvent.click(alexCard);
      }

      expect(mockOnSelect).toHaveBeenCalledWith(1);
      expect(mockOnOpenChange).toHaveBeenCalledWith(false);
    });

    test('should highlight currently selected caster', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          selectedId={1}
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      // The selected card should have special styling
      const alexCard = screen.getByText('Alex Sterling').closest('button');
      expect(alexCard).toHaveClass('border-primary');
    });
  });

  describe('Guest Mode Selection', () => {
    test('should show selection counter badge', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1, 2]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
          maxSelections={10}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('2/10 selected')).toBeInTheDocument();
      });
    });

    test('should call onToggle when caster is clicked in guest mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const alexCard = screen.getByText('Alex Sterling').closest('button');
      if (alexCard) {
        fireEvent.click(alexCard);
      }

      expect(mockOnToggle).toHaveBeenCalledWith(1);
    });

    test('should NOT close dialog when caster is clicked in guest mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const alexCard = screen.getByText('Alex Sterling').closest('button');
      if (alexCard) {
        fireEvent.click(alexCard);
      }

      // Should NOT close in guest mode
      expect(mockOnOpenChange).not.toHaveBeenCalledWith(false);
    });

    test('should show confirm button in guest mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
          onConfirm={mockOnConfirm}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Confirm Selection')).toBeInTheDocument();
      });
    });

    test('should call onConfirm and close when confirm button is clicked', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1, 2]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
          onConfirm={mockOnConfirm}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Confirm Selection')).toBeInTheDocument();
      });

      fireEvent.click(screen.getByText('Confirm Selection'));

      expect(mockOnConfirm).toHaveBeenCalled();
      expect(mockOnOpenChange).toHaveBeenCalledWith(false);
    });

    test('should show cancel button in guest mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Cancel')).toBeInTheDocument();
      });
    });

    test('should close dialog when cancel is clicked', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Cancel')).toBeInTheDocument();
      });

      fireEvent.click(screen.getByText('Cancel'));

      expect(mockOnOpenChange).toHaveBeenCalledWith(false);
    });

    test('should disable unselected casters when max reached', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1, 2]}
          maxSelections={2}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Sarah Chen')).toBeInTheDocument();
      });

      // Sarah Chen (not selected) should be disabled
      const sarahCard = screen.getByText('Sarah Chen').closest('button');
      expect(sarahCard).toHaveAttribute('disabled');
    });

    test('should NOT disable selected casters when max reached', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1, 2]}
          maxSelections={2}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      // Alex Sterling (selected) should NOT be disabled
      const alexCard = screen.getByText('Alex Sterling').closest('button');
      expect(alexCard).not.toHaveAttribute('disabled');
    });
  });

  describe('Exclude IDs', () => {
    test('should not show excluded casters', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          excludeIds={[1]} // Exclude Alex Sterling
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Dr. William Hayes')).toBeInTheDocument();
      });

      expect(screen.queryByText('Alex Sterling')).not.toBeInTheDocument();
    });
  });

  describe('Search Filtering', () => {
    test('should filter casters by name', async () => {
      const user = userEvent.setup();

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('Search by name, expertise, or personality...');
      await user.type(searchInput, 'Alex');

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
        expect(screen.queryByText('Dr. William Hayes')).not.toBeInTheDocument();
        expect(screen.queryByText('Sarah Chen')).not.toBeInTheDocument();
      });
    });

    test('should filter casters by expertise', async () => {
      const user = userEvent.setup();

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('Search by name, expertise, or personality...');
      await user.type(searchInput, 'Quantum');

      await waitFor(() => {
        expect(screen.getByText('Dr. William Hayes')).toBeInTheDocument();
        expect(screen.queryByText('Alex Sterling')).not.toBeInTheDocument();
      });
    });

    test('should filter casters by personality traits', async () => {
      const user = userEvent.setup();

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('Search by name, expertise, or personality...');
      await user.type(searchInput, 'innovative');

      await waitFor(() => {
        expect(screen.getByText('Sarah Chen')).toBeInTheDocument();
        expect(screen.queryByText('Alex Sterling')).not.toBeInTheDocument();
      });
    });

    test('should show empty state when no results match search', async () => {
      const user = userEvent.setup();

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('Search by name, expertise, or personality...');
      await user.type(searchInput, 'nonexistent');

      await waitFor(() => {
        expect(screen.getByText('No casters match "nonexistent"')).toBeInTheDocument();
      });
    });

    test('should have clear search button when search has value', async () => {
      const user = userEvent.setup();

      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('Search by name, expertise, or personality...');
      await user.type(searchInput, 'test');

      await waitFor(() => {
        // Clear button should be visible
        expect(screen.getByText('Clear search')).toBeInTheDocument();
      });
    });
  });

  describe('Caster Card Display', () => {
    test('should display caster avatar', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        const avatar = screen.getByAltText('Alex Sterling');
        expect(avatar).toBeInTheDocument();
        expect(avatar).toHaveAttribute('src', '/api/v1/podcasts/casters/references/1/avatar');
      });
    });

    test('should display language badge', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        // Should have 'en' badges
        const badges = screen.getAllByText('en');
        expect(badges.length).toBeGreaterThan(0);
      });
    });

    test('should display expertise areas', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Artificial Intelligence')).toBeInTheDocument();
        expect(screen.getByText('Machine Learning')).toBeInTheDocument();
      });
    });

    test('should display personality traits', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="host"
          onSelect={mockOnSelect}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText(/Professional, authoritative, trustworthy/)).toBeInTheDocument();
      });
    });
  });

  describe('Voice Preview Indicator', () => {
    test('should show voice hint in guest mode', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('Click avatar to preview voice')).toBeInTheDocument();
      });
    });
  });

  describe('Guest Selection Count', () => {
    test('should show singular "guest" when 1 selected', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('1 guest selected')).toBeInTheDocument();
      });
    });

    test('should show plural "guests" when multiple selected', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[1, 2]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('2 guests selected')).toBeInTheDocument();
      });
    });

    test('should show "No guests selected" when none selected', async () => {
      render(
        <CasterSelectorDialog
          open={true}
          onOpenChange={mockOnOpenChange}
          mode="guest"
          selectedIds={[]}
          onSelect={mockOnSelect}
          onToggle={mockOnToggle}
        />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(screen.getByText('No guests selected')).toBeInTheDocument();
      });
    });
  });
});
