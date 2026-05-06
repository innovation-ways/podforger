/**
 * PodcastDetailHero Component
 *
 * Spotify-inspired hero section for podcast detail page.
 * Features large cover art with gradient background, podcast info,
 * and action buttons in a visually striking layout.
 */

'use client';

import { useState } from 'react';
import Image from 'next/image';
import { useRouter } from 'next/navigation';
import { Podcast } from '@/lib/types/wizard';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import {
  Pencil,
  Archive,
  Trash2,
  RotateCcw,
  Calendar,
  Play,
  Globe,
  Clock,
  Info,
  ChevronDown,
  ChevronUp,
  Lock,
} from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { getCoverImageUrl } from '@/lib/utils/cover-image';

// Default podcast cover image
const DEFAULT_PODCAST_COVER = '/assets/default_podcast_logo.png';

// Language code to full name mapping
const LANGUAGE_NAMES: Record<string, string> = {
  en: 'English',
  es: 'Spanish',
  fr: 'French',
  de: 'German',
  it: 'Italian',
  pt: 'Portuguese',
  ja: 'Japanese',
  ko: 'Korean',
  zh: 'Chinese',
  nl: 'Dutch',
  ru: 'Russian',
  ar: 'Arabic',
};

const getLanguageName = (code: string): string => {
  return LANGUAGE_NAMES[code.toLowerCase()] || code.toUpperCase();
};

interface PodcastDetailHeroProps {
  podcast: Podcast;
  onArchive: () => void;
  onActivate: () => void;
  onDelete: () => void;
  onToggleActive?: (isActive: boolean) => void;
  isToggling?: boolean;
}

