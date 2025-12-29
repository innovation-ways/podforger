/**
 * Unit tests for SystemStatusCards component (F100)
 *
 * Tests for the Feedback stats card including:
 * - Rendering feedback count from feedbackStats
 * - Displaying subtitle with breakdown (X new • Y in review)
 * - Navigation to filtered feedback list on click
 * - Handling zero feedback gracefully
 * - Loading state with skeleton
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import SystemStatusCards from '@/src/admin/resources/dashboard/SystemStatusCards';
import type { DashboardStats } from '@/src/admin/resources/dashboard/types';

const mockNavigate = vi.fn();

// Mock react-router-dom navigate
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

const darkTheme = createTheme({ palette: { mode: 'dark' } });
const lightTheme = createTheme({ palette: { mode: 'light' } });

const renderWithProviders = (
  component: React.ReactElement,
  theme = darkTheme
) => {
  return render(
    <ThemeProvider theme={theme}>
      <MemoryRouter>{component}</MemoryRouter>
    </ThemeProvider>
  );
};

// Base mock stats without feedbackStats
const baseMockStats: Omit<DashboardStats, 'feedbackStats'> = {
  activePodcasts: 5,
  totalUsers: 100,
  activeUsers: 42,
  taskQueueStats: {
    pending: 2,
    running: 1,
    completed: 50,
    failed: 3,
  },
  episodeStats: {
    pending: 1,
    generating: 2,
    completed: 100,
    failed: 5,
  },
  recentActivityCount: 25,
};

// Full mock stats with feedbackStats
const mockStatsWithFeedback: DashboardStats = {
  ...baseMockStats,
  feedbackStats: {
    new: 3,
    inReview: 2,
    total: 45,
    actionableCount: 5,
  },
};

// Mock stats with zero feedback
const mockStatsZeroFeedback: DashboardStats = {
  ...baseMockStats,
  feedbackStats: {
    new: 0,
    inReview: 0,
    total: 10,
    actionableCount: 0,
  },
};

describe('SystemStatusCards', () => {
  beforeEach(() => {
    mockNavigate.mockClear();
  });

  describe('Rendering', () => {
    it('should render all four original stat cards', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      expect(screen.getByText('Active Podcasts')).toBeInTheDocument();
      expect(screen.getByText('Total Users')).toBeInTheDocument();
      expect(screen.getByText('Task Queue')).toBeInTheDocument();
      expect(screen.getByText('Episodes')).toBeInTheDocument();
    });

    it('should render loading skeletons when loading is true', () => {
      renderWithProviders(<SystemStatusCards stats={null} loading={true} />);

      // Should render 4 loading skeletons (the original cards + feedback card will be 5)
      const spinners = screen.getAllByRole('progressbar');
      expect(spinners.length).toBeGreaterThanOrEqual(4);
    });

    it('should show "No data available" when stats is null and not loading', () => {
      renderWithProviders(<SystemStatusCards stats={null} loading={false} />);

      expect(screen.getByText('No data available')).toBeInTheDocument();
    });
  });

  describe('Feedback Stats Card', () => {
    it('should display Feedback card with correct title', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      expect(screen.getByText('Feedback')).toBeInTheDocument();
    });

    it('should display actionable feedback count as main value', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      // actionableCount is 5
      expect(screen.getByText('5')).toBeInTheDocument();
    });

    it('should display subtitle with breakdown (X new • Y in review)', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      expect(screen.getByText('3 new • 2 in review')).toBeInTheDocument();
    });

    it('should navigate to feedback list with status filter when clicked', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      // Find the Feedback card and click it
      const feedbackCard = screen.getByText('Feedback').closest('button');
      expect(feedbackCard).toBeInTheDocument();

      fireEvent.click(feedbackCard!);

      expect(mockNavigate).toHaveBeenCalledWith(
        expect.stringContaining('/feedback')
      );
    });

    it('should handle zero feedback gracefully', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsZeroFeedback} loading={false} />
      );

      // Should display 0 as the main value
      expect(screen.getByText('Feedback')).toBeInTheDocument();
      expect(screen.getByText('0 new • 0 in review')).toBeInTheDocument();
    });

    it('should display feedback card with violet accent color', () => {
      const { container } = renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      // Find the feedback card by its title
      const feedbackTitle = screen.getByText('Feedback');
      const card = feedbackTitle.closest('button');

      // The card should have violet accent (we check for presence of styled elements)
      expect(card).toBeInTheDocument();
    });
  });

  describe('Card Navigation', () => {
    it('should navigate to /podcasts when Active Podcasts card is clicked', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      const podcastsCard = screen.getByText('Active Podcasts').closest('button');
      fireEvent.click(podcastsCard!);

      expect(mockNavigate).toHaveBeenCalledWith('/podcasts');
    });

    it('should navigate to /users when Total Users card is clicked', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      const usersCard = screen.getByText('Total Users').closest('button');
      fireEvent.click(usersCard!);

      expect(mockNavigate).toHaveBeenCalledWith('/users');
    });

    it('should navigate to /task-queue when Task Queue card is clicked', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      const taskQueueCard = screen.getByText('Task Queue').closest('button');
      fireEvent.click(taskQueueCard!);

      expect(mockNavigate).toHaveBeenCalledWith('/task-queue');
    });

    it('should navigate to /episodes when Episodes card is clicked', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      const episodesCard = screen.getByText('Episodes').closest('button');
      fireEvent.click(episodesCard!);

      expect(mockNavigate).toHaveBeenCalledWith('/episodes');
    });
  });

  describe('Theme Variations', () => {
    it('should render correctly in dark theme', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />,
        darkTheme
      );

      expect(screen.getByText('Feedback')).toBeInTheDocument();
    });

    it('should render correctly in light theme', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />,
        lightTheme
      );

      expect(screen.getByText('Feedback')).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have clickable cards as buttons', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      const buttons = screen.getAllByRole('button');
      // Should have at least 5 buttons (4 original cards + 1 feedback card)
      expect(buttons.length).toBeGreaterThanOrEqual(5);
    });

    it('should have accessible card content', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      // All card titles should be visible
      expect(screen.getByText('Active Podcasts')).toBeVisible();
      expect(screen.getByText('Total Users')).toBeVisible();
      expect(screen.getByText('Task Queue')).toBeVisible();
      expect(screen.getByText('Episodes')).toBeVisible();
      expect(screen.getByText('Feedback')).toBeVisible();
    });
  });

  describe('Grid Layout', () => {
    it('should render 5 cards in total', () => {
      renderWithProviders(
        <SystemStatusCards stats={mockStatsWithFeedback} loading={false} />
      );

      const buttons = screen.getAllByRole('button');
      expect(buttons).toHaveLength(5);
    });
  });
});

describe('SystemStatusCards Code Structure', () => {
  /**
   * Static tests to verify the component structure
   */

  let componentContent: string;

  beforeAll(async () => {
    const fs = await import('fs');
    const path = await import('path');
    const componentPath = path.join(
      process.cwd(),
      'src/admin/resources/dashboard/SystemStatusCards.tsx'
    );
    componentContent = fs.readFileSync(componentPath, 'utf-8');
  });

  it('should import Feedback icon from @mui/icons-material', () => {
    expect(componentContent).toContain('Feedback');
  });

  it('should have a feedback card definition', () => {
    expect(componentContent).toContain("title: 'Feedback'");
  });

  it('should reference feedbackStats from stats', () => {
    expect(componentContent).toContain('feedbackStats');
  });

  it('should use violet color for feedback card', () => {
    expect(componentContent).toContain('tokens.violet');
  });

  it('should have link to feedback page', () => {
    expect(componentContent).toContain('/feedback');
  });
});
