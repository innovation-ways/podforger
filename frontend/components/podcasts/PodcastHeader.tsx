/**
 * PodcastHeader Component (F058)
 *
 * Displays podcast header with cover image, title, description
 * Toggles between view and edit modes
 *
 * Redesigned with Spotify-inspired modern aesthetics
 */

'use client';

import { Mic, Settings2 } from 'lucide-react';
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
        {/* Cover Image with Edit Overlay */}
        <div className="relative flex-shrink-0 group">
          <div className="w-32 h-32 rounded-xl shadow-lg overflow-hidden bg-gradient-to-br from-primary/20 to-primary/5 border border-border flex items-center justify-center transition-all duration-300 group-hover:shadow-xl group-hover:shadow-primary/10">
            {getCoverImageUrl(podcast.coverImageUrl) ? (
              <img
                src={getCoverImageUrl(podcast.coverImageUrl)!}
                alt={podcast.title}
                className="w-full h-full object-cover"
              />
            ) : (
              <Mic className="w-16 h-16 text-primary" />
            )}
          </div>

          {/* Modern Edit Button - Positioned on Cover Image */}
          {!isEditMode && (
            <button
              onClick={onToggleEdit}
              className={cn(
                "absolute -bottom-2 -right-2 z-10",
                "flex items-center justify-center",
                "w-10 h-10 rounded-full",
                "bg-primary text-primary-foreground",
                "shadow-lg shadow-primary/30",
                "border-2 border-background",
                "transition-all duration-300 ease-out",
                "hover:scale-110 hover:shadow-xl hover:shadow-primary/40",
                "hover:bg-primary/90",
                "active:scale-95",
                "focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 focus:ring-offset-background"
              )}
              aria-label="Edit podcast settings"
              title="Edit podcast"
            >
              <Settings2 className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Metadata */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <h1 className="text-3xl font-bold text-foreground mb-2" style={{ fontFamily: 'var(--font-clash)' }}>
                {podcast.title}
              </h1>
              <p className="text-muted-foreground mb-3">
                {podcast.description || 'No description provided'}
              </p>

              {/* Status and Language Badges */}
              <div className="flex items-center gap-3">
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
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
