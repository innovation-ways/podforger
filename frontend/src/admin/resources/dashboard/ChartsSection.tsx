/**
 * Charts Section Component
 *
 * Refined analytics charts with modern styling and clean data visualization.
 * Uses Recharts with custom theming to match the Command Center aesthetic.
 */

import React, { useState, useEffect } from 'react';
import { Box, Typography, CircularProgress, Tab, Tabs, alpha, useTheme } from '@mui/material';
import {
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart,
} from 'recharts';
import { useDataProvider, useNotify } from 'react-admin';
import { EpisodeTrendData, TaskBreakdownData, UserGrowthData } from './types';
import { tokens } from '../../theme';

const ChartsSection: React.FC = () => {
  const [episodeTrends, setEpisodeTrends] = useState<EpisodeTrendData[]>([]);
  const [taskBreakdown, setTaskBreakdown] = useState<TaskBreakdownData[]>([]);
  const [userGrowth, setUserGrowth] = useState<UserGrowthData[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState(0);
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  useEffect(() => {
    fetchChartData();
  }, []);

  // F071 FIX: Get access token from NextAuth session and send as Bearer token
  const fetchChartData = async () => {
    try {
      setLoading(true);
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

      // Get access token from NextAuth session
      const sessionRes = await fetch('/api/auth/session');
      if (!sessionRes.ok) {
        throw new Error('Session fetch failed');
      }

      const session = await sessionRes.json();
      const accessToken = session?.accessToken;

      if (!accessToken) {
        throw new Error('No access token available');
      }

      const fetchOptions: RequestInit = {
        credentials: 'include' as RequestCredentials,
        headers: {
          'Authorization': `Bearer ${accessToken}`,
          'Content-Type': 'application/json',
        },
      };

      const [trendsRes, breakdownRes, growthRes] = await Promise.all([
        fetch(`${apiUrl}/admin/dashboard/charts/episode-trends?days=30`, fetchOptions),
        fetch(`${apiUrl}/admin/dashboard/charts/task-breakdown`, fetchOptions),
        fetch(`${apiUrl}/admin/dashboard/charts/user-growth?days=30`, fetchOptions),
      ]);

      if (!trendsRes.ok || !breakdownRes.ok || !growthRes.ok) {
        throw new Error('Failed to fetch chart data');
      }

      const [trendsData, breakdownData, growthData] = await Promise.all([
        trendsRes.json(),
        breakdownRes.json(),
        growthRes.json(),
      ]);

      setEpisodeTrends(trendsData.data || []);
      setTaskBreakdown(breakdownData.data || []);
      setUserGrowth(growthData.data || []);
    } catch (error) {
      notify('Failed to load chart data', { type: 'error' });
      console.error('Chart data error:', error);
    } finally {
      setLoading(false);
    }
  };

  // Chart colors using the token system
  const chartColors = {
    primary: tokens.emerald[500],
    secondary: tokens.sky[500],
    warning: tokens.amber[500],
    error: tokens.rose[500],
    grid: isDark ? tokens.slate[800] : tokens.slate[200],
    text: isDark ? tokens.slate[400] : tokens.slate[600],
    background: isDark ? tokens.slate[900] : '#ffffff',
  };

  const PIE_COLORS = [
    tokens.emerald[500],
    tokens.sky[500],
    tokens.amber[500],
    tokens.rose[500],
  ];

  // Custom tooltip styling
  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <Box
          sx={{
            backgroundColor: isDark ? tokens.slate[800] : '#ffffff',
            border: `1px solid ${isDark ? tokens.slate[700] : tokens.slate[200]}`,
            borderRadius: 2,
            p: 1.5,
            boxShadow: isDark
              ? `0 4px 12px ${alpha(tokens.slate[950], 0.5)}`
              : `0 4px 12px ${alpha(tokens.slate[900], 0.1)}`,
          }}
        >
          <Typography
            sx={{
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: '0.7rem',
              color: isDark ? tokens.slate[400] : tokens.slate[500],
              mb: 0.5,
            }}
          >
            {label}
          </Typography>
          {payload.map((entry: any, index: number) => (
            <Box key={index} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box
                sx={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  backgroundColor: entry.color,
                }}
              />
              <Typography
                sx={{
                  fontFamily: '"JetBrains Mono", monospace',
                  fontSize: '0.75rem',
                  color: isDark ? tokens.slate[100] : tokens.slate[900],
                }}
              >
                {entry.name}: {entry.value}
              </Typography>
            </Box>
          ))}
        </Box>
      );
    }
    return null;
  };

  if (loading) {
    return (
      <Box
        sx={{
          backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          borderRadius: 3,
          p: 4,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          minHeight: 400,
        }}
      >
        <CircularProgress sx={{ color: tokens.emerald[500] }} />
      </Box>
    );
  }

  return (
    <Box
      sx={{
        backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
        border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        borderRadius: 3,
        overflow: 'hidden',
      }}
    >
      {/* Header */}
      <Box
        sx={{
          px: 3,
          py: 2.5,
          borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <Box>
          <Typography
            variant="h6"
            sx={{
              fontWeight: 600,
              fontSize: '1rem',
              color: isDark ? tokens.slate[100] : tokens.slate[900],
            }}
          >
            Analytics
          </Typography>
          <Typography
            variant="caption"
            sx={{
              color: isDark ? tokens.slate[500] : tokens.slate[500],
              fontFamily: '"JetBrains Mono", monospace',
            }}
          >
            Platform performance metrics
          </Typography>
        </Box>

        <Tabs
          value={activeTab}
          onChange={(_, newValue) => setActiveTab(newValue)}
          sx={{
            minHeight: 36,
            '& .MuiTabs-indicator': {
              backgroundColor: tokens.emerald[500],
              height: 2,
            },
            '& .MuiTab-root': {
              minHeight: 36,
              minWidth: 'auto',
              px: 2,
              py: 0.5,
              fontSize: '0.8rem',
              fontWeight: 500,
              color: isDark ? tokens.slate[400] : tokens.slate[500],
              '&.Mui-selected': {
                color: tokens.emerald[500],
              },
            },
          }}
        >
          <Tab label="Episodes" />
          <Tab label="Tasks" />
          <Tab label="Users" />
        </Tabs>
      </Box>

      {/* Chart Content */}
      <Box sx={{ p: 3 }}>
        {/* Episode Trends Chart */}
        {activeTab === 0 && (
          <Box>
            <Typography
              sx={{
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: '0.7rem',
                color: isDark ? tokens.slate[500] : tokens.slate[400],
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
                mb: 2,
              }}
            >
              Episode Trends (Last 30 Days)
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={episodeTrends}>
                <defs>
                  <linearGradient id="colorCompleted" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={tokens.emerald[500]} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={tokens.emerald[500]} stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorFailed" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={tokens.rose[500]} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={tokens.rose[500]} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} vertical={false} />
                <XAxis
                  dataKey="date"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: chartColors.text, fontSize: 11, fontFamily: '"JetBrains Mono", monospace' }}
                />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: chartColors.text, fontSize: 11, fontFamily: '"JetBrains Mono", monospace' }}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend
                  wrapperStyle={{
                    fontFamily: '"JetBrains Mono", monospace',
                    fontSize: '0.75rem',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="completed"
                  stroke={tokens.emerald[500]}
                  strokeWidth={2}
                  fill="url(#colorCompleted)"
                  name="Completed"
                />
                <Area
                  type="monotone"
                  dataKey="failed"
                  stroke={tokens.rose[500]}
                  strokeWidth={2}
                  fill="url(#colorFailed)"
                  name="Failed"
                />
                <Line
                  type="monotone"
                  dataKey="pending"
                  stroke={tokens.amber[500]}
                  strokeWidth={2}
                  dot={false}
                  name="Pending"
                />
              </AreaChart>
            </ResponsiveContainer>
          </Box>
        )}

        {/* Task Breakdown Chart */}
        {activeTab === 1 && (
          <Box>
            <Typography
              sx={{
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: '0.7rem',
                color: isDark ? tokens.slate[500] : tokens.slate[400],
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
                mb: 2,
              }}
            >
              Task Queue Breakdown
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={taskBreakdown}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={4}
                  dataKey="count"
                  label={(props: any) => {
                    const { status, count, percent } = props;
                    return `${status}: ${count} (${(percent * 100).toFixed(0)}%)`;
                  }}
                  labelLine={{
                    stroke: chartColors.text,
                    strokeWidth: 1,
                  }}
                >
                  {taskBreakdown.map((entry, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={PIE_COLORS[index % PIE_COLORS.length]}
                      stroke={isDark ? tokens.slate[900] : '#ffffff'}
                      strokeWidth={2}
                    />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
          </Box>
        )}

        {/* User Growth Chart */}
        {activeTab === 2 && (
          <Box>
            <Typography
              sx={{
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: '0.7rem',
                color: isDark ? tokens.slate[500] : tokens.slate[400],
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
                mb: 2,
              }}
            >
              User Growth (Last 30 Days)
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={userGrowth}>
                <defs>
                  <linearGradient id="colorNewUsers" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={tokens.sky[500]} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={tokens.sky[500]} stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorTotalUsers" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={tokens.emerald[500]} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={tokens.emerald[500]} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} vertical={false} />
                <XAxis
                  dataKey="date"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: chartColors.text, fontSize: 11, fontFamily: '"JetBrains Mono", monospace' }}
                />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: chartColors.text, fontSize: 11, fontFamily: '"JetBrains Mono", monospace' }}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend
                  wrapperStyle={{
                    fontFamily: '"JetBrains Mono", monospace',
                    fontSize: '0.75rem',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="new_users"
                  stroke={tokens.sky[500]}
                  strokeWidth={2}
                  fill="url(#colorNewUsers)"
                  name="New Users"
                />
                <Area
                  type="monotone"
                  dataKey="total_users"
                  stroke={tokens.emerald[500]}
                  strokeWidth={2}
                  fill="url(#colorTotalUsers)"
                  name="Total Users"
                />
              </AreaChart>
            </ResponsiveContainer>
          </Box>
        )}
      </Box>
    </Box>
  );
};

export default ChartsSection;
