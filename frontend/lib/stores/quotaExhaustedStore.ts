import { create } from "zustand";

interface QuotaExhaustedContext {
  estimated_duration?: number;
}

interface QuotaExhaustedState {
  isOpen: boolean;
  context: QuotaExhaustedContext | null;
  open: (context?: QuotaExhaustedContext) => void;
  close: () => void;
}

export const useQuotaExhaustedStore = create<QuotaExhaustedState>((set) => ({
  isOpen: false,
  context: null,
  open: (context = {}) => set({ isOpen: true, context }),
  close: () => set({ isOpen: false, context: null }),
}));

export function useQuotaExhaustedModal() {
  const { open, close, isOpen, context } = useQuotaExhaustedStore();

  return {
    openQuotaExhaustedModal: open,
    closeQuotaExhaustedModal: close,
    isQuotaExhaustedModalOpen: isOpen,
    quotaExhaustedContext: context,
  };
}
