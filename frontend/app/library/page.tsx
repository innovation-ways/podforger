/**
 * Legacy Library Page - Redirect
 *
 * This page redirects to the authenticated library at /dashboard/library.
 * Kept for backwards compatibility with any existing links.
 */

import { redirect } from 'next/navigation';

export default function LibraryRedirectPage() {
  redirect('/dashboard/library');
}
