/**
 * Episode Statistics Dashboard Component
 *
 * Displays episode generation statistics and performance metrics.
 * Features:
 * - Pie chart showing status breakdown
 * - Success rate and generation time metrics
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
  LinearProgress,
Grid, } from '@mui/material';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Legend,
  Tooltip as RechartsTooltip,
} from 'recharts';
import DownloadIcon from '@mui/icons-material/Download';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import TimerIcon from '@mui/icons-material/Timer';
import {
  EpisodeStatisticsResponse,
  DateRangeFilter,
  STATUS_COLORS,
  PieChartData,
} from './types';

const DATE_RANGE_OPTIONS: Array<{ value: DateRangeFilter; label: string }> = [
  { value: 'today', label: 'Today' },
  { value: '3days', label: 'Last 3 Days' },
  { value: '7days', label: 'Last 7 Days' },
  { value: '30days', label: 'Last 30 Days' },
];

export const EpisodeStatistics: React.FC = () => {
  const [dateRange, setDateRange] = useState<DateRangeFilter>('30days');
  const [data, setData] = useState<EpisodeStatisticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('auth_token');
      const response = await fetch(
        `/api/v1/admin/analytics/episode-stats?date_range=${dateRange}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result: EpisodeStatisticsResponse = await response.json();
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
      const token = localStorage.getItem('auth_token');
      const response = await fetch(
        `/api/v1/admin/analytics/episode-stats?date_range=${dateRange}&export=csv`,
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
      a.download = `episode_stats_${dateRange}_${new Date().toISOString()}.csv`;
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

  // Prepare pie chart data
  const pieData: PieChartData[] = data.status_breakdown.map((item) => ({
    name: item.status.charAt(0).toUpperCase() + item.status.slice(1),
    value: item.count,
    percentage: item.percentage,
    color: STATUS_COLORS[item.status] || '#999',
  }));

  // Calculate success rate color
  const successRateColor =
    data.success_rate >= 90 ? '#4caf50' : data.success_rate >= 75 ? '#ff9800' : '#f44336';

  return (
    <Box sx={{ p: 3 }} >
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">Episode Statistics</Typography>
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
              <Typography variant="subtitle2" color="textSecondary" mb={1}>
                Total Episodes
              </Typography>
              <Typography variant="h3">{data.total_episodes.toLocaleString()}</Typography>
              <Typography variant="caption" color="textSecondary">
                {data.date_range}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <CheckCircleIcon sx={{ mr: 1, color: successRateColor }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Success Rate
                </Typography>
              </Box>
              <Typography variant="h3" sx={{ color: successRateColor }} >
                {data.success_rate.toFixed(1)}%
              </Typography>
              <LinearProgress
                variant="determinate"
                value={data.success_rate}
                sx={{
                  mt: 1,
                  height: 8,
                  borderRadius: 4,
                  backgroundColor: '#e0e0e0',
                  '& .MuiLinearProgress-bar': {
                    backgroundColor: successRateColor,
                  },
                }}
              />
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <TimerIcon color="primary" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Avg Generation Time
                </Typography>
              </Box>
              <Typography variant="h3" color="primary">
                {data.average_generation_time_minutes.toFixed(1)}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                minutes
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Typography variant="subtitle2" color="textSecondary" mb={1}>
                Completed Episodes
              </Typography>
              <Typography variant="h3" color="success.main">
                {data.status_breakdown
                  .find((s) => s.status === 'completed')
                  ?.count.toLocaleString() || '0'}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                successfully generated
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Charts */}
      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }} >
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Episode Status Distribution
              </Typography>
              <ResponsiveContainer width="100%" height={350}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={(entry: any) => `${entry.name}: ${entry.percentage?.toFixed(1)}%`}
                    outerRadius={100}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip
                    formatter={(value: number) => value.toLocaleString()}
                  />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, md: 6 }} >
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Status Breakdown
              </Typography>
              <Box sx={{ mt: 2 }} >
                {data.status_breakdown.map((item) => (
                  <Box key={item.status} sx={{ mb: 2 }} >
                    <Box display="flex" justifyContent="space-between" mb={0.5}>
                      <Typography variant="body2">
                        {item.status.charAt(0).toUpperCase() + item.status.slice(1)}
                      </Typography>
                      <Typography variant="body2" fontWeight="bold">
                        {item.count.toLocaleString()} ({item.percentage.toFixed(1)}%)
                      </Typography>
                    </Box>
                    <LinearProgress
                      variant="determinate"
                      value={item.percentage}
                      sx={{
                        height: 8,
                        borderRadius: 4,
                        backgroundColor: '#e0e0e0',
                        '& .MuiLinearProgress-bar': {
                          backgroundColor: STATUS_COLORS[item.status] || '#999',
                        },
                      }}
                    />
                  </Box>
                ))}
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};
