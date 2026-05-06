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

    test('should display segment title based on type', () => {
      // F093: Topic segments now show topic title or "Topic Discussion" instead of "Segment X"
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Since no topicInfo is provided, it falls back to "Topic Discussion"
      expect(screen.getByText('Topic Discussion')).toBeInTheDocument();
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
    // F093: Non-topic segments show script preview, topic segments show only "View Script" button
    // Note: Sections are now collapsible and start collapsed
    const nonTopicSegment = {
      ...mockSegment,
      segmentType: 'intro', // Non-topic to test preview behavior
    };

    // Helper to expand a collapsible section by clicking its trigger
    const expandSection = (sectionName: string) => {
      const trigger = screen.getByRole('button', { name: new RegExp(sectionName, 'i') });
      fireEvent.click(trigger);
    };

    test('should show script section trigger (collapsed by default)', () => {
      render(
        <SegmentDetailPanel
          segment={nonTopicSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Script trigger should be visible (collapsible header)
      expect(screen.getByText('Script')).toBeInTheDocument();
    });

    test('should show script preview after expanding section (non-topic)', () => {
      render(
        <SegmentDetailPanel
          segment={nonTopicSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Script section
      expandSection('Script');

      // Should show truncated script
      expect(screen.getByTestId('script-display')).toBeInTheDocument();
      expect(screen.getByText(/This is a test script/)).toBeInTheDocument();
    });

    test('should show "View full script" button after expanding (non-topic)', () => {
      render(
        <SegmentDetailPanel
          segment={nonTopicSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Script section
      expandSection('Script');

      expect(screen.getByTestId('view-full-script-button')).toBeInTheDocument();
    });

    test('topic segments show "View Script" button after expanding', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Script section
      expandSection('Script');

      // F093: Topic segments show "View Script" button, no preview in main panel
      expect(screen.getByTestId('view-full-script-button')).toBeInTheDocument();
      expect(screen.getByText('View Script')).toBeInTheDocument();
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

      // First expand the Script section
      expandSection('Script');

      const viewButton = screen.getByTestId('view-full-script-button');
      fireEvent.click(viewButton);

      // Dialog should open with full script
      // F093: Dialog title now shows the segment title (Topic Discussion for topic without topicInfo)
      await waitFor(() => {
        const dialog = screen.getByRole('dialog');
        expect(dialog).toBeInTheDocument();
        // Check that dialog contains a heading with the segment title
        // Using getAllByText since "Topic Discussion" appears in both panel and dialog
        const titles = screen.getAllByText('Topic Discussion');
        expect(titles.length).toBeGreaterThanOrEqual(2); // One in panel, one in dialog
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
    // Helper to expand a collapsible section
    const expandSection = (sectionName: string) => {
      const trigger = screen.getByRole('button', { name: new RegExp(sectionName, 'i') });
      fireEvent.click(trigger);
    };

    test('should show casters section trigger (collapsed by default)', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Casters trigger should be visible with count
      expect(screen.getByText('Casters')).toBeInTheDocument();
      expect(screen.getByText('(2)')).toBeInTheDocument();
    });

    test('should display participating casters after expanding', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Casters section
      expandSection('Casters');

      expect(screen.getByText('Alex Johnson')).toBeInTheDocument();
      expect(screen.getByText('Sam Smith')).toBeInTheDocument();
    });

    test('should show caster roles after expanding', () => {
      render(
        <SegmentDetailPanel
          segment={mockSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Casters section
      expandSection('Casters');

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
      // No Casters trigger should appear
      expect(screen.queryByRole('button', { name: /Casters/i })).not.toBeInTheDocument();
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

  // F093: Episode Segment Enhancement Tests
  describe('F093 - Topic Segments', () => {
    // Helper to expand a collapsible section
    const expandSection = (sectionName: string) => {
      const trigger = screen.getByRole('button', { name: new RegExp(sectionName, 'i') });
      fireEvent.click(trigger);
    };

    const topicSegmentWithInfo = {
      ...mockSegment,
      segmentType: 'topic',
      topicInfo: {
        topicId: 45,
        title: 'Energy Drinks: A Dangerous Jolt?',
        description: 'An exploration of health risks associated with energy drink consumption.',
        references: [
          {
            resultId: 101,
            title: 'Research Article',
            source: 'example.com',
            url: 'https://example.com/article',
            summary: 'Article summary text',
            fetchedDate: '2025-12-17T10:00:00Z',
            relevanceScore: 85,
          },
        ],
      },
    };

    test('should display topic title instead of Segment X', () => {
      render(
        <SegmentDetailPanel
          segment={topicSegmentWithInfo as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      expect(screen.getByText('Energy Drinks: A Dangerous Jolt?')).toBeInTheDocument();
    });

    test('should show topic description section trigger', () => {
      render(
        <SegmentDetailPanel
          segment={topicSegmentWithInfo as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Trigger should be visible (collapsed by default)
      expect(screen.getByText('About This Topic')).toBeInTheDocument();
    });

    test('should display topic description after expanding', () => {
      render(
        <SegmentDetailPanel
          segment={topicSegmentWithInfo as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the section
      expandSection('About This Topic');

      expect(screen.getByText(/An exploration of health risks/)).toBeInTheDocument();
    });

    test('should show references section trigger with count', () => {
      render(
        <SegmentDetailPanel
          segment={topicSegmentWithInfo as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // References trigger should be visible with count
      expect(screen.getByText('References')).toBeInTheDocument();
      expect(screen.getByText('(1)')).toBeInTheDocument();
    });

    test('should display references after expanding', () => {
      render(
        <SegmentDetailPanel
          segment={topicSegmentWithInfo as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the References section
      expandSection('References');

      expect(screen.getByTestId('references-section')).toBeInTheDocument();
      expect(screen.getByText('Research Article')).toBeInTheDocument();
    });

    test('should hide references section when empty', () => {
      const segmentNoRefs = {
        ...topicSegmentWithInfo,
        topicInfo: {
          ...topicSegmentWithInfo.topicInfo,
          references: [],
        },
      };

      render(
        <SegmentDetailPanel
          segment={segmentNoRefs as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // No References trigger should appear
      expect(screen.queryByRole('button', { name: /References/i })).not.toBeInTheDocument();
    });
  });

  describe('F093 - News Segments', () => {
    // Helper to expand a collapsible section
    const expandSection = (sectionName: string) => {
      const trigger = screen.getByRole('button', { name: new RegExp(sectionName, 'i') });
      fireEvent.click(trigger);
    };

    const newsSegmentWithArticles = {
      ...mockSegment,
      segmentType: 'news',
      newsArticles: [
        {
          articleId: 501,
          title: 'AI Breakthrough',
          source: 'techcrunch.com',
          url: 'https://techcrunch.com/article',
          author: 'John Doe',
          publishedDate: '2025-12-15T08:00:00Z',
          summary: 'Summary of the article',
          articleOrder: 1,
        },
      ],
    };

    test('should show sources section trigger with count', () => {
      render(
        <SegmentDetailPanel
          segment={newsSegmentWithArticles as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Sources trigger should be visible with count
      expect(screen.getByText('Sources')).toBeInTheDocument();
      expect(screen.getByText('(1)')).toBeInTheDocument();
    });

    test('should display news articles after expanding', () => {
      render(
        <SegmentDetailPanel
          segment={newsSegmentWithArticles as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Sources section
      expandSection('Sources');

      expect(screen.getByTestId('news-articles-section')).toBeInTheDocument();
      expect(screen.getByText('AI Breakthrough')).toBeInTheDocument();
    });

    test('should hide news articles section when empty', () => {
      const segmentNoArticles = {
        ...newsSegmentWithArticles,
        newsArticles: [],
      };

      render(
        <SegmentDetailPanel
          segment={segmentNoArticles as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // No Sources trigger should appear
      expect(screen.queryByRole('button', { name: /Sources/i })).not.toBeInTheDocument();
    });
  });

  describe('F093 - Script Enhancement', () => {
    // Helper to expand a collapsible section
    const expandSection = (sectionName: string) => {
      const trigger = screen.getByRole('button', { name: new RegExp(sectionName, 'i') });
      fireEvent.click(trigger);
    };

    // Use non-topic segment to test preview with speaker replacement
    const nonTopicSegmentWithSpeakers = {
      ...mockSegment,
      segmentType: 'intro', // Non-topic to show preview in main panel
      scriptText: 'Speaker 1: Hello everyone.\nSpeaker 2: Thanks for joining us.',
    };

    test('should replace Speaker X with caster names after expanding script', () => {
      render(
        <SegmentDetailPanel
          segment={nonTopicSegmentWithSpeakers as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Script section
      expandSection('Script');

      expect(screen.getByText(/Alex Johnson:/)).toBeInTheDocument();
      expect(screen.getByText(/Sam Smith:/)).toBeInTheDocument();
      expect(screen.queryByText(/Speaker 1:/)).not.toBeInTheDocument();
      expect(screen.queryByText(/Speaker 2:/)).not.toBeInTheDocument();
    });

    test('should style caster names with primary color and bold', () => {
      render(
        <SegmentDetailPanel
          segment={nonTopicSegmentWithSpeakers as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Script section
      expandSection('Script');

      const casterName = screen.getByText(/Alex Johnson:/);
      expect(casterName).toHaveClass('text-primary');
      expect(casterName).toHaveClass('font-bold');
    });

    test('should replace Speaker X in dialog for topic segments', async () => {
      const topicSegmentWithSpeakers = {
        ...mockSegment,
        segmentType: 'topic',
        scriptText: 'Speaker 1: Hello everyone.\nSpeaker 2: Thanks for joining us.',
        topicInfo: { topicId: 1, title: 'Test Topic', description: null, references: [] },
      };

      render(
        <SegmentDetailPanel
          segment={topicSegmentWithSpeakers as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Expand the Script section first
      expandSection('Script');

      // Open the script dialog
      const viewButton = screen.getByTestId('view-full-script-button');
      fireEvent.click(viewButton);

      // Verify speaker names are replaced in dialog
      await waitFor(() => {
        expect(screen.getByText(/Alex Johnson:/)).toBeInTheDocument();
        expect(screen.getByText(/Sam Smith:/)).toBeInTheDocument();
      });
    });
  });

  describe('F093 - Non-Topic Segments', () => {
    // F093 update: Non-topic segments now show only badge (no separate title text)
    // This prevents duplicate labels like "Intro" badge + "Introduction" text

    test('intro segment shows only Intro badge (no duplicate title)', () => {
      const introSegment = {
        ...mockSegment,
        segmentType: 'intro',
        segmentOrder: 1,
      };

      render(
        <SegmentDetailPanel
          segment={introSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should have Intro badge
      expect(screen.getByText('Intro')).toBeInTheDocument();
      // Should NOT have separate title like "Introduction" or "Segment 1"
      expect(screen.queryByText('Introduction')).not.toBeInTheDocument();
      expect(screen.queryByText('Segment 1')).not.toBeInTheDocument();
    });

    test('outro segment shows only Outro badge (no duplicate title)', () => {
      const outroSegment = {
        ...mockSegment,
        segmentType: 'outro',
        segmentOrder: 5,
      };

      render(
        <SegmentDetailPanel
          segment={outroSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should have Outro badge
      expect(screen.getByText('Outro')).toBeInTheDocument();
      // Should NOT have separate title like "Closing" or "Segment 5"
      expect(screen.queryByText('Closing')).not.toBeInTheDocument();
      expect(screen.queryByText('Segment 5')).not.toBeInTheDocument();
    });

    test('news segment shows only News badge (no duplicate title)', () => {
      const newsSegment = {
        ...mockSegment,
        segmentType: 'news',
        segmentOrder: 2,
      };

      render(
        <SegmentDetailPanel
          segment={newsSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should have News badge
      expect(screen.getByText('News')).toBeInTheDocument();
      // Should NOT have separate title like "News Headlines" or "Segment 2"
      expect(screen.queryByText('News Headlines')).not.toBeInTheDocument();
      expect(screen.queryByText('Segment 2')).not.toBeInTheDocument();
    });

    test('transition segment shows only Transition badge (no duplicate title)', () => {
      const transitionSegment = {
        ...mockSegment,
        segmentType: 'main_transition',
        segmentOrder: 3,
      };

      render(
        <SegmentDetailPanel
          segment={transitionSegment as any}
          casters={mockCasters}
          episodeId={1}
          isPinned={false}
          onUnpin={mockOnUnpin}
        />
      );

      // Should have Transition badge
      expect(screen.getByText('Transition')).toBeInTheDocument();
      // Should NOT have duplicate text or "Segment 3"
      expect(screen.queryByText('Segment 3')).not.toBeInTheDocument();
    });
  });
});
