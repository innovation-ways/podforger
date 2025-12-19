/**
 * ReferencesSection Component
 *
 * F093: Episode Segment Enhancement
 * Section displaying topic research references.
 * Hidden if references array is empty.
 */

import { BookOpen } from 'lucide-react';
import { ReferencePopover } from './ReferencePopover';
import type { TopicReference } from '@/lib/types/episode';

interface ReferencesSectionProps {
  references: TopicReference[];
}

export function ReferencesSection({ references }: ReferencesSectionProps) {
  // Hide section if no references
  if (!references || references.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2" data-testid="references-section">
      <div className="flex items-center gap-2 text-muted-foreground">
        <BookOpen className="h-4 w-4" />
        <span className="text-sm font-medium">References</span>
        <span className="text-xs">({references.length})</span>
      </div>
      <div className="space-y-1 pl-6">
        {references.map((ref) => (
          <ReferencePopover key={ref.resultId} reference={ref} />
        ))}
      </div>
    </div>
  );
}
