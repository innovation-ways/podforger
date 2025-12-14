/**
 * PodcastHeader Component (F058)
 *
 * Displays podcast header with cover image, title, description
 * Toggles between view and edit modes
 *
 * Redesigned with Spotify-inspired modern aesthetics
 */

'use client';

import { Mic, Pencil } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import type { Podcast } from '@/lib/types/wizard';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import { cn } from '@/lib/utils';

interface PodcastHeaderProps {
  podcast: Podcast;
  isEditMode: boolean;
  onToggleEdit: () => void;
}

export function PodcastHeader({ podcast, isEditMode, onToggleEdit }: PodcastHeaderProps) {
  return (
    <header className="relative p-6 border-b border-border bg-background">
      <div className="flex items-start gap-6">
        {/* Cover Image */}
        <div className="flex-shrink-0">
          <div className="w-24 h-24 rounded-xl shadow-lg overflow-hidden bg-gradient-to-br from-primary/20 to-primary/5 border border-border flex items-center justify-center">
            {getCoverImageUrl(podcast.coverImageUrl) ? (
              <img
                src={getCoverImageUrl(podcast.coverImageUrl)!}
                alt={podcast.title}
                className="w-full h-full object-cover"
              />
            ) : (
              <Mic className="w-12 h-12 text-primary" />
            )}
          </div>
        </div>

        {/* Metadata */}
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-bold text-foreground mb-1" style={{ fontFamily: 'var(--font-clash)' }}>
            {podcast.title}
          </h1>
          <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
            {podcast.description || 'No description provided'}
          </p>

          {/* Status, Language, Episodes and Edit Button */}
          <div className="flex items-center gap-3 flex-wrap">
            <Badge
              variant={podcast.status === 'active' ? 'default' : 'secondary'}
              className="capitalize"
            >
              {podcast.status}
            </Badge>
            {podcast.language && (
              <span className="text-sm text-muted-foreground">
                {podcast.language.toUpperCase()}
              </span>
            )}
            {podcast.episodeStats && (
              <span className="text-sm text-muted-foreground">
                {podcast.episodeStats.total} episodes
              </span>
            )}

            {/* Edit Button - inline with metadata */}
            {!isEditMode && (
              <button
                onClick={onToggleEdit}
                className={cn(
                  "ml-auto flex items-center gap-1.5",
                  "px-3 py-1.5 rounded-md",
                  "text-sm font-medium",
                  "bg-primary/10 text-primary",
                  "hover:bg-primary/20",
                  "transition-colors duration-200",
                  "focus:outline-none focus:ring-2 focus:ring-primary/50"
                )}
                aria-label="Edit podcast settings"
              >
                <Pencil className="w-3.5 h-3.5" />
                <span>Edit Podcast</span>
              </button>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
