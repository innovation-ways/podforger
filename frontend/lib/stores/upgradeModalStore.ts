// Zustand store for managing upgrade modal state
// Tracks which feature triggered the upgrade prompt for contextual messaging

import { create } from 'zustand';

type Feature =
  | 'canPublishPublicly'
  | 'hasAnalytics'
  | 'hasYoutubeIntegration'
  | 'hasRssFeeds';

interface UpgradeModalState {
  isOpen: boolean;
  feature: Feature | null;
  open: (feature: Feature) => void;
  close: () => void;
}

/**
 * Zustand store for upgrade modal state
 *
 * @example
 * const { open, close, isOpen, feature } = useUpgradeModalStore();
 *
 * // Open modal for specific feature
 * open('hasAnalytics');
 *
 * // Close modal
 * close();
 */
export const useUpgradeModalStore = create<UpgradeModalState>((set) => ({
  isOpen: false,
  feature: null,
  open: (feature) => set({ isOpen: true, feature }),
  close: () => set({ isOpen: false, feature: null }),
}));

/**
 * Convenience hook for upgrade modal operations
 *
 * @example
 * const { openUpgradeModal, closeUpgradeModal, isUpgradeModalOpen } = useUpgradeModal();
 *
 * // Trigger upgrade modal from locked feature
 * <button onClick={() => openUpgradeModal('hasAnalytics')}>
 *   Upgrade to unlock Analytics
 * </button>
 */
export function useUpgradeModal() {
  const { open, close, isOpen, feature } = useUpgradeModalStore();

  return {
    openUpgradeModal: open,
    closeUpgradeModal: close,
    isUpgradeModalOpen: isOpen,
    upgradeModalFeature: feature,
  };
}
