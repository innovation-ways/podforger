/**
 * SegmentDetailPanel Component
 *
 * Episode Detail Redesign: Single active segment detail panel.
 * Shows segment info, script preview (200 chars), caster avatars, and download button.
 *
 * F093 Enhancements:
 * - Topic segments: Show topic title (not "Segment X"), description, and references
 * - News segments: Show articles list below casters
 * - Script: Display caster names instead of "Speaker X"
 * - Non-topic segments (Intro, Transition, Outro): Remove "Segment X" label
 */

'use client';

import { useState } from 'react';
import { Download, Clock, Users, FileText, Pin, PinOff, BookOpen } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import {
  formatDuration,
  formatSegmentType,
  SEGMENT_TYPE_COLORS,
  getTopicVariantColor,
  type EpisodeSegmentResponse,
  type SegmentType,
  type CasterInfo,
  type EpisodeSegmentEnhanced,
} from '@/lib/types/episode';
import { getSegmentAudioUrl } from '@/lib/api/episodes';
import { CasterPopover } from './CasterPopover';
import { ReferencesSection } from './ReferencesSection';
import { NewsArticlesSection } from './NewsArticlesSection';
import { ScriptDisplay } from './ScriptDisplay';

interface SegmentWithTiming extends EpisodeSegmentEnhanced {
  startTimeSeconds: number;
  endTimeSeconds: number;
  topicIndex?: number;
}

interface SegmentDetailPanelProps {
  segment: SegmentWithTiming;
  casters: Record<string, CasterInfo>;
  episodeId: number;
  isPinned: boolean;
  onUnpin: () => void;
}

const SCRIPT_PREVIEW_LENGTH = 200;

/**
 * Get human-readable segment title
 * F093: Topic segments show topic title, non-topic segments show descriptive labels
 */
function getSegmentTitle(segment: SegmentWithTiming): string {
  // Topic segments: use topic title if available
  if (segment.segmentType === 'topic' && segment.topicInfo?.topicTitle) {
    return segment.topicInfo.topicTitle;
  }

  // Non-topic segments: use human-readable type name
  const typeLabels: Record<string, string> = {
    intro: 'Introduction',
    news: 'News Headlines',
    main_transition: 'Transition',
    quick_transition: 'Transition',
    outro: 'Closing',
    topic: 'Topic Discussion',
  };

  return typeLabels[segment.segmentType || ''] || formatSegmentType(segment.segmentType as SegmentType);
}

/**
 * Get segment type badge text
 */
function getTypeBadge(segmentType: string | undefined): string {
  if (segmentType === 'topic') return 'Topic';
  if (segmentType === 'news') return 'News';
  if (segmentType === 'intro') return 'Intro';
  if (segmentType === 'outro') return 'Outro';
  if (segmentType === 'main_transition' || segmentType === 'quick_transition') return 'Transition';
  return segmentType || 'Unknown';
}

