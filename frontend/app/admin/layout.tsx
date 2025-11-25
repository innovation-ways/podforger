/**
 * Admin Layout
 *
 * Separate layout for admin panel with proper font loading
 * to avoid CSS @import order issues with MUI/emotion.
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
      {/* Load admin-specific fonts via link tags to avoid @import issues */}
      <link
        href="https://fonts.googleapis.com/css2?family=Sora:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap"
        rel="stylesheet"
      />
      {children}
    </>
  );
}
