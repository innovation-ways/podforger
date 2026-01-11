'use client';

import { useState, useEffect } from 'react';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { VerificationBanner } from '@/components/auth/VerificationBanner';
import { VerificationRequiredModal } from '@/components/auth/VerificationRequiredModal';
import { UpgradeBanner } from '@/components/tier/UpgradeBanner';
import { UpgradeModal } from '@/components/tier/UpgradeModal';
import { QuotaWarningBanner } from '@/components/quota/QuotaWarningBanner';
import { QuotaExhaustedModal } from '@/components/quota/QuotaExhaustedModal';
import { PurchaseMinutesModal } from '@/components/quota/PurchaseMinutesModal';
import { Sidebar } from '@/components/layout/Sidebar';
import { EpisodeGenerationFloatingCard } from '@/components/episodes/EpisodeGenerationFloatingCard';
import { cn } from '@/lib/utils';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [showModal, setShowModal] = useState(false);
  const [userEmail, setUserEmail] = useState<string>();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  useEffect(() => {
    const handleShowModal = (event: Event) => {
      const customEvent = event as CustomEvent;
      setUserEmail(customEvent.detail?.userEmail);
      setShowModal(true);
    };

    window.addEventListener('show-verification-modal', handleShowModal);

    // Check sidebar collapsed state
    const savedState = localStorage.getItem('sidebar-collapsed');
    setSidebarCollapsed(savedState === 'true');

    // Listen for sidebar state changes
    const handleStorage = () => {
      const state = localStorage.getItem('sidebar-collapsed');
      setSidebarCollapsed(state === 'true');
    };
    window.addEventListener('storage', handleStorage);

    // Observe localStorage changes from same window
    const interval = setInterval(() => {
      const state = localStorage.getItem('sidebar-collapsed');
      if ((state === 'true') !== sidebarCollapsed) {
        setSidebarCollapsed(state === 'true');
      }
    }, 200);

    return () => {
      window.removeEventListener('show-verification-modal', handleShowModal);
      window.removeEventListener('storage', handleStorage);
      clearInterval(interval);
    };
  }, [sidebarCollapsed]);

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-background">
        {/* Sidebar */}
        <Sidebar />

        {/* Main Content Area */}
        <main
          id="main-content"
          role="main"
          tabIndex={-1}
          className={cn(
            "min-h-screen transition-all duration-300 ease-out",
            // Adjust margin based on sidebar state
            "lg:ml-[280px]",
            sidebarCollapsed && "lg:ml-[72px]"
          )}
        >
          {/* Top Banners */}
          <div className="sticky top-0 z-30 bg-background/95 backdrop-blur-sm border-b border-border/50">
            <div className="container-sonic py-2 space-y-2">
              <VerificationBanner />
              <UpgradeBanner />
              <QuotaWarningBanner />
            </div>
          </div>

          {/* Page Content */}
          <div className="container-sonic py-8">
            {children}
          </div>
        </main>
      </div>

      {/* Modals */}
      <VerificationRequiredModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        userEmail={userEmail}
      />
      <UpgradeModal />
      <QuotaExhaustedModal />
      <PurchaseMinutesModal />

      {/* F107: Floating Progress Card for Manual Episode Generation */}
      <EpisodeGenerationFloatingCard />
    </ProtectedRoute>
  );
}
