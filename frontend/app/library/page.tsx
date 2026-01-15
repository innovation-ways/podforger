/**
 * Legacy Library Page - Redirect
 *
 * This page redirects to the authenticated library at /dashboard/library.
 * Kept for backwards compatibility with any existing links.
 * Preserves query parameters (e.g., ?tab=browse) in the redirect.
 */

import { redirect } from 'next/navigation';

interface PageProps {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

export default async function LibraryRedirectPage({ searchParams }: PageProps) {
  const params = await searchParams;
  const queryString = new URLSearchParams();

  // Preserve all query parameters
  for (const [key, value] of Object.entries(params)) {
    if (typeof value === 'string') {
      queryString.set(key, value);
    } else if (Array.isArray(value)) {
      value.forEach(v => queryString.append(key, v));
    }
  }

  const query = queryString.toString();
  redirect(`/dashboard/library${query ? `?${query}` : ''}`);
}
