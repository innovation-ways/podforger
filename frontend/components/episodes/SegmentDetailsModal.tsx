/**
 * Segment Details Modal Component
 * Displays detailed information about a segment
 */

'use client';

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import type { EpisodeSegment } from '@/lib/types/episode';
import { formatSegmentType, formatDuration } from '@/lib/types/episode';

interface SegmentDetailsModalProps {
  segment: EpisodeSegment;
  isOpen: boolean;
  onClose: () => void;
}

export function SegmentDetailsModal({
  segment: segmentProp,
  isOpen,
  onClose,
}: SegmentDetailsModalProps) {
  const segment = segmentProp as any;

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent
        data-testid="segment-details-modal"
        className="max-w-2xl max-h-[80vh] overflow-y-auto"
      >
        <DialogHeader>
          <DialogTitle>{formatSegmentType(segmentProp.segmentType!)}</DialogTitle>
          <DialogDescription>
            {segmentProp.durationSeconds
              ? `Duration: ${formatDuration(segmentProp.durationSeconds)}`
              : 'Duration: N/A'}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Casters Section */}
          {segment.casters?.length > 0 && (
            <div>
              <h4 className="font-semibold mb-3">Casters</h4>
              <div className="flex flex-wrap gap-3">
                {segment.casters.map((caster: { caster_id: number; name: string; voice_description?: string }) => (
                  <div
                    key={caster.caster_id}
                    className="flex items-center gap-2 bg-accent rounded-lg px-3 py-2"
                  >
                    <Avatar className="w-8 h-8">
                      <AvatarFallback>
                        {caster.name.charAt(0).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                    <div>
                      <p className="font-medium text-sm">{caster.name}</p>
                      {caster.voice_description && (
                        <p className="text-xs text-muted-foreground">
                          {caster.voice_description}
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Script Section */}
          <div>
            <h4 className="font-semibold mb-3">Script</h4>
            <div className="bg-accent rounded-lg p-4">
              <p className="text-sm whitespace-pre-wrap leading-relaxed">
                {segment.script}
              </p>
            </div>
          </div>

          {/* Audio Info */}
          {segment.audio_url && (
            <div>
              <h4 className="font-semibold mb-3">Audio</h4>
              <p className="text-sm text-muted-foreground">
                Audio file available for this segment
              </p>
            </div>
          )}
        </div>

        {/* Close Button */}
        <div className="flex justify-end pt-4">
          <Button onClick={onClose} variant="outline">
            Close
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
