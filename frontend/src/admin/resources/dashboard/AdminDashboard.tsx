/**
 * Admin Dashboard - Command Center
 *
 * Modern dashboard with refined grid layout, clean typography,
 * and polished data presentation.
 */

import React, { useState, useEffect } from 'react';
import { Box, Typography, alpha, useTheme } from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';

import SystemStatusCards from './SystemStatusCards';
import RecentActivityFeed from './RecentActivityFeed';
import QuickActionsPanel from './QuickActionsPanel';
import ChartsSection from './ChartsSection';
import AutoRefreshToggle from './AutoRefreshToggle';
import { DashboardStats, RefreshInterval } from './types';
import { tokens } from '../../theme';

export const AdminDashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState<RefreshInterval>('off');
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  // F071 FIX: Get access token from NextAuth session and send as Bearer token
  const fetchDashboardStats = async () => {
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

      const response = await fetch(`${apiUrl}/admin/dashboard/stats`, {
        credentials: 'include',
        headers: {
          'Authorization': `Bearer ${accessToken}`,
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`Failed to fetch stats: ${response.status}`);
      }

      const data = await response.json();
      setStats(data);
    } catch (error) {
      notify('Failed to load dashboard stats', { type: 'error' });
      console.error('Dashboard stats error:', error);
    } finally {
      setLoading(false);
    }
  };

  // Initial fetch
  useEffect(() => {
    fetchDashboardStats();
  }, []);

  // Auto-refresh logic
  useEffect(() => {
    if (refreshInterval === 'off') return;

    const intervalMs = {
      '10s': 10000,
      '30s': 30000,
      '60s': 60000,
    }[refreshInterval];

    const timer = setInterval(() => {
      fetchDashboardStats();
    }, intervalMs);

    return () => clearInterval(timer);
  }, [refreshInterval]);

  return (
    <Box
      sx={{
        p: { xs: 2, sm: 3, md: 4 },
        minHeight: '100vh',
        backgroundColor: isDark ? tokens.slate[950] : tokens.slate[50],
      }}
    >
      {/* Header Section */}
      <Box
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', sm: 'row' },
          justifyContent: 'space-between',
          alignItems: { xs: 'flex-start', sm: 'center' },
          gap: 2,
          mb: 4,
        }}
      >
        <Box>
          <Typography
            variant="overline"
            sx={{
              color: tokens.emerald[500],
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: '0.7rem',
              letterSpacing: '0.1em',
              fontWeight: 600,
              display: 'block',
              mb: 0.5,
            }}
          >
            Overview
          </Typography>
          <Typography
            variant="h4"
            sx={{
              fontWeight: 600,
              letterSpacing: '-0.02em',
              color: isDark ? tokens.slate[100] : tokens.slate[900],
            }}
          >
            Dashboard
          </Typography>
          <Typography
            variant="body2"
            sx={{
              color: isDark ? tokens.slate[400] : tokens.slate[600],
              mt: 0.5,
            }}
          >
            Monitor your podcast platform performance and activity
          </Typography>
        </Box>

        <AutoRefreshToggle value={refreshInterval} onChange={setRefreshInterval} />
      </Box>

      {/* Status Cards */}
      <SystemStatusCards stats={stats} loading={loading} />

      {/* Main Content Grid */}
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', lg: '1fr 1fr' },
          gap: 3,
          mt: 4,
        }}
      >
        {/* Recent Activity */}
        <Box
          sx={{
            backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
            border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            borderRadius: 3,
            overflow: 'hidden',
          }}
        >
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
                Recent Activity
              </Typography>
              <Typography
                variant="caption"
                sx={{
                  color: isDark ? tokens.slate[500] : tokens.slate[500],
                  fontFamily: '"JetBrains Mono", monospace',
                }}
              >
                Latest system events
              </Typography>
            </Box>
          </Box>
          <Box sx={{ p: 2 }}>
            <RecentActivityFeed />
          </Box>
        </Box>

        {/* Quick Actions */}
        <Box
          sx={{
            backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
            border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            borderRadius: 3,
            overflow: 'hidden',
          }}
        >
          <Box
            sx={{
              px: 3,
              py: 2.5,
              borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            }}
          >
            <Typography
              variant="h6"
              sx={{
                fontWeight: 600,
                fontSize: '1rem',
                color: isDark ? tokens.slate[100] : tokens.slate[900],
              }}
            >
              Quick Actions
            </Typography>
            <Typography
              variant="caption"
              sx={{
                color: isDark ? tokens.slate[500] : tokens.slate[500],
                fontFamily: '"JetBrains Mono", monospace',
              }}
            >
              Common operations
            </Typography>
          </Box>
          <Box sx={{ p: 3 }}>
            <QuickActionsPanel onActionComplete={fetchDashboardStats} />
          </Box>
        </Box>
      </Box>

      {/* Charts Section */}
      <Box sx={{ mt: 4 }}>
        <ChartsSection />
      </Box>
    </Box>
  );
};

export default AdminDashboard;
