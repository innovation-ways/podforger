/**
 * EnhancedEpisodeCard Component
 * Premium episode card with waveform accent and smooth animations
 * Audio-First Editorial design aesthetic
 */

'use client';

import { useState } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Play, Pause } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import { Waveform } from './Waveform';
import type { PublicEpisodeItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/types/episode';

interface EnhancedEpisodeCardProps {
  episode: PublicEpisodeItem;
  featured?: boolean;
  onPlayClick?: () => void;
  isPlaying?: boolean;
}

export function EnhancedEpisodeCard({
  episode,
  featured = false,
  onPlayClick,
  isPlaying = false
}: EnhancedEpisodeCardProps) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <Card
      data-testid="episode-card"
      data-featured={featured}
      className={`
        episode-card group relative overflow-hidden
        bg-[var(--color-bg-tertiary)] border-[var(--color-border-subtle)]
        transition-all duration-300 ease-out
        hover:border-[var(--color-accent-primary)]
        hover:shadow-[0_0_30px_rgba(99,102,241,0.2)]
        ${featured ? 'featured' : ''}
      `}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Waveform Background Decoration */}
      <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500">
        <Waveform
          color="var(--color-accent-primary)"
          opacity={0.1}
          height={featured ? 120 : 80}
          animated={isHovered}
        />
      </div>

      {/* Content Container */}
      <div className={`relative z-10 ${featured ? 'p-8' : 'p-6'} flex ${featured ? 'flex-col md:flex-row' : 'flex-col'} gap-6`}>
        {/* Cover Art */}
        <div className={`shrink-0 ${featured ? 'md:w-1/3' : 'w-full'}`}>
          <div
            className="
              relative aspect-square rounded-lg overflow-hidden
              transition-transform duration-500 ease-out
              group-hover:scale-105
            "
          >
            {episode.podcast.cover_image_url ? (
              <Image
                src={episode.podcast.cover_image_url}
                alt={episode.title}
                fill
                sizes={featured ? "(max-width: 768px) 100vw, 33vw" : "(max-width: 768px) 100vw, 50vw"}
                className="object-cover"
              />
            ) : (
              <div className="w-full h-full bg-gradient-to-br from-[var(--color-accent-primary)] to-[var(--color-accent-tertiary)] flex items-center justify-center">
                <Play className="w-12 h-12 text-white opacity-50" />
              </div>
            )}

            {/* Play Button Overlay */}
            <div
              className="
                absolute inset-0 flex items-center justify-center
                bg-black/50 backdrop-blur-sm
                opacity-0 group-hover:opacity-100
                transition-opacity duration-300
              "
            >
              <Button
                size="lg"
                onClick={onPlayClick}
                className="
                  rounded-full w-16 h-16
                  bg-[var(--color-accent-primary)]
                  hover:bg-[var(--color-accent-secondary)]
                  hover:scale-110
                  transition-all duration-300
                "
                aria-label={isPlaying ? "Pause episode" : "Play episode"}
              >
                {isPlaying ? (
                  <Pause className="w-6 h-6" />
                ) : (
                  <Play className="w-6 h-6 ml-1" />
                )}
              </Button>
            </div>
          </div>
        </div>

        {/* Episode Information */}
        <div className={`flex-1 flex flex-col ${featured ? 'md:w-2/3' : 'w-full'}`}>
          {/* Metadata Bar */}
          <div className="flex items-center gap-3 mb-3">
            <span className="label text-[var(--color-accent-primary)]">
              Episode {episode.episode_number}
            </span>
            <span className="text-[var(--color-text-tertiary)] text-sm">•</span>
            <span className="body-small text-[var(--color-text-secondary)]">
              {formatDuration(episode.audio_duration_seconds)}
            </span>
            {episode.podcast.content_areas && episode.podcast.content_areas.length > 0 && (
              <>
                <span className="text-[var(--color-text-tertiary)] text-sm">•</span>
                <span className="label text-[var(--color-accent-secondary)]">
                  {episode.podcast.content_areas[0].name}
                </span>
              </>
            )}
          </div>

          {/* Episode Title */}
          <Link
            href={`/podcasts/${episode.podcast_id}/episodes/${episode.episode_id}`}
            className="group-title"
          >
            <h3
              className={`
                ${featured ? 'heading-section' : 'heading-card'}
                text-[var(--color-text-primary)]
                mb-2 line-clamp-2
                transition-colors duration-200
                group-hover:text-[var(--color-accent-primary)]
              `}
            >
              {episode.title}
            </h3>
          </Link>

          {/* Episode Description */}
          {episode.description && (
            <p
              className={`
                body-base text-[var(--color-text-secondary)]
                mb-4 ${featured ? 'line-clamp-4' : 'line-clamp-2'}
              `}
            >
              {episode.description}
            </p>
          )}

          {/* Podcast & Creator Info */}
          <div className="mt-auto pt-4 border-t border-[var(--color-border-subtle)]">
            <div className="flex items-center justify-between">
              <div>
                <p className="body-small text-[var(--color-text-primary)] font-medium">
                  {episode.podcast.title}
                </p>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  by {episode.creator.full_name}
                </p>
              </div>

              {/* Action Buttons */}
              <div className="flex gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onPlayClick}
                  className="opacity-0 group-hover:opacity-100 transition-opacity duration-300"
                  aria-label="Play episode"
                >
                  <Play className="w-4 h-4 mr-2" />
                  Play
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Gradient Accent Line (Bottom) */}
      <div
        className="
          absolute bottom-0 left-0 right-0 h-1
          bg-gradient-to-r from-[var(--color-accent-primary)] via-[var(--color-accent-secondary)] to-[var(--color-accent-tertiary)]
          opacity-0 group-hover:opacity-100
          transition-opacity duration-500
        "
      />
    </Card>
  );
}
