/**
 * Admin Dashboard - Main Container Component
 *
 * Displays system overview with statistics, recent activity, quick actions, and charts.
 * Includes auto-refresh capability for real-time updates.
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React, { useState, useEffect } from 'react';
import { Box, Typography } from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';

import SystemStatusCards from './SystemStatusCards';
import RecentActivityFeed from './RecentActivityFeed';
import QuickActionsPanel from './QuickActionsPanel';
import ChartsSection from './ChartsSection';
import AutoRefreshToggle from './AutoRefreshToggle';
import { DashboardStats, RefreshInterval } from './types';

export const AdminDashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState<RefreshInterval>('off');
  const dataProvider = useDataProvider();
  const notify = useNotify();

  const fetchDashboardStats = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/dashboard/stats`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      });
      if (!response.ok) throw new Error('Failed to fetch stats');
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
    <Box sx={{ p: 3 }}>
      {/* Header with auto-refresh toggle */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4">Dashboard</Typography>
        <AutoRefreshToggle value={refreshInterval} onChange={setRefreshInterval} />
      </Box>

      {/* System Status Cards */}
      <SystemStatusCards stats={stats} loading={loading} />

      {/* Main Content Grid */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 3, mt: 3 }}>
        {/* Recent Activity Feed */}
        <Box sx={{ bgcolor: 'background.paper', p: 2, borderRadius: 1, boxShadow: 1 }}>
          <Typography variant="h6" gutterBottom>
            Recent Activity
          </Typography>
          <RecentActivityFeed />
        </Box>

        {/* Quick Actions Panel */}
        <Box sx={{ bgcolor: 'background.paper', p: 2, borderRadius: 1, boxShadow: 1 }}>
          <Typography variant="h6" gutterBottom>
            Quick Actions
          </Typography>
          <QuickActionsPanel onActionComplete={fetchDashboardStats} />
        </Box>
      </Box>

      {/* Charts Section */}
      <ChartsSection />
    </Box>
  );
};

export default AdminDashboard;
