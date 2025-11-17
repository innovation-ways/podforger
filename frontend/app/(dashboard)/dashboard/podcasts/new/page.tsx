/**
 * Create Podcast Page (Dashboard Route)
 * Redirects to the podcast creation wizard
 */

'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';

export default function CreatePodcastPage() {
  const router = useRouter();

  useEffect(() => {
    // Redirect to the podcast creation wizard
    router.replace('/podcasts/new');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex items-center justify-center h-screen">
      <div className="text-center">
        <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2 text-purple-600" />
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Redirecting to podcast creation...
        </p>
      </div>
    </div>
  );
}
