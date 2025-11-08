/**
 * TypeScript type definitions for Analytics dashboards.
 *
 * These types match the backend Pydantic schemas defined in:
 * backend/app/schemas/admin/analytics.py
 */

// ============================================================================
// Date Range Filters
// ============================================================================

export type DateRangeFilter = 'today' | '3days' | '7days' | '30days' | 'custom';

export interface DateRangeOption {
  value: DateRangeFilter;
  label: string;
}

// ============================================================================
// LLM Costs Analytics Types
// ============================================================================

export interface ProviderCostBreakdown {
  provider: string;
  request_count: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_tokens: number;
  total_cost: string; // Decimal as string
  average_cost_per_request: string; // Decimal as string
}

export interface LLMCostsResponse {
  costs_by_provider: ProviderCostBreakdown[];
  total_cost: string; // Decimal as string
  total_requests: number;
  total_tokens: number;
  date_range: string;
  period_start?: string; // ISO date string
  period_end?: string; // ISO date string
}

// ============================================================================
// Episode Statistics Types
// ============================================================================

export interface EpisodeStatusCount {
  status: string;
  count: number;
  percentage: number;
}

export interface EpisodeStatisticsResponse {
  total_episodes: number;
  status_breakdown: EpisodeStatusCount[];
  success_rate: number;
  average_generation_time_minutes: number;
  date_range: string;
  period_start?: string;
  period_end?: string;
}

// ============================================================================
// RSS Health Monitoring Types
// ============================================================================

export interface RSSSourceHealth {
  source_id: number;
  source_name: string;
  source_url: string;
  is_stale: boolean;
  last_fetch?: string; // ISO datetime string
  total_fetch_jobs: number;
  successful_fetches: number;
  failed_fetches: number;
  fetch_success_rate: number;
  total_articles_fetched: number;
  average_articles_per_fetch: number;
}

export interface RSSHealthResponse {
  total_sources: number;
  active_sources: number;
  stale_sources: number;
  overall_fetch_success_rate: number;
  source_stats: RSSSourceHealth[];
  date_range: string;
  period_start?: string;
  period_end?: string;
}

// ============================================================================
// User Activity Analytics Types
// ============================================================================

export interface UserGrowthDataPoint {
  date: string; // ISO date string
  count: number;
}

export interface UserActivityResponse {
  total_users: number;
  active_users_today: number;
  active_users_7days: number;
  active_users_30days: number;
  new_users_today: number;
  new_users_7days: number;
  new_users_30days: number;
  user_growth_data: UserGrowthDataPoint[];
  date_range: string;
  period_start?: string;
  period_end?: string;
}

// ============================================================================
// Component Props Types
// ============================================================================

export interface AnalyticsDashboardProps {
  title: string;
  subtitle?: string;
}

export interface DateRangeSelectorProps {
  value: DateRangeFilter;
  onChange: (value: DateRangeFilter) => void;
  onCustomDatesChange?: (startDate: string, endDate: string) => void;
}

export interface ExportButtonProps {
  onExport: () => void;
  loading?: boolean;
  disabled?: boolean;
}

export interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: number; // Percentage change
  icon?: React.ReactNode;
  color?: 'primary' | 'secondary' | 'success' | 'error' | 'warning' | 'info';
}

// ============================================================================
// API Request Types
// ============================================================================

export interface AnalyticsQueryParams {
  date_range?: DateRangeFilter;
  start_date?: string;
  end_date?: string;
  export?: 'csv';
}

// ============================================================================
// Chart Data Types (for Recharts)
// ============================================================================

export interface ChartDataPoint {
  name: string; // X-axis label
  value: number; // Y-axis value
  [key: string]: string | number; // Additional properties for multi-series
}

export interface PieChartData {
  name: string;
  value: number;
  percentage?: number;
  color?: string;
  [key: string]: string | number | undefined;
}

// ============================================================================
// Color Palettes for Charts
// ============================================================================

export const CHART_COLORS = {
  primary: '#1976d2',
  secondary: '#dc004e',
  success: '#4caf50',
  error: '#f44336',
  warning: '#ff9800',
  info: '#2196f3',
  ollama: '#9c27b0',
  openai: '#00bcd4',
  anthropic: '#ff5722',
} as const;

export const STATUS_COLORS: Record<string, string> = {
  completed: CHART_COLORS.success,
  failed: CHART_COLORS.error,
  pending: CHART_COLORS.warning,
  running: CHART_COLORS.info,
  generating_content: CHART_COLORS.info,
  generating_topics: CHART_COLORS.info,
  writing_script: CHART_COLORS.info,
  generating_audio: CHART_COLORS.info,
};

// ============================================================================
// Error Handling Types
// ============================================================================

export interface ApiError {
  message: string;
  detail?: string;
  status?: number;
}
