/**
 * Admin Panel Page
 * Next.js catch-all route for React-Admin
 * Using dynamic import to prevent SSR issues with localStorage and browser APIs
 */

'use client';

import { useEffect, useState } from 'react';

export default function AdminPage() {
  const [AdminApp, setAdminApp] = useState<React.ComponentType | null>(null);

  useEffect(() => {
    // Only import and render on client side
    import('@/src/admin/App').then((mod) => {
      setAdminApp(() => mod.AdminApp);
    });
  }, []);

  if (!AdminApp) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        fontFamily: 'sans-serif',
        fontSize: '16px'
      }}>
        <div>Loading Admin Panel...</div>
      </div>
    );
  }

  return <AdminApp />;
}
