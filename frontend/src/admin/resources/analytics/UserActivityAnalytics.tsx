/**
 * User Activity Analytics Dashboard Component
 *
 * Displays user growth and activity metrics.
 * Features:
 * - Line chart showing user growth over time
 * - Active users and new user metrics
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
Grid, } from '@mui/material';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import DownloadIcon from '@mui/icons-material/Download';
import PeopleIcon from '@mui/icons-material/People';
import PersonAddIcon from '@mui/icons-material/PersonAdd';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import {
  UserActivityResponse,
  DateRangeFilter,
  ChartDataPoint,
} from './types';

const DATE_RANGE_OPTIONS: Array<{ value: DateRangeFilter; label: string }> = [
  { value: 'today', label: 'Today' },
  { value: '3days', label: 'Last 3 Days' },
  { value: '7days', label: 'Last 7 Days' },
  { value: '30days', label: 'Last 30 Days' },
];

export const UserActivityAnalytics: React.FC = () => {
  const [dateRange, setDateRange] = useState<DateRangeFilter>('30days');
  const [data, setData] = useState<UserActivityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('auth_token');
      const response = await fetch(
        `/api/v1/admin/analytics/user-activity?date_range=${dateRange}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result: UserActivityResponse = await response.json();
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
        `/api/v1/admin/analytics/user-activity?date_range=${dateRange}&export=csv`,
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
      a.download = `user_activity_${dateRange}_${new Date().toISOString()}.csv`;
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
  const chartData = data.user_growth_data.map((point) => ({
    name: new Date(point.date).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
    }),
    users: point.count,
  }));

  return (
    <Box sx={{ p: 3 }} >
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">User Activity Analytics</Typography>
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
                <PeopleIcon color="primary" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Total Users
                </Typography>
              </Box>
              <Typography variant="h3" color="primary">
                {data.total_users.toLocaleString()}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <TrendingUpIcon color="success" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Active Users (30d)
                </Typography>
              </Box>
              <Typography variant="h3" color="success.main">
                {data.active_users_30days.toLocaleString()}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                {((data.active_users_30days / data.total_users) * 100).toFixed(1)}% of total
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <PersonAddIcon color="info" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  New Users (7d)
                </Typography>
              </Box>
              <Typography variant="h3" color="info.main">
                {data.new_users_7days}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                {data.new_users_today} today
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Typography variant="subtitle2" color="textSecondary" mb={1}>
                Active Users (7d)
              </Typography>
              <Typography variant="h3">{data.active_users_7days.toLocaleString()}</Typography>
              <Typography variant="caption" color="textSecondary">
                {data.active_users_today} today
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* User Growth Chart */}
      <Card sx={{ mb: 4 }} >
        <CardContent>
          <Typography variant="h6" gutterBottom>
            User Growth Over Time
          </Typography>
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis label={{ value: 'Total Users', angle: -90, position: 'insideLeft' }} />
              <Tooltip formatter={(value: number) => value.toLocaleString()} />
              <Legend />
              <Line
                type="monotone"
                dataKey="users"
                name="Total Users"
                stroke="#1976d2"
                strokeWidth={2}
                dot={{ fill: '#1976d2', r: 4 }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Activity Breakdown */}
      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }} >
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Active Users Breakdown
              </Typography>
              <Box sx={{ mt: 2 }} >
                <Box display="flex" justifyContent="space-between" mb={2}>
                  <Typography variant="body1">Today</Typography>
                  <Typography variant="body1" fontWeight="bold">
                    {data.active_users_today.toLocaleString()}
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between" mb={2}>
                  <Typography variant="body1">Last 7 Days</Typography>
                  <Typography variant="body1" fontWeight="bold">
                    {data.active_users_7days.toLocaleString()}
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between">
                  <Typography variant="body1">Last 30 Days</Typography>
                  <Typography variant="body1" fontWeight="bold">
                    {data.active_users_30days.toLocaleString()}
                  </Typography>
                </Box>
              </Box>
              <Box sx={{ mt: 3 }} >
                <Typography variant="caption" color="textSecondary">
                  Active users are determined by last_login timestamp
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, md: 6 }} >
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                New User Registrations
              </Typography>
              <Box sx={{ mt: 2 }} >
                <Box display="flex" justifyContent="space-between" mb={2}>
                  <Typography variant="body1">Today</Typography>
                  <Typography variant="body1" fontWeight="bold" color="info.main">
                    {data.new_users_today}
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between" mb={2}>
                  <Typography variant="body1">Last 7 Days</Typography>
                  <Typography variant="body1" fontWeight="bold" color="info.main">
                    {data.new_users_7days}
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between">
                  <Typography variant="body1">Last 30 Days</Typography>
                  <Typography variant="body1" fontWeight="bold" color="info.main">
                    {data.new_users_30days}
                  </Typography>
                </Box>
              </Box>
              <Box sx={{ mt: 3 }} >
                <Typography variant="caption" color="textSecondary">
                  Based on user created_date timestamp
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};
