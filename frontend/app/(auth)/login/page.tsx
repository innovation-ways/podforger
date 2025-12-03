import { redirect } from 'next/navigation';

/**
 * Legacy Login Page Redirect
 *
 * F070: NextAuth.js Migration
 *
 * This page redirects to the new NextAuth signin page.
 * Kept as a redirect to handle:
 * - User bookmarks to /login
 * - External links pointing to /login
 * - Browser history
 */
export default function LoginPage() {
  redirect('/auth/signin');
}
