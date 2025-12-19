/**
 * ReferencesSection Component
 *
 * F093: Episode Segment Enhancement
 * Section displaying topic research references.
 * Hidden if references array is empty.
 */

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
    <div className="space-y-1" data-testid="references-section">
      {references.map((ref) => (
        <ReferencePopover key={ref.resultId} reference={ref} />
      ))}
    </div>
  );
}
