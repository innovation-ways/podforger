/**
 * New Episode Generation Page
 * Placeholder for episode generation workflow
 */

'use client';

import { useParams } from 'next/navigation';

export default function NewEpisodePage() {
  const params = useParams();
  const podcastId = params.id;

  return (
    <div className="container py-8">
      <h1 className="text-3xl font-bold mb-4">Generate New Episode</h1>
      <p className="text-muted-foreground">
        Episode generation page for podcast {podcastId} - Coming soon!
      </p>
    </div>
  );
}