export function SegmentDetailPanel({
  segment,
  casters,
  episodeId,
  isPinned,
  onUnpin,
}: SegmentDetailPanelProps) {
  const [isScriptDialogOpen, setIsScriptDialogOpen] = useState(false);

  // Get segment color
  const getSegmentColor = () => {
    if (segment.segmentType === 'topic' && segment.topicIndex !== undefined) {
      return getTopicVariantColor(segment.topicIndex);
    }
    return SEGMENT_TYPE_COLORS[segment.segmentType as SegmentType] || SEGMENT_TYPE_COLORS.topic;
  };

  const colors = getSegmentColor();

  // Get casters for this segment
  const segmentCasters = (segment.participatingCasters || [])
    .map((casterId) => casters[String(casterId)])
    .filter((caster): caster is CasterInfo => caster !== undefined);

  // Script preview (first 200 characters)
  const scriptText = segment.scriptText || '';
  const hasLongScript = scriptText.length > SCRIPT_PREVIEW_LENGTH;
  const scriptPreview = hasLongScript
    ? scriptText.slice(0, SCRIPT_PREVIEW_LENGTH) + '...'
    : scriptText;

  // Download segment audio
  // F070: Authentication is handled via httpOnly session cookies
  const handleDownload = async () => {
    if (!segment.segmentId) return;
    const downloadUrl = getSegmentAudioUrl(episodeId, segment.segmentId);

    try {
      // Authentication is handled via httpOnly session cookie (F070)
      const response = await fetch(downloadUrl, {
        mode: 'cors',
        credentials: 'include', // Send httpOnly session cookie
      });

      if (!response.ok) {
        throw new Error(`Download failed: ${response.status}`);
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `segment-${segment.segmentOrder}-${segment.segmentType}.mp3`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.info('Blob download failed, falling back to new tab:', err);
      window.open(downloadUrl, '_blank', 'noopener,noreferrer');
    }
  };

  return (
    <div
      data-testid="segment-detail-panel"
      className={`bg-card rounded-lg border-2 p-6 ${colors.border}`}
    >
      {/* Header - F093: Show topic title or descriptive label instead of "Segment X" */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <div className={`px-3 py-1 rounded-md ${colors.bg} ${colors.text} font-medium text-sm flex-shrink-0`}>
            {getTypeBadge(segment.segmentType)}
          </div>
          <h3 className="text-lg font-semibold leading-snug line-clamp-2">
            {getSegmentTitle(segment)}
          </h3>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0 ml-2">
          {isPinned && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onUnpin}
              className="gap-1 text-muted-foreground hover:text-foreground"
            >
              <PinOff className="h-4 w-4" />
              <span className="text-xs">Unpin</span>
            </Button>
          )}
          {segment.audioFilePath && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleDownload}
              data-testid="segment-download-button"
              className="gap-2"
            >
              <Download className="h-4 w-4" />
              Download Segment
            </Button>
          )}
        </div>
      </div>

      {/* Timing Info */}
      <div className="flex items-center gap-4 mb-4 text-sm text-muted-foreground">
        <div className="flex items-center gap-1">
          <Clock className="h-4 w-4" />
          <span>
            {formatDuration(segment.startTimeSeconds)} - {formatDuration(segment.endTimeSeconds)}
          </span>
        </div>
        <div>
          Duration: {formatDuration(segment.durationSeconds || 0)}
        </div>
      </div>

      {/* Casters */}
      {segmentCasters.length > 0 && (
        <div className="mb-4">
          <div className="flex items-center gap-2 mb-2">
            <Users className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Casters</span>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {segmentCasters.map((caster) => (
              <CasterPopover key={caster.casterId} caster={caster} />
            ))}
          </div>
        </div>
      )}

      {/* F093: Topic Description (for topic segments only) */}
      {segment.segmentType === 'topic' && segment.topicInfo?.topicDescription && (
        <div className="mb-4">
          <div className="flex items-center gap-2 mb-2">
            <BookOpen className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">About This Topic</span>
          </div>
          <p className="text-sm text-muted-foreground pl-6 leading-relaxed">
            {segment.topicInfo.topicDescription}
          </p>
        </div>
      )}

      {/* F093: References Section (for topic segments only) */}
      {segment.segmentType === 'topic' && segment.references && segment.references.length > 0 && (
        <div className="mb-4">
          <ReferencesSection references={segment.references} />
        </div>
      )}

      {/* F093: News Articles Section (for news segments only) */}
      {segment.segmentType === 'news' && segment.newsArticles && segment.newsArticles.length > 0 && (
        <div className="mb-4">
          <NewsArticlesSection articles={segment.newsArticles} />
        </div>
      )}

      {/* Script Section - F093: Use ScriptDisplay for enhanced caster name display */}
      {scriptText && (
        <div>
          <div className="flex items-center gap-2 mb-2">
            <FileText className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Script</span>
          </div>
          <div className="bg-muted/50 rounded-md p-4">
            {/* Preview mode: still show raw preview for performance */}
            <div className="text-sm whitespace-pre-wrap">
              <ScriptDisplay
                scriptText={scriptPreview}
                participatingCasters={segment.participatingCasters || null}
                casters={casters}
              />
            </div>
            {hasLongScript && (
              <Dialog open={isScriptDialogOpen} onOpenChange={setIsScriptDialogOpen}>
                <DialogTrigger asChild>
                  <Button
                    variant="link"
                    size="sm"
                    className="mt-2 p-0 h-auto text-primary"
                    data-testid="view-full-script-button"
                  >
                    View full script
                  </Button>
                </DialogTrigger>
                <DialogContent className="max-w-3xl max-h-[80vh] overflow-y-auto">
                  <DialogHeader>
                    <DialogTitle>
                      {getSegmentTitle(segment)}
                    </DialogTitle>
                  </DialogHeader>
                  <div className="mt-4 bg-muted/50 rounded-md p-4">
                    <ScriptDisplay
                      scriptText={scriptText}
                      participatingCasters={segment.participatingCasters || null}
                      casters={casters}
                    />
                  </div>
                </DialogContent>
              </Dialog>
            )}
          </div>
        </div>
      )}

      {/* No script message */}
      {!scriptText && (
        <div className="text-sm text-muted-foreground italic">
          No script available for this segment.
        </div>
      )}
    </div>
  );
}
