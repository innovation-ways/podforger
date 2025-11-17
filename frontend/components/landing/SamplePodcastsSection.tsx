"use client";

import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { getSamplePodcasts } from "@/lib/mock-data/podcasts";
import { FeaturedPodcastCard } from "@/components/landing/FeaturedPodcastCard";

interface SamplePodcastsSectionProps {
  className?: string;
}

export function SamplePodcastsSection({ className }: SamplePodcastsSectionProps) {
  const { samples } = getSamplePodcasts();

  return (
    <section
      id="explore"
      className={cn("py-16 px-4 md:py-24 bg-gray-50 dark:bg-gray-900/50", className)}
      data-testid="sample-podcasts-section"
    >
      <div className="max-w-7xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Explore Sample Podcasts
          </h2>
          <p className="text-lg text-gray-600 dark:text-gray-300">
            Listen to podcasts created by PodForger users
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {samples.map((podcast) => (
            <FeaturedPodcastCard
              key={podcast.id}
              podcast={podcast}
              onPlayClick={() => toast.info("Audio player coming soon!")}
            />
          ))}
        </div>

        <div className="text-center mt-8">
          <Button variant="outline" size="lg" asChild>
            <Link href="/register">Create Your Own Podcast</Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
