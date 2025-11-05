"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

export function useVoiceStylePreference() {
  const queryClient = useQueryClient();

  // Get current preference
  const { data: selectedVoiceStyle } = useQuery({
    queryKey: ["voice-style-preference"],
    queryFn: async () => {
      // Check localStorage
      if (typeof window !== "undefined") {
        const stored = localStorage.getItem("voice_style_preference");
        if (stored) return stored;
      }
      return "professional"; // Default
    },
  });

  // Update preference
  const { mutate: updateVoiceStyle, isPending } = useMutation({
    mutationFn: async (styleId: string) => {
      // Save to localStorage
      if (typeof window !== "undefined") {
        localStorage.setItem("voice_style_preference", styleId);
      }
      return styleId;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["voice-style-preference"] });
    },
  });

  return { data: selectedVoiceStyle, mutate: updateVoiceStyle, isPending };
}
