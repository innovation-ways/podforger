/**
 * LLM Costs Analytics Dashboard Component
 *
 * Displays LLM usage costs broken down by provider (Ollama, OpenAI, Anthropic).
 * Features:
 * - Bar chart showing costs by provider
 * - Metric cards for total cost and requests
 * - Date range filtering
 * - CSV export
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Button,
  CircularProgress,
  Alert,
  Chip,
Grid, } from '@mui/material';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import DownloadIcon from '@mui/icons-material/Download';
import AttachMoneyIcon from '@mui/icons-material/AttachMoney';
import ApiIcon from '@mui/icons-material/Api';
import {
  LLMCostsResponse,
  DateRangeFilter,
  CHART_COLORS,
  ChartDataPoint,
} from './types';

const DATE_RANGE_OPTIONS: Array<{ value: DateRangeFilter; label: string }> = [
  { value: 'today', label: 'Today' },
  { value: '3days', label: 'Last 3 Days' },
  { value: '7days', label: 'Last 7 Days' },
  { value: '30days', label: 'Last 30 Days' },
];

const PROVIDER_COLORS: Record<string, string> = {
  ollama: CHART_COLORS.ollama,
  openai: CHART_COLORS.openai,
  anthropic: CHART_COLORS.anthropic,
};

export const LLMCostsAnalytics: React.FC = () => {
  const [dateRange, setDateRange] = useState<DateRangeFilter>('30days');
  const [data, setData] = useState<LLMCostsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      const response = await fetch(
        `/api/v1/admin/analytics/llm-costs?dateRange=${dateRange}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result: LLMCostsResponse = await response.json();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [dateRange]);

  const handleExport = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(
        `/api/v1/admin/analytics/llm-costs?dateRange=${dateRange}&export=csv`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error('Export failed');
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `llm_costs_${dateRange}_${new Date().toISOString()}.csv`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      setError('Failed to export data');
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ m: 3 }} >
        {error}
      </Alert>
    );
  }

  if (!data) return null;

  // Prepare chart data
  const chartData = data.costsByProvider.map((provider) => ({
    name: provider.provider.charAt(0).toUpperCase() + provider.provider.slice(1),
    cost: parseFloat(provider.totalCost.toString()),
    requests: provider.requestCount,
  }));

  return (
    <Box sx={{ p: 3 }} >
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">LLM Costs Analytics</Typography>
        <Box display="flex" gap={2}>
          <FormControl sx={{ minWidth: 150 }} >
            <InputLabel>Date Range</InputLabel>
            <Select
              value={dateRange}
              label="Date Range"
              onChange={(e) => setDateRange(e.target.value as DateRangeFilter)}
            >
              {DATE_RANGE_OPTIONS.map((option) => (
                <MenuItem key={option.value} value={option.value}>
                  {option.label}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <Button
            variant="outlined"
            startIcon={<DownloadIcon />}
            onClick={handleExport}
          >
            Export CSV
          </Button>
        </Box>
      </Box>

      {/* Summary Cards */}
      <Grid container spacing={3} mb={4}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <AttachMoneyIcon color="primary" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Total Cost
                </Typography>
              </Box>
              <Typography variant="h4" color="primary">
                ${parseFloat(data.totalCost.toString()).toFixed(4)}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                {data.dateRange}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <ApiIcon color="secondary" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Total Requests
                </Typography>
              </Box>
              <Typography variant="h4" color="secondary">
                {data.totalRequests.toLocaleString()}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                API calls
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Typography variant="subtitle2" color="textSecondary" mb={1}>
                Total Tokens
              </Typography>
              <Typography variant="h4">
                {(data.totalTokens / 1000000).toFixed(2)}M
              </Typography>
              <Typography variant="caption" color="textSecondary">
                tokens processed
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Typography variant="subtitle2" color="textSecondary" mb={1}>
                Avg Cost per Request
              </Typography>
              <Typography variant="h4">
                ${(parseFloat(data.totalCost.toString()) / data.totalRequests).toFixed(4)}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                USD
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Cost Breakdown Chart */}
      <Card sx={{ mb: 4 }} >
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Cost Breakdown by Provider
          </Typography>
          <Box sx={{ mb: 2 }} >
            <Chip
              label="Ollama = $0.00 (self-hosted)"
              size="small"
              sx={{ mr: 1 }}
              color="success"
            />
            <Chip
              label="OpenAI & Anthropic = actual costs"
              size="small"
              color="info"
            />
          </Box>
          <ResponsiveContainer width="100%" height={400}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis label={{ value: 'Cost (USD)', angle: -90, position: 'insideLeft' }} />
              <Tooltip
                formatter={(value: number, name: string) =>
                  name === 'cost' ? `$${value.toFixed(4)}` : value.toLocaleString()
                }
              />
              <Legend />
              <Bar dataKey="cost" name="Cost (USD)">
                {chartData.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={PROVIDER_COLORS[entry.name.toLowerCase()] || CHART_COLORS.primary}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Provider Details Table */}
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Provider Details
          </Typography>
          <Box sx={{ overflowX: 'auto' }} >
            <table style={{ width: '100%', borderCollapse: 'collapse' }} >
              <thead>
                <tr style={{ borderBottom: '2px solid #ddd' }} >
                  <th style={{ padding: '12px', textAlign: 'left' }} >Provider</th>
                  <th style={{ padding: '12px', textAlign: 'right' }} >Requests</th>
                  <th style={{ padding: '12px', textAlign: 'right' }} >Input Tokens</th>
                  <th style={{ padding: '12px', textAlign: 'right' }} >Output Tokens</th>
                  <th style={{ padding: '12px', textAlign: 'right' }} >Total Cost</th>
                  <th style={{ padding: '12px', textAlign: 'right' }} >Avg/Request</th>
                </tr>
              </thead>
              <tbody>
                {data.costsByProvider.map((provider) => (
                  <tr
                    key={provider.provider}
                    style={{ borderBottom: '1px solid #eee' }}
                  >
                    <td style={{ padding: '12px', fontWeight: 'bold' }} >
                      {provider.provider.charAt(0).toUpperCase() + provider.provider.slice(1)}
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }} >
                      {provider.requestCount.toLocaleString()}
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }} >
                      {provider.totalInputTokens.toLocaleString()}
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }} >
                      {provider.totalOutputTokens.toLocaleString()}
                    </td>
                    <td
                      style={{
                        padding: '12px',
                        textAlign: 'right',
                        fontWeight: 'bold',
                        color: parseFloat(provider.totalCost.toString()) > 0 ? '#f44336' : '#4caf50',
                      }}
                    >
                      ${parseFloat(provider.totalCost.toString()).toFixed(4)}
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }} >
                      ${parseFloat(provider.averageCostPerRequest.toString()).toFixed(4)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};
