/**
 * System Status Cards Component
 *
 * Displays 4 stat cards showing key system metrics:
 * - Active Podcasts
 * - Total Users
 * - Task Queue Status
 * - Episode Status
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React from 'react';
import { Box, Card, CardContent, Typography, CircularProgress, Grid, } from '@mui/material';
import { Podcasts, People, Queue, VideoLibrary } from '@mui/icons-material';
import { DashboardStats } from './types';

interface SystemStatusCardsProps {
  stats: DashboardStats | null;
  loading: boolean;
}

const SystemStatusCards: React.FC<SystemStatusCardsProps> = ({ stats, loading }) => {
  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }} >
        <CircularProgress />
      </Box>
    );
  }

  if (!stats) {
    return (
      <Typography color="text.secondary">No data available</Typography>
    );
  }

  const cards = [
    {
      title: 'Active Podcasts',
      value: stats.activePodcasts,
      icon: <Podcasts sx={{ fontSize: 40, color: 'primary.main' }} />,
      color: '#1976d2',
    },
    {
      title: 'Total Users',
      value: `${stats.activeUsers}/${stats.totalUsers}`,
      subtitle: 'Active / Total',
      icon: <People sx={{ fontSize: 40, color: 'success.main' }} />,
      color: '#2e7d32',
    },
    {
      title: 'Tasks',
      value: stats.taskQueueStats.pending + stats.taskQueueStats.running,
      subtitle: `${stats.taskQueueStats.pending} pending, ${stats.taskQueueStats.running} running`,
      icon: <Queue sx={{ fontSize: 40, color: 'warning.main' }} />,
      color: '#ed6c02',
    },
    {
      title: 'Episodes',
      value: stats.episodeStats.completed,
      subtitle: `${stats.episodeStats.generating} generating, ${stats.episodeStats.failed} failed`,
      icon: <VideoLibrary sx={{ fontSize: 40, color: 'info.main' }} />,
      color: '#0288d1',
    },
  ];

  return (
    <Grid container spacing={3}>
      {cards.map((card, index) => (
        <Grid size={{ xs: 12, sm: 6, md: 3 }}key={index}>
          <Card sx={{ height: '100%', boxShadow: 2 }} >
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }} >
                {card.icon}
                <Typography variant="h6" sx={{ ml: 2, flexGrow: 1 }} >
                  {card.title}
                </Typography>
              </Box>
              <Typography variant="h3" sx={{ fontWeight: 'bold', color: card.color }} >
                {card.value}
              </Typography>
              {card.subtitle && (
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }} >
                  {card.subtitle}
                </Typography>
              )}
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
};

export default SystemStatusCards;
