'use client';

import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { usePodcast } from '@/lib/hooks/usePodcasts';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { ArrowLeft, Calendar, AlertCircle } from 'lucide-react';
import { ScheduleList } from '@/components/schedules';

export default function PodcastSettingsPage() {
  const router = useRouter();
  const params = useParams();

  const podcastId = params?.id ? parseInt(params.id as string, 10) : undefined;

  const { data: podcast, isLoading, error } = usePodcast(podcastId);

  // Loading state
  if (isLoading) {
    return (
      <div className="container mx-auto py-8 px-4">
        <Skeleton className="h-8 w-48 mb-6" />
        <Skeleton className="h-12 w-full mb-6" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  // Error state
  if (error || !podcast || !podcastId) {
    return (
      <div className="container mx-auto py-8 px-4">
        <div className="flex flex-col items-center justify-center py-12 px-4 bg-red-50 dark:bg-red-900/20 rounded-lg">
          <AlertCircle className="w-16 h-16 text-red-600 dark:text-red-400 mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
            Podcast not found
          </h2>
          <p className="text-gray-600 dark:text-gray-300 mb-6 text-center">
            The podcast you&apos;re looking for doesn&apos;t exist or you don&apos;t have permission to view it.
          </p>
          <Button onClick={() => router.push('/dashboard/podcasts')} variant="default">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Podcasts
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto py-8 px-4">
      {/* Back button */}
      <div className="mb-6">
        <Link href={`/podcasts/${podcastId}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to {podcast.title}
          </Button>
        </Link>
      </div>

      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold flex items-center gap-2">
          <Calendar className="w-8 h-8" />
          Episode Schedules
        </h1>
        <p className="text-gray-500 dark:text-gray-400 mt-1">
          Manage schedules for &quot;{podcast.title}&quot;
        </p>
      </div>

      {/* Schedules */}
      <ScheduleList podcastId={podcastId} podcastTitle={podcast.title} />
    </div>
  );
}
