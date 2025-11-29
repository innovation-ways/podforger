/**
 * Admin Layout
 *
 * Separate layout for admin panel with proper font loading.
 * Note: A browser console warning about "@import rules" may appear when using
 * React-Admin with Next.js Turbopack + Tailwind CSS. This is a known limitation
 * and does not affect functionality.
 */

import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Admin - PodForger',
  description: 'PodForger Admin Dashboard',
};

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <>
      {/* Load admin-specific fonts via link tags */}
      <link
        href="https://fonts.googleapis.com/css2?family=Sora:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap"
        rel="stylesheet"
      />
      {children}
    </>
  );
}
