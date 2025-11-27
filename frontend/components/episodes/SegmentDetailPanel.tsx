/**
 * SegmentDetailPanel Component
 *
 * Episode Detail Redesign: Single active segment detail panel.
 * Shows segment info, script preview (200 chars), caster avatars, and download button.
 */

'use client';

import { useState } from 'react';
import { Download, Clock, Users, FileText, Pin, PinOff } from 'lucide-react';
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
} from '@/lib/types/episode';
import { getSegmentAudioUrl } from '@/lib/api/episodes';
import { CasterPopover } from './CasterPopover';

interface SegmentWithTiming extends EpisodeSegmentResponse {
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
  const handleDownload = async () => {
    if (!segment.segmentId) return;
    const downloadUrl = getSegmentAudioUrl(episodeId, segment.segmentId);

    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
      const headers: Record<string, string> = {};
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }

      const response = await fetch(downloadUrl, {
        mode: 'cors',
        credentials: 'include',
        headers,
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
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className={`px-3 py-1 rounded-md ${colors.bg} ${colors.text} font-medium`}>
            {formatSegmentType(segment.segmentType as SegmentType)}
          </div>
          <div className="text-sm text-muted-foreground">
            Segment {segment.segmentOrder}
          </div>
        </div>

        <div className="flex items-center gap-2">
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

      {/* Script Preview */}
      {scriptText && (
        <div>
          <div className="flex items-center gap-2 mb-2">
            <FileText className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Script</span>
          </div>
          <div className="bg-muted/50 rounded-md p-4">
            <p className="text-sm whitespace-pre-wrap">{scriptPreview}</p>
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
                      {formatSegmentType(segment.segmentType as SegmentType)} Script
                    </DialogTitle>
                  </DialogHeader>
                  <div className="mt-4">
                    <pre className="text-sm whitespace-pre-wrap font-sans bg-muted/50 rounded-md p-4">
                      {scriptText}
                    </pre>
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
