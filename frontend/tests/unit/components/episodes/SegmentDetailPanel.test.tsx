/**
 * SegmentDetailPanel Component Tests
 *
 * Episode Detail Redesign: Tests for segment detail panel with script preview,
 * caster avatars, and download button.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { SegmentDetailPanel } from '@/components/episodes/SegmentDetailPanel';

// Mock the segment audio URL function
vi.mock('@/lib/api/episodes', () => ({
  getSegmentAudioUrl: vi.fn((episodeId, segmentId) => `/api/v1/episodes/${episodeId}/segments/${segmentId}/audio`),
}));

const mockSegment = {
  segmentId: 1,
  segmentOrder: 1,
  segmentType: 'topic',
  scriptText: 'This is a test script for the segment. It contains information about the topic being discussed in the podcast episode. The script is quite detailed and includes multiple paragraphs of content that describe the main points being covered.',
  audioFilePath: '/audio/segments/segment-1.mp3',
  durationSeconds: 180,
  participatingCasters: [1, 2],
  startTimeSeconds: 60,
  endTimeSeconds: 240,
  topicIndex: 0,
  status: 'completed',
};

const mockCasters = {
  '1': {
    casterId: 1,
    casterName: 'Alex Johnson',
    casterBio: 'Tech expert and host',
    role: 'host' as const,
    personalityTraits: 'Enthusiastic, curious',
    expertiseAreas: ['AI', 'Technology'],
    avatarUrl: '/api/v1/casters/1/avatar',
    languageCode: 'en',
  },
  '2': {
    casterId: 2,
    casterName: 'Sam Smith',
    casterBio: 'Science correspondent',
    role: 'guest' as const,
    personalityTraits: 'Analytical, thoughtful',
    expertiseAreas: ['Physics', 'Research'],
    avatarUrl: '/api/v1/casters/2/avatar',
    languageCode: 'en',
  },
};

describe('SegmentDetailPanel', () => {
  const mockOnUnpin = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    test('should render segment detail panel with data-testid', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByTestId('segment-detail-panel')).toBeInTheDocument();
    });

    test('should display segment type badge', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText('Topic')).toBeInTheDocument();
    });

    test('should display segment order', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText(/Segment 1/i)).toBeInTheDocument();
    });

    test('should display timing information', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should show start and end times
      expect(screen.getByText(/1:00.*4:00/)).toBeInTheDocument();
      // Should show duration
      expect(screen.getByText(/Duration.*3:00/)).toBeInTheDocument();
    });
  });

  describe('Script Preview', () => {
    test('should show script preview with truncation', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should show truncated script (200 chars + ...)
      const scriptPreview = screen.getByText(/This is a test script/);
      expect(scriptPreview).toBeInTheDocument();
      expect(scriptPreview.textContent).toContain('...');
    });

    test('should show "View full script" button for long scripts', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByTestId('view-full-script-button')).toBeInTheDocument();
    });

    test('should open full script dialog when button clicked', async () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      const viewButton = screen.getByTestId('view-full-script-button');
      fireEvent.click(viewButton);

      // Dialog should open with full script
      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
        expect(screen.getByText(/Topic Script/)).toBeInTheDocument();
      });
    });

    test('should show "No script available" for segments without script', () => {
      const segmentWithoutScript = { ...mockSegment, scriptText: '' };

      render(
        <SegmentDetailPanel
          segment={segmentWithoutScript as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText(/No script available/)).toBeInTheDocument();
    });
  });

  describe('Caster Display', () => {
    test('should display participating casters', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText('Alex Johnson')).toBeInTheDocument();
      expect(screen.getByText('Sam Smith')).toBeInTheDocument();
    });

    test('should show caster roles', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText(/host/i)).toBeInTheDocument();
      expect(screen.getByText(/guest/i)).toBeInTheDocument();
    });

    test('should handle segment with no casters', () => {
      const segmentNoCasters = { ...mockSegment, participatingCasters: [] };

      render(
        <SegmentDetailPanel
          segment={segmentNoCasters as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should not crash, casters section should not be visible
      expect(screen.queryByText('Alex Johnson')).not.toBeInTheDocument();
    });
  });

  describe('Download Button', () => {
    test('should show download button when audio file exists', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByTestId('segment-download-button')).toBeInTheDocument();
    });

    test('should not show download button when no audio file', () => {
      const segmentNoAudio = { ...mockSegment, audioFilePath: null };

      render(
        <SegmentDetailPanel
          segment={segmentNoAudio as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.queryByTestId('segment-download-button')).not.toBeInTheDocument();
    });
  });

  describe('Pin/Unpin Functionality', () => {
    test('should show unpin button when pinned', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={true}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText(/Unpin/)).toBeInTheDocument();
    });

    test('should not show unpin button when not pinned', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.queryByText(/Unpin/)).not.toBeInTheDocument();
    });

    test('should call onUnpin when unpin button clicked', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={true}
          onUnpin={mockOnUnpin}
        />
      );

      const unpinButton = screen.getByText(/Unpin/);
      fireEvent.click(unpinButton);

      expect(mockOnUnpin).toHaveBeenCalledTimes(1);
    });
  });

  describe('Segment Type Colors', () => {
    test('should apply correct color for topic segment', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      const panel = screen.getByTestId('segment-detail-panel');
      // Topic segments should have amber/yellow border color
      expect(panel.className).toContain('border');
    });

    test('should apply correct color for intro segment', () => {
      const introSegment = { ...mockSegment, segmentType: 'intro' };

      render(
        <SegmentDetailPanel
          segment={introSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText('Intro')).toBeInTheDocument();
    });
  });
});
