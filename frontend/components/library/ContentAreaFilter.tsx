/**
 * ContentAreaFilter Component
 * Elegant filter sidebar with audio-inspired design
 * Audio-First Editorial design aesthetic
 */

'use client';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { X } from 'lucide-react';
import { Waveform } from './Waveform';

interface ContentAreaFilterProps {
  contentAreas: Array<{
    slug: string;
    name: string;
    count: number;
  }>;
  selectedArea: string | null;
  onSelectArea: (slug: string | null) => void;
}

export function ContentAreaFilter({
  contentAreas,
  selectedArea,
  onSelectArea
}: ContentAreaFilterProps) {
  const totalCount = contentAreas.reduce((sum, ca) => sum + ca.count, 0);

  return (
    <aside className="content-filter sticky top-24 h-fit">
      {/* Filter Header */}
      <div className="mb-6">
        <h2 className="heading-card text-[var(--color-text-primary)] mb-2">
          Browse by Topic
        </h2>
        <p className="body-small text-[var(--color-text-secondary)]">
          Discover episodes across different content areas
        </p>
      </div>

      {/* Active Filter Badge */}
      {selectedArea && (
        <div className="mb-6 flex items-center gap-2">
          <Badge
            variant="secondary"
            className="
              bg-[var(--color-accent-primary)]/20
              text-[var(--color-accent-primary)]
              border border-[var(--color-accent-primary)]/30
            "
          >
            {contentAreas.find(ca => ca.slug === selectedArea)?.name}
          </Badge>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onSelectArea(null)}
            className="h-6 w-6 p-0"
            aria-label="Clear filter"
          >
            <X className="w-4 h-4" />
          </Button>
        </div>
      )}

      {/* Filter List */}
      <div className="space-y-3">
        {/* All Episodes Option */}
        <button
          onClick={() => onSelectArea(null)}
          className={`
            w-full flex items-center justify-between
            p-3 rounded-lg
            transition-all duration-200
            ${!selectedArea
              ? 'bg-[var(--color-accent-primary)]/20 border border-[var(--color-accent-primary)]'
              : 'bg-[var(--color-bg-tertiary)] border border-[var(--color-border-subtle)] hover:border-[var(--color-border-medium)]'
            }
          `}
          aria-label="Show all topics"
        >
          <span className="body-base text-[var(--color-text-primary)] font-medium">
            All Topics
          </span>
          <Badge variant="outline" className="ml-auto">
            {totalCount}
          </Badge>
        </button>

        {/* Divider */}
        <div className="h-px bg-[var(--color-border-subtle)] my-4" />

        {/* Content Area Options */}
        {contentAreas.map((area) => (
          <button
            key={area.slug}
            onClick={() => onSelectArea(area.slug)}
            className={`
              w-full flex items-center justify-between
              p-3 rounded-lg
              transition-all duration-200 group
              ${selectedArea === area.slug
                ? 'bg-[var(--color-accent-primary)]/20 border border-[var(--color-accent-primary)]'
                : 'bg-[var(--color-bg-tertiary)] border border-[var(--color-border-subtle)] hover:border-[var(--color-accent-primary)]/50'
              }
            `}
            aria-label={`Filter by ${area.name}`}
          >
            <span className={`
              body-base font-medium
              ${selectedArea === area.slug
                ? 'text-[var(--color-accent-primary)]'
                : 'text-[var(--color-text-primary)] group-hover:text-[var(--color-accent-primary)]'
              }
            `}>
              {area.name}
            </span>
            <Badge
              variant="outline"
              className={`
                ml-auto
                ${selectedArea === area.slug
                  ? 'bg-[var(--color-accent-primary)] text-white border-[var(--color-accent-primary)]'
                  : 'bg-[var(--color-bg-secondary)]'
                }
              `}
            >
              {area.count}
            </Badge>
          </button>
        ))}
      </div>

      {/* Decorative Waveform */}
      <div className="mt-8 opacity-30">
        <Waveform height={40} animated={false} />
      </div>
    </aside>
  );
}
