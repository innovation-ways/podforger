"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { FeaturedPodcast, SamplePodcast } from "@/lib/mock-data/podcasts";

interface FeaturedPodcastCardProps {
  podcast: FeaturedPodcast | SamplePodcast;
  onPlayClick?: () => void;
  className?: string;
}

export function FeaturedPodcastCard({ podcast, onPlayClick, className }: FeaturedPodcastCardProps) {
  const handlePlayClick = () => {
    if (onPlayClick) {
      onPlayClick();
    } else {
      toast.info("Audio player coming soon!");
    }
  };

  return (
    <Card className={cn("overflow-hidden", className)} data-testid="featured-podcast-card">
      <div className="relative aspect-video">
        <Image
          src={podcast.imageUrl}
          alt={`${podcast.title} thumbnail`}
          fill
          className="object-cover"
        />

        {/* Play Button Overlay (non-functional) */}
        <Button
          size="icon"
          variant="secondary"
          className="absolute inset-0 m-auto w-16 h-16 rounded-full"
          onClick={handlePlayClick}
          aria-label={`Play ${podcast.title}`}
        >
          <PlayIcon className="w-8 h-8" />
        </Button>
      </div>

      <CardHeader>
        <CardTitle>{podcast.title}</CardTitle>
        <CardDescription>{podcast.description}</CardDescription>
      </CardHeader>

      <CardContent>
        <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
          <span>{podcast.episodeCount} episodes</span>
          <span>•</span>
          <span>{podcast.category}</span>
          <span>•</span>
          <span>{podcast.updateFrequency}</span>
        </div>
      </CardContent>
    </Card>
  );
}
