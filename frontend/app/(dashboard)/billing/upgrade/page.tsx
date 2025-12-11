/**
 * Legacy upgrade page - redirects to new unified upgrade page (F089)
 *
 * @deprecated Use /dashboard/upgrade instead
 *
 * This page maintains backwards compatibility for any existing bookmarks
 * or links to the old upgrade wizard URL.
 */
'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';

export default function LegacyUpgradePage() {
  const router = useRouter();

  useEffect(() => {
    // F089: Redirect to unified upgrade page
    router.replace('/dashboard/upgrade');
  }, [router]);

  return (
    <div className="flex items-center justify-center min-h-[400px]">
      <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      <span className="ml-2 text-muted-foreground">Redirecting...</span>
    </div>
  );
}