export function PodcastDetailHero({
  podcast,
  onArchive,
  onActivate,
  onDelete,
  onToggleActive,
  isToggling = false,
}: PodcastDetailHeroProps) {
  const router = useRouter();
  const [imageError, setImageError] = useState(false);
  const [showAiInstructions, setShowAiInstructions] = useState(false);  // F095: Toggle AI instructions visibility

  // Determine the cover image URL with fallback
  const resolvedCoverUrl = getCoverImageUrl(podcast.coverImageUrl);
  const coverImageUrl = imageError || !resolvedCoverUrl
    ? DEFAULT_PODCAST_COVER
    : resolvedCoverUrl;

  // Check if podcast is active (for the new toggle)
  const isPodcastActive = podcast.isActive ?? true;

  return (
    <div
      data-testid="podcast-detail-hero"
      className="relative overflow-hidden rounded-2xl mb-8"
    >
      {/* Gradient Background */}
      <div className="absolute inset-0 bg-gradient-to-b from-primary/20 via-background/80 to-background" />

      {/* Blurred Cover Art Background */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute inset-0 scale-110 blur-3xl opacity-30">
          <Image
            src={coverImageUrl}
            alt=""
            fill
            className="object-cover"
            onError={() => setImageError(true)}
            unoptimized
          />
        </div>
      </div>

      {/* Content */}
      <div className="relative z-10 p-8 md:p-12">
        <div className="flex flex-col lg:flex-row gap-8 items-start">
          {/* Cover Art */}
          <div className="flex-shrink-0 group">
            <div className="relative w-56 h-56 md:w-64 md:h-64 rounded-xl overflow-hidden shadow-2xl transition-transform duration-500 group-hover:scale-105 group-hover:shadow-[0_0_40px_rgba(29,185,84,0.3)]">
              <Image
                src={coverImageUrl}
                alt={podcast.title}
                fill
                className="object-cover"
                data-testid="podcast-cover-image"
                onError={() => setImageError(true)}
                unoptimized
                priority
              />

              {/* Play Button Overlay */}
              <div className="absolute inset-0 flex items-center justify-center bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                <button
                  className="w-16 h-16 rounded-full bg-primary flex items-center justify-center transform hover:scale-110 transition-transform shadow-lg"
                  onClick={() => router.push(`/podcasts/${podcast.podcastId}/episodes`)}
                  aria-label="View episodes"
                >
                  <Play className="w-7 h-7 text-primary-foreground ml-1" />
                </button>
              </div>
            </div>
          </div>

          {/* Podcast Info */}
          <div className="flex-1 min-w-0">
            {/* Type Label */}
            <span className="text-label text-primary mb-2 block">
              Podcast
            </span>

            {/* Title */}
            <h1
              data-testid="podcast-title"
              className="text-display-md text-foreground mb-4 truncate"
            >
              {podcast.title}
            </h1>

            {/* Description */}
            <p
              data-testid="podcast-description"
              className="text-body-lg text-muted-foreground mb-4 line-clamp-2"
            >
              {podcast.description}
            </p>

            {/* F095: AI Generation Instructions (owner-only) */}
            {podcast.descriptionLlm && (
              <div className="mb-6" data-testid="ai-instructions-section">
                <button
                  type="button"
                  onClick={() => setShowAiInstructions(!showAiInstructions)}
                  className="flex items-center gap-2 text-sm text-primary hover:text-primary/80 transition-colors"
                  aria-expanded={showAiInstructions}
                  aria-controls="ai-instructions-content"
                >
                  <Info className="w-4 h-4" />
                  <span>AI Generation Instructions</span>
                  {showAiInstructions ? (
                    <ChevronUp className="w-4 h-4" />
                  ) : (
                    <ChevronDown className="w-4 h-4" />
                  )}
                </button>
                {showAiInstructions && (
                  <div
                    id="ai-instructions-content"
                    className="mt-2 p-3 rounded-lg bg-muted/50 border border-border"
                  >
                    <p className="text-sm text-muted-foreground whitespace-pre-wrap">
                      {podcast.descriptionLlm}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* Metadata Row */}
            <div className="flex flex-wrap items-center gap-4 mb-6">
              {/* Status Badge */}
              <Badge
                data-testid="status-badge"
                variant={podcast.status === 'active' ? 'default' : 'secondary'}
                className={`
                  px-3 py-1 text-sm font-medium
                  ${podcast.status === 'active'
                    ? 'bg-primary/20 text-primary border border-primary/30'
                    : 'bg-muted text-muted-foreground'
                  }
                `}
              >
                {podcast.status === 'active' ? 'Active' : 'Archived'}
              </Badge>

              {/* Public/Private Visibility Indicator */}
              <TooltipProvider delayDuration={300}>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Badge
                      data-testid="visibility-badge"
                      variant="outline"
                      className={`
                        px-3 py-1 text-sm font-medium cursor-default
                        ${podcast.isPublic
                          ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                          : 'bg-muted/50 text-muted-foreground border-border'
                        }
                      `}
                    >
                      {podcast.isPublic ? (
                        <>
                          <Globe className="w-3.5 h-3.5 mr-1.5" />
                          Public
                        </>
                      ) : (
                        <>
                          <Lock className="w-3.5 h-3.5 mr-1.5" />
                          Private
                        </>
                      )}
                    </Badge>
                  </TooltipTrigger>
                  <TooltipContent side="bottom" className="text-xs max-w-xs">
                    {podcast.isPublic
                      ? 'This podcast and its episodes are visible in the public library'
                      : 'This podcast is only visible to you'}
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>

              {/* Language */}
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <Globe className="w-4 h-4" />
                <span className="text-body-sm">{getLanguageName(podcast.language)}</span>
              </div>

              {/* Duration */}
              <div className="flex items-center gap-1.5 text-muted-foreground">
                <Clock className="w-4 h-4" />
                <span className="text-body-sm">{podcast.targetDurationMinutes} min target</span>
              </div>

              {/* Created Date */}
              <span className="text-body-sm text-muted-foreground">
                Created {new Date(podcast.createdDate).toLocaleDateString()}
              </span>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center gap-3">
              {/* Activate/Deactivate Toggle */}
              {onToggleActive && (
                <div className="flex items-center gap-2 px-4 py-2 rounded-lg bg-secondary/50 border border-border">
                  <span className="text-body-sm text-muted-foreground">
                    {isPodcastActive ? 'Enabled' : 'Disabled'}
                  </span>
                  <Switch
                    data-testid="activate-toggle"
                    checked={isPodcastActive}
                    onCheckedChange={onToggleActive}
                    disabled={isToggling}
                    className="data-[state=checked]:bg-primary"
                  />
                </div>
              )}

              {/* Edit Button */}
              <Button
                data-testid="edit-podcast-button"
                onClick={() => router.push(`/podcasts/${podcast.podcastId}/edit`)}
                variant="default"
                size="default"
                className="bg-primary hover:bg-primary/90 text-primary-foreground gap-2"
              >
                <Pencil className="w-4 h-4" />
                Edit Podcast
              </Button>

              {/* Schedules Button */}
              <Button
                data-testid="schedules-button"
                onClick={() => router.push(`/podcasts/${podcast.podcastId}/settings?tab=schedules`)}
                variant="outline"
                size="default"
                className="gap-2"
              >
                <Calendar className="w-4 h-4" />
                Schedules
              </Button>

              {/* Archive/Activate Button */}
              {podcast.status === 'active' ? (
                <Button
                  data-testid="archive-podcast-button"
                  onClick={onArchive}
                  variant="outline"
                  size="default"
                  className="gap-2"
                >
                  <Archive className="w-4 h-4" />
                  Archive
                </Button>
              ) : (
                <Button
                  data-testid="activate-podcast-button"
                  onClick={onActivate}
                  variant="outline"
                  size="default"
                  className="gap-2"
                >
                  <RotateCcw className="w-4 h-4" />
                  Unarchive
                </Button>
              )}

              {/* Delete Button */}
              <Button
                data-testid="delete-podcast-button"
                onClick={onDelete}
                variant="destructive"
                size="default"
                className="gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Delete
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Gradient Accent */}
      <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-primary via-primary/50 to-transparent" />
    </div>
  );
}
