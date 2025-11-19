import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";

interface QuotaDataResponse {
  monthly_quota_used: number;
  monthly_quota_total: number;
  monthly_quota_remaining: number;
  alacarte_balance: number;
  total_available: number;
  percentage_used: number;
  billing_period_start: string;
  billing_period_end: string;
  tier: string;
}

export function useQuotaData() {
  const query = useQuery<QuotaDataResponse>({
    queryKey: ["quota-data"],
    queryFn: async () => {
      const response = await apiClient<QuotaDataResponse>("/users/me/quota/balance");
      return response;
    },
    staleTime: 1000 * 60 * 2, // 2 minutes
    refetchOnWindowFocus: true,
  });

  return {
    quotaData: query.data,
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
