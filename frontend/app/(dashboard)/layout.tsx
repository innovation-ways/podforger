import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { Sidebar } from '@/components/layout/Sidebar';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ProtectedRoute>
      <div className="flex min-h-screen">
        <Sidebar />
        <main id="main-content" role="main" tabIndex={-1} className="flex-1 lg:ml-64">
          {children}
        </main>
      </div>
    </ProtectedRoute>
  );
}
