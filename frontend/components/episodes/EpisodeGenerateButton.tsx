"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Loader2, Play } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useQuotaExhaustedModal } from "@/lib/stores/quotaExhaustedStore";
import { toast } from "sonner";
import { useRouter } from "next/navigation";

interface EpisodeGenerateButtonProps {
  podcastId: string;
  estimatedDuration?: number; // Optional: estimated duration in minutes
  onSuccess?: (episodeId: string) => void;
  variant?: "default" | "outline" | "ghost";
  size?: "sm" | "default" | "lg";
  className?: string;
}

export function EpisodeGenerateButton({
  podcastId,
  estimatedDuration = 15, // Default estimate
  onSuccess,
  variant = "default",
  size = "lg",
  className,
}: EpisodeGenerateButtonProps) {
  const router = useRouter();
  const { quotaData, refetch: refetchQuota } = useQuotaData();
  const { openQuotaExhaustedModal } = useQuotaExhaustedModal();
  const [isGenerating, setIsGenerating] = useState(false);

  const generateMutation = useMutation({
    mutationFn: async () => {
      const response = await apiClient<{ episode_id: string }>(`/podcasts/${podcastId}/episodes/generate`, {
        method: 'POST',
      });
      return response;
    },
    onSuccess: (data) => {
      toast.success("Episode generation started", {
        description: "Your episode is being generated. This may take a few minutes.",
      });

      // Call custom onSuccess handler if provided
      if (onSuccess) {
        onSuccess(data.episode_id);
      } else {
        // Default behavior: navigate to episode page
        router.push(`/podcasts/${podcastId}/episodes/${data.episode_id}`);
      }

      // Refetch quota after generation completes (polling handled on episode page)
      refetchQuota();
    },
    onError: (error: any) => {
      const status = error.status || error.response?.status;
      const message = error.message || error.response?.data?.detail || "Failed to generate episode";

      if (status === 402) {
        // Payment Required - Quota exhausted
        openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
      } else if (status === 429) {
        // Too Many Requests - Single episode generation limit
        toast.error("Episode generation in progress", {
          description: "You already have an episode being generated. Please wait for it to complete.",
        });
      } else {
        toast.error("Generation failed", {
          description: message,
        });
      }
      setIsGenerating(false);
    },
  });

  const handleGenerate = () => {
    // Pre-check quota balance
    if (!quotaData) {
      toast.error("Unable to verify quota", {
        description: "Please try again in a moment.",
      });
      return;
    }

    const { total_available } = quotaData;

    if (total_available < estimatedDuration) {
      // Show quota exhausted modal
      openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
      return;
    }

    // Proceed with generation
    setIsGenerating(true);
    generateMutation.mutate();
  };

  const isLoading = generateMutation.isPending || isGenerating;

  return (
    <Button onClick={handleGenerate} disabled={isLoading} size={size} variant={variant} className={className}>
      {isLoading ? (
        <>
          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          Generating...
        </>
      ) : (
        <>
          <Play className="h-4 w-4 mr-2" />
          Generate Episode
        </>
      )}
    </Button>
  );
}
