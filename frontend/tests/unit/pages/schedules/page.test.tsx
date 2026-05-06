/**
 * Schedules Dashboard Page Tests
 * Tests for the schedules page including podcast cover image error handling
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';

// Mock the hooks and utilities
vi.mock('@/lib/hooks/useSchedules', () => ({
  useAllUserSchedules: vi.fn(),
}));

vi.mock('@/lib/api/schedules', () => ({
  podcastSchedules: {
    deactivate: vi.fn(),
    resume: vi.fn(),
    trigger: vi.fn(),
  },
}));

vi.mock('@/lib/utils/cover-image', () => ({
  getCoverImageUrl: vi.fn(),
}));

vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href, ...props }: { children: React.ReactNode; href: string }) => (
    React.createElement('a', { href, ...props }, children)
  ),
}));

// Mock next/image with onError support
vi.mock('next/image', () => ({
  default: (props: {
    src: string;
    alt: string;
    width?: number;
    height?: number;
    className?: string;
    onError?: () => void;
    unoptimized?: boolean;
  }) => {
    const imgProps = {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'podcast-cover-image',
      onError: props.onError,
    };
    return React.createElement('img', imgProps);
  },
}));

// Mock lucide-react icons
vi.mock('lucide-react', () => {
  const iconNames = [
    'Calendar',
    'Clock',
    'Play',
    'Pause',
    'AlertTriangle',
    'Loader2',
    'Settings',
    'Filter',
    'LayoutGrid',
    'List',
    'Mic',
    'Zap',
  ];
  const icons: Record<string, React.ComponentType<{ className?: string; style?: React.CSSProperties }>> = {};
  iconNames.forEach((name) => {
    icons[name] = ({ className, style }: { className?: string; style?: React.CSSProperties }) =>
      React.createElement('svg', { 'data-testid': `icon-${name.toLowerCase()}`, className, style });
  });
  return icons;
});

// Mock UI components
vi.mock('@/components/ui/button', () => ({
  Button: ({ children, onClick, ...props }: { children: React.ReactNode; onClick?: () => void }) =>
    React.createElement('button', { onClick, ...props }, children),
}));

vi.mock('@/components/ui/card', () => ({
  Card: ({ children, ...props }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'card', ...props }, children),
  CardHeader: ({ children }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'card-header' }, children),
  CardContent: ({ children }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'card-content' }, children),
  CardTitle: ({ children }: { children: React.ReactNode }) =>
    React.createElement('h3', { 'data-testid': 'card-title' }, children),
  CardDescription: ({ children }: { children: React.ReactNode }) =>
    React.createElement('p', { 'data-testid': 'card-description' }, children),
}));

vi.mock('@/components/ui/badge', () => ({
  Badge: ({ children }: { children: React.ReactNode }) =>
    React.createElement('span', { 'data-testid': 'badge' }, children),
}));

vi.mock('@/components/ui/skeleton', () => ({
  Skeleton: () => React.createElement('div', { 'data-testid': 'skeleton' }),
}));

vi.mock('@/components/ui/select', () => ({
  Select: ({ children }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'select' }, children),
  SelectTrigger: ({ children }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'select-trigger' }, children),
  SelectValue: () => React.createElement('div', { 'data-testid': 'select-value' }),
  SelectContent: ({ children }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'select-content' }, children),
  SelectItem: ({ children }: { children: React.ReactNode }) =>
    React.createElement('div', { 'data-testid': 'select-item' }, children),
}));

vi.mock('@/components/schedules', () => ({
  ScheduleStatusBadge: () => React.createElement('span', { 'data-testid': 'schedule-status-badge' }),
  CreateScheduleDialog: () => React.createElement('button', { 'data-testid': 'create-schedule-dialog' }),
}));

vi.mock('@/components/schedules/CronPresetSelect', () => ({
  cronToHuman: (expr: string) => `Human: ${expr}`,
}));

// ============================================================================
// Tests
// ============================================================================

import SchedulesDashboardPage from '@/app/(dashboard)/dashboard/schedules/page';
import { useAllUserSchedules } from '@/lib/hooks/useSchedules';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import type { UserScheduleWithPodcast } from '@/lib/api/schedules';

describe('SchedulesDashboardPage', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    });
    vi.clearAllMocks();
  });

  describe('PodcastCoverImage Error Handling', () => {
    it('should display default logo when cover URL is null', () => {
      const mockSchedules: UserScheduleWithPodcast[] = [
        {
          scheduleId: 1,
          taskType: 'episode_generation',
          cronExpression: '0 9 * * *',
          description: 'Daily schedule',
          isActive: true,
          nextRun: new Date().toISOString(),
          lastRun: null,
          runCount: 0,
          createdAt: new Date().toISOString(),
          pauseReason: null,
          lastErrorMessage: null,
          consecutiveFailures: 0,
          userTimezone: 'UTC',
          podcastId: 1,
          podcastTitle: 'Test Podcast',
          podcastCoverUrl: null, // No cover URL
        },
      ];

      (useAllUserSchedules as ReturnType<typeof vi.fn>).mockReturnValue({
        data: mockSchedules,
        isLoading: false,
        error: null,
      });

      (getCoverImageUrl as ReturnType<typeof vi.fn>).mockReturnValue(null);

      render(
        <QueryClientProvider client={queryClient}>
          <SchedulesDashboardPage />
        </QueryClientProvider>
      );

      // Should show fallback icon (Mic icon)
      const micIcon = screen.getByTestId('icon-mic');
      expect(micIcon).toBeInTheDocument();
    });

    it('should display custom logo when cover URL is valid and loads successfully', () => {
      const mockSchedules: UserScheduleWithPodcast[] = [
        {
          scheduleId: 1,
          taskType: 'episode_generation',
          cronExpression: '0 9 * * *',
          description: 'Daily schedule',
          isActive: true,
          nextRun: new Date().toISOString(),
          lastRun: null,
          runCount: 0,
          createdAt: new Date().toISOString(),
          pauseReason: null,
          lastErrorMessage: null,
          consecutiveFailures: 0,
          userTimezone: 'UTC',
          podcastId: 1,
          podcastTitle: 'Test Podcast',
          podcastCoverUrl: '/api/v1/podcasts/1/cover',
        },
      ];

      (useAllUserSchedules as ReturnType<typeof vi.fn>).mockReturnValue({
        data: mockSchedules,
        isLoading: false,
        error: null,
      });

      (getCoverImageUrl as ReturnType<typeof vi.fn>).mockReturnValue('/api/podcasts/1/cover');

      render(
        <QueryClientProvider client={queryClient}>
          <SchedulesDashboardPage />
        </QueryClientProvider>
      );

      // Should show the image
      const image = screen.getByTestId('podcast-cover-image');
      expect(image).toBeInTheDocument();
      expect(image).toHaveAttribute('src', '/api/podcasts/1/cover');
      expect(image).toHaveAttribute('alt', 'Test Podcast');
    });

    it('should fallback to default logo when image fails to load', async () => {
      const mockSchedules: UserScheduleWithPodcast[] = [
        {
          scheduleId: 1,
          taskType: 'episode_generation',
          cronExpression: '0 9 * * *',
          description: 'Daily schedule',
          isActive: true,
          nextRun: new Date().toISOString(),
          lastRun: null,
          runCount: 0,
          createdAt: new Date().toISOString(),
          pauseReason: null,
          lastErrorMessage: null,
          consecutiveFailures: 0,
          userTimezone: 'UTC',
          podcastId: 1,
          podcastTitle: 'Test Podcast',
          podcastCoverUrl: '/api/v1/podcasts/1/cover',
        },
      ];

      (useAllUserSchedules as ReturnType<typeof vi.fn>).mockReturnValue({
        data: mockSchedules,
        isLoading: false,
        error: null,
      });

      (getCoverImageUrl as ReturnType<typeof vi.fn>).mockReturnValue('/api/podcasts/1/cover');

      const { container } = render(
        <QueryClientProvider client={queryClient}>
          <SchedulesDashboardPage />
        </QueryClientProvider>
      );

      // Initially should show the image
      let image = screen.getByTestId('podcast-cover-image');
      expect(image).toBeInTheDocument();

      // Trigger the onError callback to simulate image load failure
      const onErrorCallback = (image as HTMLImageElement).onerror;
      if (onErrorCallback) {
        (onErrorCallback as (this: GlobalEventHandlers, ev: Event) => unknown).call(image, new Event('error'));
      }

      // After error, should show fallback (Mic icon)
      await waitFor(() => {
        const micIcon = screen.getByTestId('icon-mic');
        expect(micIcon).toBeInTheDocument();
      });
    });

    it('should display different logos for multiple podcasts correctly', () => {
      const mockSchedules: UserScheduleWithPodcast[] = [
        {
          scheduleId: 1,
          taskType: 'episode_generation',
          cronExpression: '0 9 * * *',
          description: 'Schedule 1',
          isActive: true,
          nextRun: new Date().toISOString(),
          lastRun: null,
          runCount: 0,
          createdAt: new Date().toISOString(),
          pauseReason: null,
          lastErrorMessage: null,
          consecutiveFailures: 0,
          userTimezone: 'UTC',
          podcastId: 1,
          podcastTitle: 'Podcast With Logo',
          podcastCoverUrl: '/api/v1/podcasts/1/cover',
        },
        {
          scheduleId: 2,
          taskType: 'episode_generation',
          cronExpression: '0 10 * * *',
          description: 'Schedule 2',
          isActive: true,
          nextRun: new Date().toISOString(),
          lastRun: null,
          runCount: 0,
          createdAt: new Date().toISOString(),
          pauseReason: null,
          lastErrorMessage: null,
          consecutiveFailures: 0,
          userTimezone: 'UTC',
          podcastId: 2,
          podcastTitle: 'Podcast Without Logo',
          podcastCoverUrl: null, // No custom logo
        },
      ];

      (useAllUserSchedules as ReturnType<typeof vi.fn>).mockReturnValue({
        data: mockSchedules,
        isLoading: false,
        error: null,
      });

      (getCoverImageUrl as ReturnType<typeof vi.fn>).mockImplementation((url) => {
        if (url === '/api/v1/podcasts/1/cover') return '/api/podcasts/1/cover';
        return null;
      });

      render(
        <QueryClientProvider client={queryClient}>
          <SchedulesDashboardPage />
        </QueryClientProvider>
      );

      // Should show one custom image
      const images = screen.getAllByTestId('podcast-cover-image');
      expect(images).toHaveLength(1);
      expect(images[0]).toHaveAttribute('src', '/api/podcasts/1/cover');

      // Should show one fallback icon
      const micIcons = screen.getAllByTestId('icon-mic');
      expect(micIcons.length).toBeGreaterThan(0);
    });
  });

  describe('Loading and Error States', () => {
    it('should display loading skeletons when data is loading', () => {
      (useAllUserSchedules as ReturnType<typeof vi.fn>).mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
      });

      render(
        <QueryClientProvider client={queryClient}>
          <SchedulesDashboardPage />
        </QueryClientProvider>
      );

      const skeletons = screen.getAllByTestId('skeleton');
      expect(skeletons.length).toBeGreaterThan(0);
    });

    it('should display error message when data fetch fails', () => {
      (useAllUserSchedules as ReturnType<typeof vi.fn>).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: new Error('Failed to load schedules'),
      });

      render(
        <QueryClientProvider client={queryClient}>
          <SchedulesDashboardPage />
        </QueryClientProvider>
      );

      expect(screen.getByText('Failed to load schedules')).toBeInTheDocument();
    });
  });
});
