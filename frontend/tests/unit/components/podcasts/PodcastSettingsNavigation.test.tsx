/**
 * Unit tests for Podcast Settings Page Navigation Fix
 *
 * Tests the back button navigation behavior when accessing podcast settings
 * from different source pages.
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { useRouter, useParams, useSearchParams } from 'next/navigation';
import PodcastSettingsPage from '@/app/(dashboard)/podcasts/[id]/settings/page';

// Mock Next.js navigation hooks
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
  useParams: jest.fn(),
  useSearchParams: jest.fn(),
}));

// Mock usePodcast hook
jest.mock('@/lib/hooks/usePodcasts', () => ({
  usePodcast: jest.fn(),
}));

// Mock ScheduleList component
jest.mock('@/components/schedules', () => ({
  ScheduleList: () => <div data-testid="schedule-list">Schedule List</div>,
}));

describe('Podcast Settings Navigation', () => {
  const mockRouter = {
    push: jest.fn(),
    back: jest.fn(),
  };

  const mockPodcast = {
    id: 9,
    title: 'Innovation Ways Podcast',
    description: 'Test podcast',
    is_active: true,
  };

  beforeEach(() => {
    jest.clearAllMocks();
    (useRouter as jest.Mock).mockReturnValue(mockRouter);
    (useParams as jest.Mock).mockReturnValue({ id: '9' });

    // Mock usePodcast to return test data
    const usePodcast = require('@/lib/hooks/usePodcasts').usePodcast;
    usePodcast.mockReturnValue({
      data: mockPodcast,
      isLoading: false,
      error: null,
    });
  });

  describe('Back Button Navigation', () => {
    it('should navigate to schedules page when from parameter is /dashboard/schedules', async () => {
      // Mock searchParams with from parameter
      const mockSearchParams = new URLSearchParams('tab=schedules&from=/dashboard/schedules');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      render(<PodcastSettingsPage />);

      // Wait for component to render
      await waitFor(() => {
        expect(screen.getByText('Back to Innovation Ways Podcast')).toBeInTheDocument();
      });

      // Click the back button
      const backButton = screen.getByText('Back to Innovation Ways Podcast');
      fireEvent.click(backButton);

      // Verify navigation to schedules page
      expect(mockRouter.push).toHaveBeenCalledWith('/dashboard/schedules');
      expect(mockRouter.push).toHaveBeenCalledTimes(1);
    });

    it('should navigate to podcast details when no from parameter is provided', async () => {
      // Mock searchParams without from parameter
      const mockSearchParams = new URLSearchParams('tab=schedules');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      // Mock document.referrer to not match schedules
      Object.defineProperty(document, 'referrer', {
        value: 'http://localhost:3000/dashboard',
        configurable: true,
      });

      render(<PodcastSettingsPage />);

      await waitFor(() => {
        expect(screen.getByText('Back to Innovation Ways Podcast')).toBeInTheDocument();
      });

      const backButton = screen.getByText('Back to Innovation Ways Podcast');
      fireEvent.click(backButton);

      // Should navigate to podcast details page
      expect(mockRouter.push).toHaveBeenCalledWith('/podcasts/9');
    });

    it('should navigate to schedules page when referrer is schedules page (fallback)', async () => {
      // Mock searchParams without from parameter
      const mockSearchParams = new URLSearchParams('tab=schedules');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      // Mock document.referrer to match schedules
      Object.defineProperty(document, 'referrer', {
        value: 'http://localhost:3000/dashboard/schedules',
        configurable: true,
      });

      render(<PodcastSettingsPage />);

      await waitFor(() => {
        expect(screen.getByText('Back to Innovation Ways Podcast')).toBeInTheDocument();
      });

      const backButton = screen.getByText('Back to Innovation Ways Podcast');
      fireEvent.click(backButton);

      // Should navigate to schedules page based on referrer
      expect(mockRouter.push).toHaveBeenCalledWith('/dashboard/schedules');
    });

    it('should handle custom from parameter correctly', async () => {
      // Test with a custom return path
      const mockSearchParams = new URLSearchParams('tab=schedules&from=/dashboard/podcasts');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      render(<PodcastSettingsPage />);

      await waitFor(() => {
        expect(screen.getByText('Back to Innovation Ways Podcast')).toBeInTheDocument();
      });

      const backButton = screen.getByText('Back to Innovation Ways Podcast');
      fireEvent.click(backButton);

      // Should navigate to the custom from parameter
      expect(mockRouter.push).toHaveBeenCalledWith('/dashboard/podcasts');
    });

    it('should handle invalid referrer URL gracefully', async () => {
      const mockSearchParams = new URLSearchParams('tab=schedules');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      // Mock invalid referrer
      Object.defineProperty(document, 'referrer', {
        value: 'not-a-valid-url',
        configurable: true,
      });

      render(<PodcastSettingsPage />);

      await waitFor(() => {
        expect(screen.getByText('Back to Innovation Ways Podcast')).toBeInTheDocument();
      });

      const backButton = screen.getByText('Back to Innovation Ways Podcast');
      fireEvent.click(backButton);

      // Should fall back to podcast details page
      expect(mockRouter.push).toHaveBeenCalledWith('/podcasts/9');
    });
  });

  describe('Component Rendering', () => {
    it('should render the back button with podcast title', async () => {
      const mockSearchParams = new URLSearchParams('tab=schedules');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      render(<PodcastSettingsPage />);

      await waitFor(() => {
        expect(screen.getByText('Back to Innovation Ways Podcast')).toBeInTheDocument();
      });
    });

    it('should render the schedule list component', async () => {
      const mockSearchParams = new URLSearchParams('tab=schedules');
      (useSearchParams as jest.Mock).mockReturnValue({
        get: (key: string) => mockSearchParams.get(key),
      });

      render(<PodcastSettingsPage />);

      await waitFor(() => {
        expect(screen.getByTestId('schedule-list')).toBeInTheDocument();
      });
    });
  });
});
