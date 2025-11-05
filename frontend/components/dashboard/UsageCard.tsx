"use client";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { useRouter } from "next/navigation";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { useMockDashboardData } from "@/lib/mock-data/dashboard";
import { useVoiceStylePreference } from "@/lib/hooks/use-voice-style-preference";

interface VoiceStyle {
  id: string;
  name: string;
}

const VOICE_STYLES: VoiceStyle[] = [
  { id: "professional", name: "Professional" },
  { id: "casual", name: "Casual" },
  { id: "humorous", name: "Humorous" },
];

interface UsageCardProps {
  className?: string;
}

export function UsageCard({ className }: UsageCardProps) {
  const { data } = useMockDashboardData();
  const { data: selectedVoiceStyle, mutate: updateVoiceStyle } = useVoiceStylePreference();
  const router = useRouter();

  const usageData = data?.usage;

  const handleVoiceStyleChange = async (styleId: string) => {
    await updateVoiceStyle(styleId);
    toast.success("Voice style preference saved");
  };

  const handleCardClick = () => {
    router.push("/usage");
  };

  if (!usageData) {
    return null;
  }

  return (
    <Card
      className={cn("cursor-pointer hover:shadow-lg transition-shadow", className)}
      onClick={handleCardClick}
      data-testid="usage-card"
    >
      <CardHeader>
        <CardTitle>Usage</CardTitle>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Usage Progress */}
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
            {usageData.hours_used} of {usageData.hours_limit} hours used this month
          </p>
          <Progress value={usageData.percentage} className="h-2" />
        </div>

        {/* Voice Style Selector */}
        <div onClick={(e) => e.stopPropagation()}>
          <p className="text-sm font-semibold mb-3">Voice Style</p>
          <div className="flex gap-2">
            {VOICE_STYLES.map((style) => (
              <Button
                key={style.id}
                variant={selectedVoiceStyle === style.id ? "default" : "outline"}
                size="sm"
                onClick={() => handleVoiceStyleChange(style.id)}
                className={cn(
                  "flex-1",
                  selectedVoiceStyle === style.id && "bg-purple-600 hover:bg-purple-700 text-white"
                )}
              >
                {style.name}
              </Button>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
