import { create } from "zustand";

interface PurchaseMinutesState {
  isOpen: boolean;
  suggestedMinutes: number | null;
  open: (suggestedMinutes?: number) => void;
  close: () => void;
}

export const usePurchaseMinutesStore = create<PurchaseMinutesState>((set) => ({
  isOpen: false,
  suggestedMinutes: null,
  open: (suggestedMinutes = undefined) => {
    // Round up to nearest purchase option (10, 20, 30, 60)
    const rounded = suggestedMinutes
      ? suggestedMinutes <= 10
        ? 10
        : suggestedMinutes <= 20
        ? 20
        : suggestedMinutes <= 30
        ? 30
        : 60
      : 10;
    set({ isOpen: true, suggestedMinutes: rounded });
  },
  close: () => set({ isOpen: false, suggestedMinutes: null }),
}));

export function usePurchaseMinutesModal() {
  const { open, close, isOpen, suggestedMinutes } = usePurchaseMinutesStore();

  return {
    openPurchaseModal: open,
    closePurchaseModal: close,
    isPurchaseModalOpen: isOpen,
    purchaseSuggestedMinutes: suggestedMinutes,
  };
}
