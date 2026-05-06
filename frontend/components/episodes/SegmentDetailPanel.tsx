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
import { Download, Clock, Users, FileText, PinOff, BookOpen, ChevronRight, Newspaper, Link2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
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
 * F093: Topic segments show topic title, non-topic segments return null (only badge shown)
 */
function getSegmentTitle(segment: SegmentWithTiming): string | null {
  // Topic segments: use topic title if available
  if (segment.segmentType === 'topic' && segment.topicInfo?.title) {
    return segment.topicInfo.title;
  }

  // For topic segments without title, show fallback
  if (segment.segmentType === 'topic') {
    return 'Topic Discussion';
  }

  // Non-topic segments: return null to only show badge (no duplicate text)
  return null;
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
      {/* Header - F093: Show topic title for topic segments, only badge for others */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3 flex-1 min-w-0">
          <div className={`px-3 py-1 rounded-md ${colors.bg} ${colors.text} font-medium text-sm flex-shrink-0`}>
            {getTypeBadge(segment.segmentType)}
          </div>
          {getSegmentTitle(segment) && (
            <h3 className="text-xl font-semibold leading-snug line-clamp-2">
              {getSegmentTitle(segment)}
            </h3>
          )}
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

      {/* Casters - Collapsible */}
      {segmentCasters.length > 0 && (
        <Collapsible className="mb-4">
          <CollapsibleTrigger className="flex items-center gap-2 w-full hover:bg-muted/50 rounded-md p-1 -ml-1 transition-colors group">
            <ChevronRight className="h-4 w-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-90" />
            <Users className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Casters</span>
            <span className="text-xs text-muted-foreground">({segmentCasters.length})</span>
          </CollapsibleTrigger>
          <CollapsibleContent className="pt-2 pl-6">
            <div className="flex items-center gap-2 flex-wrap">
              {segmentCasters.map((caster) => (
                <CasterPopover key={caster.casterId} caster={caster} />
              ))}
            </div>
          </CollapsibleContent>
        </Collapsible>
      )}

      {/* F093: Topic Description - Collapsible */}
      {segment.segmentType === 'topic' && segment.topicInfo?.description && (
        <Collapsible className="mb-4">
          <CollapsibleTrigger className="flex items-center gap-2 w-full hover:bg-muted/50 rounded-md p-1 -ml-1 transition-colors group">
            <ChevronRight className="h-4 w-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-90" />
            <BookOpen className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">About This Topic</span>
          </CollapsibleTrigger>
          <CollapsibleContent className="pt-2 pl-6">
            <p className="text-sm text-muted-foreground leading-relaxed">
              {segment.topicInfo.description}
            </p>
          </CollapsibleContent>
        </Collapsible>
      )}

      {/* F093: References Section - Collapsible */}
      {segment.segmentType === 'topic' && segment.topicInfo?.references && segment.topicInfo.references.length > 0 && (
        <Collapsible className="mb-4">
          <CollapsibleTrigger className="flex items-center gap-2 w-full hover:bg-muted/50 rounded-md p-1 -ml-1 transition-colors group">
            <ChevronRight className="h-4 w-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-90" />
            <Link2 className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">References</span>
            <span className="text-xs text-muted-foreground">({segment.topicInfo.references.length})</span>
          </CollapsibleTrigger>
          <CollapsibleContent className="pt-2 pl-6">
            <ReferencesSection references={segment.topicInfo.references} />
          </CollapsibleContent>
        </Collapsible>
      )}

      {/* F093: News Articles (Sources) Section - Collapsible */}
      {segment.segmentType === 'news' && segment.newsArticles && segment.newsArticles.length > 0 && (
        <Collapsible className="mb-4">
          <CollapsibleTrigger className="flex items-center gap-2 w-full hover:bg-muted/50 rounded-md p-1 -ml-1 transition-colors group">
            <ChevronRight className="h-4 w-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-90" />
            <Newspaper className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Sources</span>
            <span className="text-xs text-muted-foreground">({segment.newsArticles.length})</span>
          </CollapsibleTrigger>
          <CollapsibleContent className="pt-2 pl-6">
            <NewsArticlesSection articles={segment.newsArticles} />
          </CollapsibleContent>
        </Collapsible>
      )}

      {/* Script Section - Collapsible */}
      {scriptText && (
        <Collapsible className="mb-4">
          <CollapsibleTrigger className="flex items-center gap-2 w-full hover:bg-muted/50 rounded-md p-1 -ml-1 transition-colors group">
            <ChevronRight className="h-4 w-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-90" />
            <FileText className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Script</span>
          </CollapsibleTrigger>
          <CollapsibleContent className="pt-2 pl-6">
            {/* For topic segments: Just show View Script button (description replaces preview) */}
            {segment.segmentType === 'topic' ? (
              <Dialog open={isScriptDialogOpen} onOpenChange={setIsScriptDialogOpen}>
                <DialogTrigger asChild>
                  <Button
                    variant="outline"
                    size="sm"
                    className="gap-2"
                    data-testid="view-full-script-button"
                  >
                    <FileText className="h-4 w-4" />
                    View Script
                  </Button>
                </DialogTrigger>
                <DialogContent className="max-w-3xl max-h-[80vh] overflow-y-auto">
                  <DialogHeader>
                    <DialogTitle>
                      {getSegmentTitle(segment) || getTypeBadge(segment.segmentType)}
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
            ) : (
              /* For non-topic segments: Show script preview with "View full script" link */
              <div className="bg-muted/50 rounded-md p-4">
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
                          {getSegmentTitle(segment) || getTypeBadge(segment.segmentType)}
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
            )}
          </CollapsibleContent>
        </Collapsible>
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
