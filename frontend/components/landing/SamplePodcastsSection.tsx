"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import Link from "next/link";
import Image from "next/image";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, Play, Headphones, Users } from "lucide-react";
import { useLandingPagePodcasts } from "@/lib/hooks/usePublicPodcasts";
import { Skeleton } from "@/components/ui/skeleton";

interface SamplePodcastsSectionProps {
  className?: string;
}

export function SamplePodcastsSection({ className }: SamplePodcastsSectionProps) {
  const { data, isLoading, error } = useLandingPagePodcasts();
  const [currentIndex, setCurrentIndex] = useState(0);
  const carouselRef = useRef<HTMLDivElement>(null);
  const [canScrollLeft, setCanScrollLeft] = useState(false);
  const [canScrollRight, setCanScrollRight] = useState(true);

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

  const handlePlayClick = (podcastTitle: string) => {
    toast.info(`Playing sample from "${podcastTitle}"`);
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
            className="flex gap-6 overflow-x-auto snap-x snap-mandatory scrollbar-hide pb-4 -mx-4 px-4"
            style={{ scrollbarWidth: 'none', msOverflowStyle: 'none' }}
          >
            {podcasts.map((podcast, index) => (
              <div
                key={podcast.podcast_id}
                className={cn(
                  "flex-shrink-0 w-72 md:w-80 snap-center transition-all duration-300",
                  index === currentIndex && "scale-105"
                )}
              >
                <PodcastCard
                  podcast={podcast}
                  featured={index === currentIndex}
                  onPlay={() => handlePlayClick(podcast.title)}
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
    </section>
  );
}

interface LandingPagePodcast {
  podcast_id: number;
  title: string;
  description: string | null;
  cover_image_url: string | null;
  subscriber_count: number;
  total_play_count: number;
  latest_episode: {
    episode_id: number;
    title: string;
    description: string | null;
    duration_seconds: number | null;
    audio_url: string | null;
    published_at: string | null;
  } | null;
}

interface PodcastCardProps {
  podcast: LandingPagePodcast;
  featured?: boolean;
  onPlay?: () => void;
}

function PodcastCard({ podcast, featured, onPlay }: PodcastCardProps) {
  const coverUrl = podcast.cover_image_url || '/assets/default_podcast_logo.png';
  const latestEpisode = podcast.latest_episode;

  const formatDuration = (seconds: number | null) => {
    if (!seconds) return '';
    const minutes = Math.floor(seconds / 60);
    return `${minutes} min`;
  };

  return (
    <Card
      className={cn(
        "group overflow-hidden transition-all duration-300",
        "border border-border/50 hover:border-primary/30",
        "hover:shadow-xl hover:shadow-primary/5",
        featured && "ring-2 ring-primary/50 shadow-xl shadow-primary/10"
      )}
    >
      <CardContent className="p-0">
        {/* Cover Image with Play Button */}
        <div className="relative aspect-square overflow-hidden">
          <Image
            src={coverUrl}
            alt={podcast.title}
            fill
            className="object-cover transition-transform duration-300 group-hover:scale-105"
          />
          {/* Play overlay */}
          <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
            <button
              onClick={onPlay}
              className="w-16 h-16 rounded-full bg-primary flex items-center justify-center transform scale-90 group-hover:scale-100 transition-transform focus:outline-none focus-visible:ring-4 focus-visible:ring-primary-foreground/50"
              aria-label={`Play ${podcast.title}`}
            >
              <Play className="w-7 h-7 text-primary-foreground ml-1" />
            </button>
          </div>
          {/* Featured badge */}
          {featured && (
            <div className="absolute top-3 left-3 px-3 py-1 rounded-full bg-primary text-primary-foreground text-xs font-semibold">
              Featured
            </div>
          )}
        </div>

        {/* Content */}
        <div className="p-4">
          <h3
            className="font-semibold text-lg mb-1 line-clamp-1 group-hover:text-primary transition-colors"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            {podcast.title}
          </h3>
          {podcast.description && (
            <p className="text-muted-foreground text-sm line-clamp-2 mb-3">
              {podcast.description}
            </p>
          )}

          {/* Stats */}
          <div className="flex items-center gap-4 text-xs text-muted-foreground">
            <span className="flex items-center gap-1">
              <Users className="w-3.5 h-3.5" />
              {podcast.subscriber_count}
            </span>
            {latestEpisode?.duration_seconds && (
              <span className="flex items-center gap-1">
                <Headphones className="w-3.5 h-3.5" />
                {formatDuration(latestEpisode.duration_seconds)}
              </span>
            )}
          </div>

          {/* Latest Episode */}
          {latestEpisode && (
            <div className="mt-3 pt-3 border-t border-border/50">
              <p className="text-xs text-muted-foreground mb-1">Latest Episode</p>
              <p className="text-sm font-medium line-clamp-1">{latestEpisode.title}</p>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
