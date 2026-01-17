"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import Link from "next/link";
import Image from "next/image";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, Play, Pause, Headphones, Users, Mic, Calendar, User } from "lucide-react";
import { useLandingPagePodcasts } from "@/lib/hooks/usePublicPodcasts";
import { Skeleton } from "@/components/ui/skeleton";
import { getPersonalityTraitsText } from "@/lib/utils/personality-traits";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { Badge } from "@/components/ui/badge";

interface SamplePodcastsSectionProps {
  className?: string;
}

export function SamplePodcastsSection({ className }: SamplePodcastsSectionProps) {
  const { data, isLoading, error } = useLandingPagePodcasts();
  const [currentIndex, setCurrentIndex] = useState(0);
  const carouselRef = useRef<HTMLDivElement>(null);
  const [canScrollLeft, setCanScrollLeft] = useState(false);
  const [canScrollRight, setCanScrollRight] = useState(true);

  // Audio state
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [playingPodcastId, setPlayingPodcastId] = useState<number | null>(null);

  // Modal state
  const [selectedPodcast, setSelectedPodcast] = useState<LandingPagePodcast | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);

  const handleShowMore = (podcast: LandingPagePodcast) => {
    setSelectedPodcast(podcast);
    setIsModalOpen(true);
  };

  const handleModalPlayClick = () => {
    if (selectedPodcast) {
      handlePlayClick(selectedPodcast);
    }
  };

  const podcasts = data?.podcasts ?? [];
  const totalPodcasts = podcasts.length;

  // Update scroll state
  const updateScrollState = useCallback(() => {
    if (carouselRef.current) {
      const { scrollLeft, scrollWidth, clientWidth } = carouselRef.current;
      setCanScrollLeft(scrollLeft > 10);
      setCanScrollRight(scrollLeft < scrollWidth - clientWidth - 10);
    }
  }, []);

  useEffect(() => {
    const carousel = carouselRef.current;
    if (carousel) {
      carousel.addEventListener('scroll', updateScrollState);
      updateScrollState();
      return () => carousel.removeEventListener('scroll', updateScrollState);
    }
  }, [updateScrollState, totalPodcasts]);

  const scrollToIndex = (index: number) => {
    if (carouselRef.current) {
      const cardWidth = carouselRef.current.scrollWidth / Math.max(totalPodcasts, 1);
      carouselRef.current.scrollTo({
        left: cardWidth * index,
        behavior: 'smooth',
      });
      setCurrentIndex(index);
    }
  };

  const next = () => {
    if (currentIndex < totalPodcasts - 1) {
      scrollToIndex(currentIndex + 1);
    }
  };

  const prev = () => {
    if (currentIndex > 0) {
      scrollToIndex(currentIndex - 1);
    }
  };

  // Cleanup audio on unmount
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  const handlePlayClick = (podcast: LandingPagePodcast) => {
    const audioUrl = podcast.latestEpisode?.audioUrl;

    // If no audio available, show info toast
    if (!audioUrl) {
      toast.info(`No audio available for "${podcast.title}"`);
      return;
    }

    // If same podcast is playing, pause it
    if (playingPodcastId === podcast.podcastId && audioRef.current) {
      audioRef.current.pause();
      setPlayingPodcastId(null);
      return;
    }

    // Stop any currently playing audio
    if (audioRef.current) {
      audioRef.current.pause();
    }

    // Extract episode ID and use frontend's audio proxy (same-origin)
    // Backend returns: /api/v1/episodes/120/audio
    // Frontend proxy: /api/episodes/120/audio
    const episodeIdMatch = audioUrl.match(/episodes\/(\d+)\/audio/);
    if (!episodeIdMatch) {
      toast.error(`Invalid audio URL for "${podcast.title}"`);
      return;
    }
    const episodeId = episodeIdMatch[1];
    // Use frontend's audio proxy for same-origin requests
    const fullAudioUrl = `/api/episodes/${episodeId}/audio`;

    // Create and play audio
    const audio = new Audio(fullAudioUrl);
    audioRef.current = audio;

    audio.oncanplay = () => {
      audio.play();
      setPlayingPodcastId(podcast.podcastId);
      toast.success(`Playing "${podcast.title}"`);
    };

    audio.onerror = () => {
      // Audio requires authentication - suggest signing in
      toast.info(`Sign in to listen to "${podcast.title}"`, {
        action: {
          label: "Sign In",
          onClick: () => window.location.href = "/auth/signin",
        },
      });
      setPlayingPodcastId(null);
    };

    audio.onended = () => {
      setPlayingPodcastId(null);
    };

    audio.load();
  };

  // Loading state
  if (isLoading) {
    return (
      <section
        id="explore"
        className={cn("py-20 overflow-hidden", className)}
        data-testid="sample-podcasts-section"
      >
        <div className="container mx-auto px-4">
          <h2
            className="text-3xl md:text-4xl font-bold text-center mb-12"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            Listen Now
          </h2>
          <div className="flex gap-6 justify-center">
            {[1, 2, 3].map((i) => (
              <div key={i} className="w-80 flex-shrink-0">
                <Skeleton className="h-80 w-full rounded-2xl" />
              </div>
            ))}
          </div>
        </div>
      </section>
    );
  }

  // Error state
  if (error) {
    return (
      <section
        id="explore"
        className={cn("py-20 overflow-hidden", className)}
        data-testid="sample-podcasts-section"
      >
        <div className="container mx-auto px-4 text-center">
          <h2
            className="text-3xl md:text-4xl font-bold mb-4"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            Listen Now
          </h2>
          <p className="text-muted-foreground mb-8">Unable to load podcasts at this time.</p>
          <Button variant="outline" onClick={() => window.location.reload()}>
            Try Again
          </Button>
        </div>
      </section>
    );
  }

  // Empty state
  if (!totalPodcasts) {
    return (
      <section
        id="explore"
        className={cn("py-20 overflow-hidden", className)}
        data-testid="sample-podcasts-section"
      >
        <div className="container mx-auto px-4 text-center">
          <h2
            className="text-3xl md:text-4xl font-bold mb-4"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            Listen Now
          </h2>
          <p className="text-muted-foreground mb-8">Featured podcasts coming soon!</p>
          <Button asChild variant="outline">
            <Link href="/register">Create Your Own Podcast</Link>
          </Button>
        </div>
      </section>
    );
  }

  return (
    <section
      id="explore"
      className={cn("py-20 overflow-x-hidden", className)}
      data-testid="sample-podcasts-section"
    >
      <div className="container mx-auto px-4">
        <h2
          className="text-3xl md:text-4xl font-bold text-center mb-12"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          Listen Now
        </h2>

        <div className="relative" data-testid="podcast-carousel">
          {/* Navigation arrows */}
          {canScrollLeft && (
            <Button
              variant="outline"
              size="icon"
              onClick={prev}
              className="absolute left-2 md:left-4 top-1/2 -translate-y-1/2 z-10 rounded-full bg-background/80 backdrop-blur-sm shadow-lg hover:bg-background"
              data-testid="carousel-prev"
              aria-label="Previous podcast"
            >
              <ChevronLeft className="w-5 h-5" />
            </Button>
          )}

          {canScrollRight && totalPodcasts > 1 && (
            <Button
              variant="outline"
              size="icon"
              onClick={next}
              className="absolute right-2 md:right-4 top-1/2 -translate-y-1/2 z-10 rounded-full bg-background/80 backdrop-blur-sm shadow-lg hover:bg-background"
              data-testid="carousel-next"
              aria-label="Next podcast"
            >
              <ChevronRight className="w-5 h-5" />
            </Button>
          )}

          {/* Carousel container */}
          <div
            ref={carouselRef}
            className="flex gap-6 overflow-x-auto snap-x snap-mandatory scrollbar-hide pb-4 pt-12 -mx-4 px-4"
            style={{ scrollbarWidth: 'none', msOverflowStyle: 'none' }}
          >
            {podcasts.map((podcast, index) => (
              <div
                key={podcast.podcastId}
                className="flex-shrink-0 w-72 md:w-80 snap-center"
              >
                <PodcastCard
                  podcast={podcast}
                  featured={index === currentIndex}
                  isPlaying={playingPodcastId === podcast.podcastId}
                  onPlay={() => handlePlayClick(podcast)}
                  onShowMore={() => handleShowMore(podcast)}
                />
              </div>
            ))}
          </div>
        </div>

        {/* Dots indicator */}
        {totalPodcasts > 1 && (
          <div className="flex justify-center gap-2 mt-6">
            {podcasts.map((_, index) => (
              <button
                key={index}
                onClick={() => scrollToIndex(index)}
                className={cn(
                  "w-2 h-2 rounded-full transition-all duration-300",
                  "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2",
                  index === currentIndex
                    ? "bg-primary w-6"
                    : "bg-muted-foreground/30 hover:bg-muted-foreground/50"
                )}
                aria-label={`Go to podcast ${index + 1}`}
              />
            ))}
          </div>
        )}

        <div className="text-center mt-8">
          <Button variant="outline" size="lg" asChild>
            <Link href="/register">Create Your Own Podcast</Link>
          </Button>
        </div>
      </div>

      {/* Podcast Info Modal */}
      <Dialog open={isModalOpen} onOpenChange={setIsModalOpen}>
        <DialogContent
          className="sm:max-w-lg"
          data-testid="podcast-info-modal"
        >
          {selectedPodcast && (
            <>
              <DialogHeader>
                <DialogTitle
                  className="text-xl font-bold"
                  style={{ fontFamily: 'var(--font-clash)' }}
                >
                  {selectedPodcast.title}
                </DialogTitle>
                <DialogDescription className="sr-only">
                  Details about {selectedPodcast.title} podcast
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-4 mt-2">
                {/* About Section */}
                <div>
                  <h4 className="text-sm font-semibold text-muted-foreground mb-2 flex items-center gap-2">
                    <Mic className="w-4 h-4" />
                    About
                  </h4>
                  <p className="text-sm leading-relaxed">
                    {selectedPodcast.description || 'No description available.'}
                  </p>
                </div>

                {/* Latest Episode Section */}
                {selectedPodcast.latestEpisode && (
                  <div className="bg-muted/50 rounded-lg p-4">
                    <h4 className="text-sm font-semibold text-muted-foreground mb-2 flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      Latest Episode
                    </h4>
                    <p className="text-sm font-medium mb-1">
                      {selectedPodcast.latestEpisode.title}
                    </p>
                    <div className="flex items-center gap-3 text-xs text-muted-foreground">
                      {selectedPodcast.latestEpisode.publicPublishedDate && (
                        <span>
                          {new Date(selectedPodcast.latestEpisode.publicPublishedDate).toLocaleDateString('en-US', {
                            month: 'short',
                            day: 'numeric',
                            year: 'numeric'
                          })}
                        </span>
                      )}
                      {selectedPodcast.latestEpisode.durationSeconds && (
                        <span className="flex items-center gap-1">
                          <Headphones className="w-3 h-3" />
                          {Math.floor(selectedPodcast.latestEpisode.durationSeconds / 60)} min
                        </span>
                      )}
                    </div>
                  </div>
                )}

                {/* Hosts Section */}
                <div>
                  <h4 className="text-sm font-semibold text-muted-foreground mb-2 flex items-center gap-2">
                    <Users className="w-4 h-4" />
                    Hosts
                  </h4>
                  {selectedPodcast.casters && selectedPodcast.casters.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {selectedPodcast.casters.map((caster) => (
                        <CasterAvatar key={caster.casterId} caster={caster} />
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      AI-generated hosts create engaging dialogue, bringing each story to life with natural conversation.
                    </p>
                  )}
                </div>

                {/* Play Button */}
                {selectedPodcast.latestEpisode?.audioUrl && (
                  <Button
                    onClick={handleModalPlayClick}
                    className="w-full"
                    data-testid="modal-play-button"
                  >
                    <Play className="w-4 h-4 mr-2" />
                    {playingPodcastId === selectedPodcast.podcastId ? 'Now Playing' : 'Play Latest Episode'}
                  </Button>
                )}
              </div>
            </>
          )}
        </DialogContent>
      </Dialog>
    </section>
  );
}

// Type definitions
interface LandingPageCaster {
  casterId: number;
  casterName: string;
  role: 'host' | 'guest';
  avatarUrl: string | null;
  personalityTraits: string | null;
}

interface LandingPagePodcast {
  podcastId: number;
  title: string;
  description: string | null;
  coverImageUrl: string | null;
  subscriberCount: number;
  totalPlayCount: number;
  latestEpisode: {
    episodeId: number;
    title: string;
    description: string | null;
    durationSeconds: number | null;
    audioUrl: string | null;
    publishedDate: string | null;
    publicPublishedDate: string | null;
  } | null;
  casters?: LandingPageCaster[];
}

// Caster Avatar Component with Popover
interface CasterAvatarProps {
  caster: LandingPageCaster;
}

function CasterAvatar({ caster }: CasterAvatarProps) {
  const [imageError, setImageError] = useState(false);
  const defaultAvatar = '/assets/default_caster_logo.png';
  // Use default avatar directly to avoid CORS issues with backend avatarUrl
  // Backend avatarUrl points to http://localhost:8000 which causes CSP violations
  const avatarUrl = imageError ? defaultAvatar : defaultAvatar;

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          className="flex items-center gap-2 px-3 py-2 rounded-lg bg-muted/50 hover:bg-muted transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
          data-testid={`caster-avatar-${caster.casterId}`}
        >
          <div className="relative w-8 h-8 rounded-full overflow-hidden bg-muted flex-shrink-0">
            <Image
              src={avatarUrl}
              alt={caster.casterName}
              fill
              className="object-cover"
              onError={() => setImageError(true)}
              unoptimized
            />
          </div>
          <span className="text-sm font-medium">{caster.casterName}</span>
          <Badge variant="outline" className="text-xs capitalize">
            {caster.role}
          </Badge>
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-72" align="start">
        <div className="space-y-3">
          {/* Header with avatar and name */}
          <div className="flex items-start gap-3">
            <div className="relative w-12 h-12 rounded-full overflow-hidden bg-muted flex-shrink-0">
              <Image
                src={avatarUrl}
                alt={caster.casterName}
                fill
                className="object-cover"
                onError={() => setImageError(true)}
                unoptimized
              />
            </div>
            <div>
              <h4 className="font-semibold">{caster.casterName}</h4>
              <Badge
                variant={caster.role === 'host' ? 'default' : 'secondary'}
                className="capitalize mt-1"
              >
                <Mic className="h-3 w-3 mr-1" />
                {caster.role}
              </Badge>
            </div>
          </div>

          {/* Personality Traits */}
          {getPersonalityTraitsText(caster.personalityTraits) && (
            <div>
              <p className="text-sm text-muted-foreground">
                {getPersonalityTraitsText(caster.personalityTraits)}
              </p>
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}

interface PodcastCardProps {
  podcast: LandingPagePodcast;
  featured?: boolean;
  isPlaying?: boolean;
  onPlay?: () => void;
  onShowMore?: () => void;
}

function PodcastCard({ podcast, featured, isPlaying, onPlay, onShowMore }: PodcastCardProps) {
  const [imageError, setImageError] = useState(false);
  const coverUrl = imageError ? '/assets/default_podcast_logo.png' : (podcast.coverImageUrl || '/assets/default_podcast_logo.png');
  const latestEpisode = podcast.latestEpisode;

  const formatDuration = (seconds: number | null) => {
    if (!seconds) return '';
    const minutes = Math.floor(seconds / 60);
    return `${minutes} min`;
  };

  return (
    <Card
      className={cn(
        "group overflow-visible transition-all duration-300",
        "border border-border/50 hover:border-primary/30",
        "hover:shadow-xl hover:shadow-primary/5",
        featured && "ring-2 ring-primary/50 shadow-xl shadow-primary/10 mt-1",
        isPlaying && "ring-2 ring-primary shadow-lg shadow-primary/20"
      )}
      data-testid="podcast-card"
    >
      <CardContent className="p-0 flex flex-col h-[340px] overflow-hidden rounded-2xl">
        {/* Cover Image with Play Button - fixed height with proper image handling */}
        <div className="relative h-32 overflow-hidden flex-shrink-0 bg-muted">
          <Image
            src={coverUrl}
            alt={podcast.title}
            fill
            className="object-contain transition-transform duration-300 group-hover:scale-105"
            onError={() => setImageError(true)}
            unoptimized
          />
          {/* Play overlay */}
          <div className={cn(
            "absolute inset-0 bg-black/40 transition-opacity flex items-center justify-center",
            isPlaying ? "opacity-100" : "opacity-0 group-hover:opacity-100"
          )}>
            <button
              onClick={onPlay}
              className="w-14 h-14 rounded-full bg-primary flex items-center justify-center transform scale-90 group-hover:scale-100 transition-transform focus:outline-none focus-visible:ring-4 focus-visible:ring-primary-foreground/50"
              aria-label={isPlaying ? `Pause ${podcast.title}` : `Play ${podcast.title}`}
              data-testid="play-button"
            >
              {isPlaying ? (
                <Pause className="w-6 h-6 text-primary-foreground" />
              ) : (
                <Play className="w-6 h-6 text-primary-foreground ml-1" />
              )}
            </button>
          </div>
          {/* Featured badge */}
          {featured && (
            <div className="absolute top-2 left-2 px-2 py-0.5 rounded-full bg-primary text-primary-foreground text-xs font-semibold">
              Featured
            </div>
          )}
        </div>

        {/* Content - fixed layout with consistent spacing */}
        <div className="p-3 flex-1 flex flex-col min-h-0">
          <h3
            className="font-semibold text-sm mb-1 line-clamp-1 group-hover:text-primary transition-colors"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            {podcast.title}
          </h3>

          {/* Description with "more" button */}
          <div className="mb-2 h-10">
            <p className="text-muted-foreground text-xs leading-4">
              <span className="line-clamp-2">
                {(podcast.description || 'AI-generated podcast with engaging content.').slice(0, 80)}...
              </span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onShowMore?.();
                }}
                className="text-primary text-xs font-medium hover:underline cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 rounded"
                aria-label={`Show more about ${podcast.title}`}
                data-testid="show-more-button"
              >
                more
              </button>
            </p>
          </div>

          {/* Stats */}
          <div className="flex items-center gap-3 text-xs text-muted-foreground mb-2">
            <span className="flex items-center gap-1">
              <Users className="w-3 h-3" />
              {podcast.subscriberCount}
            </span>
            {latestEpisode?.durationSeconds && (
              <span className="flex items-center gap-1">
                <Headphones className="w-3 h-3" />
                {formatDuration(latestEpisode.durationSeconds)}
              </span>
            )}
          </div>

          {/* Latest Episode - fixed at bottom with consistent height */}
          <div className="mt-auto pt-2 border-t border-border/50 h-12">
            {latestEpisode ? (
              <>
                <p className="text-xs text-muted-foreground mb-0.5">Latest Episode</p>
                <p className="text-xs font-medium line-clamp-1">{latestEpisode.title}</p>
              </>
            ) : (
              <p className="text-xs text-muted-foreground">No episodes yet</p>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
