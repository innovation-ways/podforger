/**
 * Charts Section Component
 *
 * Displays 3 charts for data visualization:
 * - Episode Trends (line chart)
 * - Task Breakdown (pie chart)
 * - User Growth (line chart)
 *
 * Uses Recharts library for rendering.
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React, { useState, useEffect } from 'react';
import { Box, Typography, Paper, Grid, CircularProgress, Tab, Tabs } from '@mui/material';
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
} from 'recharts';
import { useDataProvider, useNotify } from 'react-admin';
import { EpisodeTrendData, TaskBreakdownData, UserGrowthData } from './types';

const ChartsSection: React.FC = () => {
  const [episodeTrends, setEpisodeTrends] = useState<EpisodeTrendData[]>([]);
  const [taskBreakdown, setTaskBreakdown] = useState<TaskBreakdownData[]>([]);
  const [userGrowth, setUserGrowth] = useState<UserGrowthData[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState(0);
  const dataProvider = useDataProvider();
  const notify = useNotify();

  useEffect(() => {
    fetchChartData();
  }, []);

  const fetchChartData = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const headers = {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json',
      };

      const [trendsRes, breakdownRes, growthRes] = await Promise.all([
        fetch(`${apiUrl}/admin/dashboard/charts/episode-trends?days=30`, { headers }),
        fetch(`${apiUrl}/admin/dashboard/charts/task-breakdown`, { headers }),
        fetch(`${apiUrl}/admin/dashboard/charts/user-growth?days=30`, { headers }),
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

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

  return (
    <Box sx={{ mt: 3 }}>
      <Typography variant="h5" gutterBottom>
        Analytics
      </Typography>

      <Tabs value={activeTab} onChange={(_, newValue) => setActiveTab(newValue)} sx={{ mb: 2 }}>
        <Tab label="Episode Trends" />
        <Tab label="Task Breakdown" />
        <Tab label="User Growth" />
      </Tabs>

      {/* Episode Trends Chart */}
      {activeTab === 0 && (
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Episode Trends (Last 30 Days)
          </Typography>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={episodeTrends}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="completed" stroke="#4caf50" name="Completed" />
              <Line type="monotone" dataKey="failed" stroke="#f44336" name="Failed" />
              <Line type="monotone" dataKey="pending" stroke="#ff9800" name="Pending" />
            </LineChart>
          </ResponsiveContainer>
        </Paper>
      )}

      {/* Task Breakdown Chart */}
      {activeTab === 1 && (
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Task Queue Breakdown
          </Typography>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={taskBreakdown}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={(entry) => `${entry.status}: ${entry.count}`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="count"
              >
                {taskBreakdown.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </Paper>
      )}

      {/* User Growth Chart */}
      {activeTab === 2 && (
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            User Growth (Last 30 Days)
          </Typography>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={userGrowth}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="new_users" stroke="#2196f3" name="New Users" />
              <Line type="monotone" dataKey="total_users" stroke="#4caf50" name="Total Users" />
            </LineChart>
          </ResponsiveContainer>
        </Paper>
      )}
    </Box>
  );
};

export default ChartsSection;
