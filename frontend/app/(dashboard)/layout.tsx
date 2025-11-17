'use client';

import { ProtectedRoute } from '@/components/auth/ProtectedRoute';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ProtectedRoute>
      <div className="flex min-h-screen">
        <main id="main-content" role="main" tabIndex={-1} className="flex-1 w-full">
          {children}
        </main>
      </div>
    </ProtectedRoute>
  );
}
