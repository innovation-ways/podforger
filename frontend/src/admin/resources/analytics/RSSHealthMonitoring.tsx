/**
 * RSS Health Monitoring Dashboard Component
 *
 * Displays RSS feed health metrics and fetch statistics.
 * Features:
 * - Source health table with stale detection
 * - Fetch success rate metrics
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
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
Grid, } from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import RssFeedIcon from '@mui/icons-material/RssFeed';
import WarningIcon from '@mui/icons-material/Warning';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import {
  RSSHealthResponse,
  DateRangeFilter,
} from './types';

const DATE_RANGE_OPTIONS: Array<{ value: DateRangeFilter; label: string }> = [
  { value: 'today', label: 'Today' },
  { value: '3days', label: 'Last 3 Days' },
  { value: '7days', label: 'Last 7 Days' },
  { value: '30days', label: 'Last 30 Days' },
];

export const RSSHealthMonitoring: React.FC = () => {
  const [dateRange, setDateRange] = useState<DateRangeFilter>('30days');
  const [data, setData] = useState<RSSHealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('auth_token');
      const response = await fetch(
        `/api/v1/admin/analytics/rss-health?date_range=${dateRange}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result: RSSHealthResponse = await response.json();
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
        `/api/v1/admin/analytics/rss-health?date_range=${dateRange}&export=csv`,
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
      a.download = `rss_health_${dateRange}_${new Date().toISOString()}.csv`;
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

  return (
    <Box sx={{ p: 3 }} >
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">RSS Health Monitoring</Typography>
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
                <RssFeedIcon color="primary" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Total Sources
                </Typography>
              </Box>
              <Typography variant="h3">{data.total_sources}</Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <CheckCircleIcon color="success" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Active Sources
                </Typography>
              </Box>
              <Typography variant="h3" color="success.main">
                {data.active_sources}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                Recently fetched (&lt;48h)
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <WarningIcon color="warning" sx={{ mr: 1 }} />
                <Typography variant="subtitle2" color="textSecondary">
                  Stale Sources
                </Typography>
              </Box>
              <Typography variant="h3" color="warning.main">
                {data.stale_sources}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                Not fetched in 48+ hours
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, sm: 6, md: 3 }} >
          <Card>
            <CardContent>
              <Typography variant="subtitle2" color="textSecondary" mb={1}>
                Overall Success Rate
              </Typography>
              <Typography
                variant="h3"
                color={data.overall_fetch_success_rate >= 90 ? 'success.main' : 'warning.main'}
              >
                {data.overall_fetch_success_rate.toFixed(1)}%
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Source Health Table */}
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Source Health Details
          </Typography>
          <TableContainer component={Paper} sx={{ maxHeight: 600 }} >
            <Table stickyHeader>
              <TableHead>
                <TableRow>
                  <TableCell>Source</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Success Rate</TableCell>
                  <TableCell align="right">Total Jobs</TableCell>
                  <TableCell align="right">Successful</TableCell>
                  <TableCell align="right">Failed</TableCell>
                  <TableCell align="right">Articles Fetched</TableCell>
                  <TableCell align="right">Avg/Fetch</TableCell>
                  <TableCell>Last Fetch</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {data.source_stats.map((source) => (
                  <TableRow
                    key={source.source_id}
                    sx={{
                      backgroundColor: source.is_stale ? '#fff3e0' : 'inherit',
                    }}
                  >
                    <TableCell>
                      <Typography variant="body2" fontWeight="bold">
                        {source.source_name}
                      </Typography>
                      <Typography variant="caption" color="textSecondary">
                        {source.source_url}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      {source.is_stale ? (
                        <Chip
                          label="Stale"
                          size="small"
                          color="warning"
                          icon={<WarningIcon />}
                        />
                      ) : (
                        <Chip
                          label="Active"
                          size="small"
                          color="success"
                          icon={<CheckCircleIcon />}
                        />
                      )}
                    </TableCell>
                    <TableCell align="right">
                      <Typography
                        variant="body2"
                        fontWeight="bold"
                        color={
                          source.fetch_success_rate >= 90
                            ? 'success.main'
                            : source.fetch_success_rate >= 75
                            ? 'warning.main'
                            : 'error.main'
                        }
                      >
                        {source.fetch_success_rate.toFixed(1)}%
                      </Typography>
                    </TableCell>
                    <TableCell align="right">{source.total_fetch_jobs}</TableCell>
                    <TableCell align="right">{source.successful_fetches}</TableCell>
                    <TableCell align="right">
                      {source.failed_fetches > 0 ? (
                        <Typography variant="body2" color="error.main" fontWeight="bold">
                          {source.failed_fetches}
                        </Typography>
                      ) : (
                        source.failed_fetches
                      )}
                    </TableCell>
                    <TableCell align="right">
                      {source.total_articles_fetched.toLocaleString()}
                    </TableCell>
                    <TableCell align="right">
                      {source.average_articles_per_fetch.toFixed(1)}
                    </TableCell>
                    <TableCell>
                      <Typography variant="caption">
                        {source.last_fetch
                          ? new Date(source.last_fetch).toLocaleString()
                          : 'Never'}
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>
    </Box>
  );
};
