/**
 * BrowsePodcastCard Component
 * Spotify-inspired podcast card for the Browse Library tab
 *
 * Features:
 * - Dark, sleek design with glass-morphism
 * - Podcast cover with hover effects
 * - Episode count, duration, and last episode date
 * - Creator name display
 * - Subscribe button
 */

'use client';

import { useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { SubscribeButton } from './SubscribeButton';
import {
  Clock,
  Calendar,
  Mic2,
  User,
  Play,
  Radio,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import type { PublicPodcastForDiscover } from '@/src/types/api/public-podcasts.generated';

interface BrowsePodcastCardProps {
  podcast: PublicPodcastForDiscover;
  className?: string;
}

/**
 * Format relative time (e.g., "2 days ago", "3 weeks ago")
 */
function formatRelativeTime(dateString: string | null): string {
  if (!dateString) return 'No episodes yet';

  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return 'Today';
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 7) return `${diffDays} days ago`;
  if (diffDays < 30) {
    const weeks = Math.floor(diffDays / 7);
    return `${weeks} ${weeks === 1 ? 'week' : 'weeks'} ago`;
  }
  if (diffDays < 365) {
    const months = Math.floor(diffDays / 30);
    return `${months} ${months === 1 ? 'month' : 'months'} ago`;
  }
  const years = Math.floor(diffDays / 365);
  return `${years} ${years === 1 ? 'year' : 'years'} ago`;
}

/**
 * Format duration in minutes
 */
function formatDuration(minutes: number | null): string {
  if (!minutes) return '--';
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return mins > 0 ? `${hours}h ${mins}m` : `${hours}h`;
}

export function BrowsePodcastCard({ podcast, className }: BrowsePodcastCardProps) {
  const [imageError, setImageError] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  // Construct cover image URL from podcast ID (proxy route handles auth)
  const coverImageUrl = `/api/podcasts/${podcast.id}/cover`;

  // Get creator display name
  const creatorName = podcast.ownerDisplayName || podcast.ownerUsername || 'Unknown Creator';

  return (
    <Card
      data-testid="browse-podcast-card"
      className={cn(
        'group relative overflow-hidden',
        'bg-gradient-to-br from-zinc-900/90 via-zinc-900/80 to-zinc-950/90',
        'border border-zinc-800/50',
        'backdrop-blur-xl',
        'transition-all duration-500 ease-out',
        'hover:border-emerald-500/30',
        'hover:shadow-2xl hover:shadow-emerald-500/10',
        'hover:-translate-y-1',
        className
      )}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Gradient Overlay on Hover */}
      <div
        className={cn(
          'absolute inset-0 opacity-0 transition-opacity duration-500',
          'bg-gradient-to-t from-emerald-500/5 via-transparent to-transparent',
          isHovered && 'opacity-100'
        )}
      />

      {/* Card Content */}
      <div className="relative z-10 p-5">
        {/* Top Section: Cover + Main Info */}
        <div className="flex gap-4">
          {/* Cover Image */}
          <Link
            href={`/dashboard/library/podcasts/${podcast.id}`}
            className="shrink-0"
          >
            <div
              className={cn(
                'relative w-24 h-24 rounded-lg overflow-hidden',
                'bg-gradient-to-br from-zinc-800 to-zinc-900',
                'ring-1 ring-zinc-700/50',
                'transition-all duration-500',
                'group-hover:ring-emerald-500/30',
                'group-hover:shadow-lg group-hover:shadow-emerald-500/20'
              )}
            >
              {!imageError ? (
                <Image
                  src={coverImageUrl}
                  alt={podcast.title}
                  fill
                  className={cn(
                    'object-cover transition-transform duration-500',
                    'group-hover:scale-110'
                  )}
                  unoptimized
                  onError={() => setImageError(true)}
                />
              ) : (
                <div className="h-full w-full flex items-center justify-center bg-gradient-to-br from-emerald-600/20 to-emerald-900/20">
                  <Radio className="h-10 w-10 text-emerald-500/60" />
                </div>
              )}

              {/* Play Button Overlay */}
              <div
                className={cn(
                  'absolute inset-0 flex items-center justify-center',
                  'bg-black/40 backdrop-blur-sm',
                  'opacity-0 transition-opacity duration-300',
                  isHovered && 'opacity-100'
                )}
              >
                <Button
                  size="icon"
                  className={cn(
                    'h-10 w-10 rounded-full',
                    'bg-emerald-500 hover:bg-emerald-400',
                    'text-black',
                    'shadow-lg shadow-emerald-500/30',
                    'transition-transform duration-300',
                    'hover:scale-110'
                  )}
                  aria-label="View podcast"
                >
                  <Play className="h-5 w-5 ml-0.5" />
                </Button>
              </div>
            </div>
          </Link>

          {/* Podcast Info */}
          <div className="flex-1 min-w-0">
            <Link
              href={`/dashboard/library/podcasts/${podcast.id}`}
              className="block"
            >
              <h3
                className={cn(
                  'font-semibold text-base text-zinc-100 leading-tight',
                  'line-clamp-2 mb-1.5',
                  'transition-colors duration-300',
                  'group-hover:text-emerald-400'
                )}
              >
                {podcast.title}
              </h3>
            </Link>

            {/* Creator */}
            <div className="flex items-center gap-1.5 text-xs text-zinc-500 mb-2">
              <User className="h-3 w-3" />
              <span className="truncate">{creatorName}</span>
            </div>

            {/* Stats Row */}
            <div className="flex flex-wrap items-center gap-3 text-xs">
              {/* Episode Count */}
              <div className="flex items-center gap-1.5 text-zinc-400">
                <Mic2 className="h-3.5 w-3.5 text-emerald-500/70" />
                <span>
                  {podcast.episodeCount} {podcast.episodeCount === 1 ? 'episode' : 'episodes'}
                </span>
              </div>

              {/* Duration */}
              <div className="flex items-center gap-1.5 text-zinc-400">
                <Clock className="h-3.5 w-3.5 text-emerald-500/70" />
                <span>{formatDuration(podcast.targetDurationMinutes)}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Description */}
        {podcast.description && (
          <p className="mt-3 text-sm text-zinc-400 line-clamp-2 leading-relaxed">
            {podcast.description}
          </p>
        )}

        {/* Bottom Section: Last Episode + Subscribe */}
        <div className="mt-4 pt-3 border-t border-zinc-800/50 flex items-center justify-between">
          {/* Last Episode Date */}
          <div className="flex items-center gap-1.5 text-xs text-zinc-500">
            <Calendar className="h-3.5 w-3.5" />
            <span>Last episode: {formatRelativeTime(podcast.latestEpisodeAt)}</span>
          </div>

          {/* Subscribe Button */}
          <SubscribeButton
            podcastId={podcast.id}
            variant="ghost"
            size="sm"
            className={cn(
              'h-8 px-3 text-xs font-medium',
              'text-emerald-400 hover:text-emerald-300',
              'hover:bg-emerald-500/10',
              'border border-emerald-500/30 hover:border-emerald-500/50',
              'rounded-full',
              'transition-all duration-300'
            )}
          />
        </div>
      </div>

      {/* Bottom Accent Line */}
      <div
        className={cn(
          'absolute bottom-0 left-0 right-0 h-0.5',
          'bg-gradient-to-r from-transparent via-emerald-500 to-transparent',
          'opacity-0 transition-opacity duration-500',
          isHovered && 'opacity-100'
        )}
      />
    </Card>
  );
}
