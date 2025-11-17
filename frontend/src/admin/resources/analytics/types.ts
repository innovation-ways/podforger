/**
 * TypeScript type definitions for Analytics dashboards.
 *
 * Re-exports generated types from the Admin API contract.
 */

import { components } from '@/src/types/api/admin.generated';

// ============================================================================
// Date Range Filters
// ============================================================================

export type DateRangeFilter = 'today' | '3days' | '7days' | '30days' | 'custom';

export interface DateRangeOption {
  value: DateRangeFilter;
  label: string;
}

// ============================================================================
// Re-export Generated Types from Admin API Contract
// ============================================================================

// LLM Costs Analytics Types
export type ProviderCostBreakdown = components['schemas']['ProviderCostBreakdown'];
export type LLMCostsResponse = components['schemas']['LlmCostsResponse'];

// Episode Statistics Types
export type EpisodeStatusCount = components['schemas']['EpisodeStatusCount'];
export type EpisodeStatisticsResponse = components['schemas']['EpisodeStatisticsResponse'];

// RSS Health Monitoring Types
export type RSSSourceHealth = components['schemas']['RssSourceHealth'];
export type RSSHealthResponse = components['schemas']['RssHealthResponse'];

// User Activity Analytics Types
export type UserGrowthDataPoint = components['schemas']['UserGrowthDataPoint'];
export type UserActivityResponse = components['schemas']['UserActivityResponse'];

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
  dateRange?: DateRangeFilter;
  startDate?: string;
  endDate?: string;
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
