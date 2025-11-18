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

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [showModal, setShowModal] = useState(false);
  const [userEmail, setUserEmail] = useState<string>();

  useEffect(() => {
    const handleShowModal = (event: Event) => {
      const customEvent = event as CustomEvent;
      setUserEmail(customEvent.detail?.userEmail);
      setShowModal(true);
    };

    window.addEventListener('show-verification-modal', handleShowModal);

    return () => {
      window.removeEventListener('show-verification-modal', handleShowModal);
    };
  }, []);

  return (
    <ProtectedRoute>
      <div className="flex min-h-screen">
        <main id="main-content" role="main" tabIndex={-1} className="flex-1 w-full">
          <div className="container mx-auto p-4">
            <VerificationBanner />
            <UpgradeBanner />
            <QuotaWarningBanner />
            {children}
          </div>
        </main>
      </div>

      <VerificationRequiredModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        userEmail={userEmail}
      />
      <UpgradeModal />
      <QuotaExhaustedModal />
      <PurchaseMinutesModal />
    </ProtectedRoute>
  );
}
