"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Clock, FileAudio } from "lucide-react";
import Link from "next/link";

interface ConsumptionRecord {
  usage_record_id: string;
  episode_id: string | null;
  episode_title: string | null;
  podcast_id: string | null;
  podcast_name: string | null;
  minutes: number;
  created_at: string;
  record_type: "consumption" | "monthly_quota" | "purchase" | "manual_grant" | "expired";
}

interface ConsumptionHistoryResponse {
  records: ConsumptionRecord[];
  total_count: number;
}

// Helper functions to format date and time
function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function formatTime(dateString: string): string {
  return new Date(dateString).toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

export function ConsumptionHistory() {
  const { data, isLoading, error } = useQuery<ConsumptionHistoryResponse>({
    queryKey: ["consumption-history"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/quota/history", {
        params: { limit: 20 },
      });
      return response.data;
    },
  });

  if (isLoading) {
    return <div>Loading...</div>;
  }

  if (error) {
    return (
      <Card>
        <CardContent className="py-8 text-center text-muted-foreground">
          Failed to load consumption history.
        </CardContent>
      </Card>
    );
  }

  const records = data?.records || [];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Clock className="h-5 w-5" />
          Consumption History
        </CardTitle>
        <CardDescription>
          Recent audio generation usage and quota grants (last 20 records).
        </CardDescription>
      </CardHeader>
      <CardContent>
        {records.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            No consumption history yet. Generate your first episode to get started!
          </div>
        ) : (
          <div className="space-y-2">
            {records.map((record) => (
              <div
                key={record.usage_record_id}
                className="flex items-center justify-between py-3 border-b last:border-0"
              >
                {/* Left: Episode Info */}
                <div className="flex items-start gap-3 flex-1">
                  <FileAudio className="h-4 w-4 text-muted-foreground shrink-0 mt-1" />
                  <div>
                    {record.episode_title && record.episode_id ? (
                      <Link
                        href={`/podcasts/${record.podcast_id}/episodes/${record.episode_id}`}
                        className="font-medium hover:underline"
                      >
                        {record.episode_title}
                      </Link>
                    ) : (
                      <p className="font-medium text-muted-foreground">
                        {record.record_type === "monthly_quota" && "Monthly Quota Grant"}
                        {record.record_type === "purchase" && "A La Carte Purchase"}
                        {record.record_type === "manual_grant" && "Manual Grant (Admin)"}
                        {record.record_type === "expired" && "A La Carte Expiration"}
                        {record.record_type === "consumption" && "Episode Generation"}
                      </p>
                    )}
                    {record.podcast_name && (
                      <p className="text-sm text-muted-foreground">{record.podcast_name}</p>
                    )}
                    <p className="text-xs text-muted-foreground">
                      {formatDate(record.created_at)} at {formatTime(record.created_at)}
                    </p>
                  </div>
                </div>

                {/* Right: Minutes & Type */}
                <div className="flex items-center gap-3">
                  <Badge
                    variant={
                      record.minutes > 0
                        ? "default"
                        : record.record_type === "expired"
                        ? "destructive"
                        : "secondary"
                    }
                  >
                    {record.minutes > 0 ? "+" : ""}
                    {Math.abs(record.minutes)} min
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
