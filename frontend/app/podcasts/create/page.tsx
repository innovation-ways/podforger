/**
 * Podcast Creation Page - Redirects to main wizard
 */

'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function CreatePodcastPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace('/podcasts/new');
  }, [router]);

  return null;
}
