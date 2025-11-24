/**
 * PodcastHeader Component (F058)
 *
 * Displays podcast header with cover image, title, description
 * Toggles between view and edit modes
 */

'use client';

import { Mic, Edit, Save, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import type { Podcast } from '@/lib/types/wizard';

/**
 * Get the full URL for a podcast cover image.
 * Converts relative API paths to absolute URLs pointing to the backend.
 */
function getCoverImageUrl(coverImageUrl: string | undefined | null): string | null {
  if (!coverImageUrl) {
    return null;
  }

  // If it's already an absolute URL, return as-is
  if (coverImageUrl.startsWith('http://') || coverImageUrl.startsWith('https://')) {
    return coverImageUrl;
  }

  // For relative API paths, prepend the backend base URL
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace('/api/v1', '') || 'http://localhost:8000';
  return `${apiBaseUrl}${coverImageUrl}`;
}

interface PodcastHeaderProps {
  podcast: Podcast;
  isEditMode: boolean;
  onToggleEdit: () => void;
}

export function PodcastHeader({ podcast, isEditMode, onToggleEdit }: PodcastHeaderProps) {
  return (
    <header className="p-6 border-b border-border bg-background">
      <div className="flex items-start gap-6">
        {/* Cover Image */}
        <div className="flex-shrink-0">
          <div className="w-32 h-32 rounded-xl shadow-lg overflow-hidden bg-gradient-to-br from-primary/20 to-primary/5 border border-border flex items-center justify-center">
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

            {/* Action Buttons - Save/Cancel buttons are in the form below */}
            <div className="flex-shrink-0">
              {!isEditMode && (
                <Button
                  onClick={onToggleEdit}
                  variant="outline"
                  size="sm"
                >
                  <Edit className="w-4 h-4 mr-2" />
                  Edit
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
