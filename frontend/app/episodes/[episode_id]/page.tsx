import { notFound } from "next/navigation";
import { use } from "react";

interface EpisodeDetailPageProps {
  params: Promise<{
    episode_id: string;
  }>;
}

export default function EpisodeDetailPage({ params }: EpisodeDetailPageProps) {
  const { episode_id } = use(params);
  const episodeId = parseInt(episode_id);

  if (isNaN(episodeId)) {
    notFound();
  }

  return (
    <div className="p-8">
      <div className="max-w-4xl mx-auto text-center py-12">
        <h1 className="text-3xl font-bold mb-4">Episode Detail Page</h1>
        <p className="text-gray-600 dark:text-gray-400 mb-2">
          Episode ID: {episodeId}
        </p>
        <p className="text-lg text-gray-600 dark:text-gray-400">
          Full episode details coming in Module 5
        </p>
      </div>
    </div>
  );
}
