/**
 * System Status Cards Component
 *
 * Displays 5 refined stat cards showing key system metrics:
 * - Active Podcasts
 * - Total Users
 * - Task Queue Status
 * - Episode Status
 * - Feedback (F100)
 *
 * Modern design with subtle gradients and clean typography.
 * Cards are clickable and navigate to their respective pages.
 */

import React from 'react';
import { Box, Typography, CircularProgress, alpha, useTheme, ButtonBase } from '@mui/material';
import { Podcasts, People, Queue, VideoLibrary, TrendingUp, TrendingDown, Feedback } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { DashboardStats } from './types';
import { tokens } from '../../theme';

interface SystemStatusCardsProps {
  stats: DashboardStats | null;
  loading: boolean;
}

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accentColor: string;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  linkTo?: string;
}

const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  accentColor,
  trend,
  trendValue,
  linkTo,
}) => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';
  const navigate = useNavigate();

  const handleClick = () => {
    if (linkTo) {
      navigate(linkTo);
    }
  };

  return (
    <ButtonBase
      onClick={handleClick}
      sx={{
        display: 'block',
        width: '100%',
        textAlign: 'left',
        cursor: linkTo ? 'pointer' : 'default',
      }}
    >
      <Box
        sx={{
          backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          borderRadius: 3,
          p: 3,
          position: 'relative',
          overflow: 'hidden',
          transition: 'all 0.2s ease',
          '&:hover': {
            borderColor: isDark ? tokens.slate[700] : tokens.slate[300],
            transform: 'translateY(-2px)',
            boxShadow: linkTo ? `0 4px 12px ${alpha(accentColor, 0.15)}` : 'none',
          },
        }}
      >
      {/* Accent gradient overlay */}
      <Box
        sx={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 3,
          background: `linear-gradient(90deg, ${accentColor} 0%, ${alpha(accentColor, 0.5)} 100%)`,
        }}
      />

      {/* Icon */}
      <Box
        sx={{
          width: 48,
          height: 48,
          borderRadius: 2,
          backgroundColor: alpha(accentColor, isDark ? 0.15 : 0.1),
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          mb: 2,
        }}
      >
        <Box sx={{ color: accentColor, display: 'flex' }}>{icon}</Box>
      </Box>

      {/* Title */}
      <Typography
        variant="overline"
        sx={{
          color: isDark ? tokens.slate[400] : tokens.slate[500],
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: '0.65rem',
          letterSpacing: '0.1em',
          fontWeight: 600,
          display: 'block',
          mb: 0.5,
        }}
      >
        {title}
      </Typography>

      {/* Value */}
      <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1 }}>
        <Typography
          variant="h3"
          sx={{
            fontWeight: 700,
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: '2rem',
            color: isDark ? tokens.slate[100] : tokens.slate[900],
            lineHeight: 1,
          }}
        >
          {value}
        </Typography>

        {/* Trend indicator */}
        {trend && trendValue && (
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 0.25,
              px: 0.75,
              py: 0.25,
              borderRadius: 1,
              backgroundColor:
                trend === 'up'
                  ? alpha(tokens.emerald[500], isDark ? 0.15 : 0.1)
                  : trend === 'down'
                  ? alpha(tokens.rose[500], isDark ? 0.15 : 0.1)
                  : alpha(tokens.slate[500], 0.1),
            }}
          >
            {trend === 'up' ? (
              <TrendingUp sx={{ fontSize: 14, color: tokens.emerald[500] }} />
            ) : trend === 'down' ? (
              <TrendingDown sx={{ fontSize: 14, color: tokens.rose[500] }} />
            ) : null}
            <Typography
              sx={{
                fontSize: '0.7rem',
                fontFamily: '"JetBrains Mono", monospace',
                fontWeight: 500,
                color:
                  trend === 'up'
                    ? tokens.emerald[500]
                    : trend === 'down'
                    ? tokens.rose[500]
                    : tokens.slate[500],
              }}
            >
              {trendValue}
            </Typography>
          </Box>
        )}
      </Box>

      {/* Subtitle */}
      {subtitle && (
        <Typography
          variant="body2"
          sx={{
            color: isDark ? tokens.slate[500] : tokens.slate[500],
            mt: 1,
            fontSize: '0.8rem',
          }}
        >
          {subtitle}
        </Typography>
      )}
      </Box>
    </ButtonBase>
  );
};

const SystemStatusCards: React.FC<SystemStatusCardsProps> = ({ stats, loading }) => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  if (loading) {
    return (
      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: {
            xs: '1fr',
            sm: 'repeat(2, 1fr)',
            lg: 'repeat(5, 1fr)',
          },
          gap: 3,
        }}
      >
        {[1, 2, 3, 4, 5].map((i) => (
          <Box
            key={i}
            sx={{
              backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
              border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
              borderRadius: 3,
              p: 3,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              minHeight: 160,
            }}
          >
            <CircularProgress size={32} sx={{ color: tokens.emerald[500] }} />
          </Box>
        ))}
      </Box>
    );
  }

  if (!stats) {
    return (
      <Box
        sx={{
          backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          borderRadius: 3,
          p: 4,
          textAlign: 'center',
        }}
      >
        <Typography color="text.secondary">No data available</Typography>
      </Box>
    );
  }

  const cards: StatCardProps[] = [
    {
      title: 'Active Podcasts',
      value: stats.activePodcasts,
      icon: <Podcasts sx={{ fontSize: 24 }} />,
      accentColor: tokens.emerald[500],
      subtitle: 'Currently publishing',
      linkTo: '/podcasts',
    },
    {
      title: 'Total Users',
      value: stats.totalUsers,
      subtitle: `${stats.activeUsers} active this week`,
      icon: <People sx={{ fontSize: 24 }} />,
      accentColor: tokens.sky[500],
      linkTo: '/users',
    },
    {
      title: 'Task Queue',
      value: stats.taskQueueStats.pending + stats.taskQueueStats.running,
      subtitle: `${stats.taskQueueStats.pending} pending • ${stats.taskQueueStats.running} running`,
      icon: <Queue sx={{ fontSize: 24 }} />,
      accentColor: tokens.amber[500],
      linkTo: '/task-queue',
    },
    {
      title: 'Episodes',
      value: stats.episodeStats.completed,
      subtitle: `${stats.episodeStats.generating} generating • ${stats.episodeStats.failed} failed`,
      icon: <VideoLibrary sx={{ fontSize: 24 }} />,
      accentColor: tokens.emerald[500],
      trend: stats.episodeStats.failed > 0 ? 'down' : 'up',
      trendValue: stats.episodeStats.failed > 0 ? `${stats.episodeStats.failed} errors` : 'Healthy',
      linkTo: '/episodes',
    },
    {
      title: 'Feedback',
      value: stats.feedbackStats?.actionableCount ?? 0,
      subtitle: `${stats.feedbackStats?.new ?? 0} new • ${stats.feedbackStats?.inReview ?? 0} in review`,
      icon: <Feedback sx={{ fontSize: 24 }} />,
      accentColor: tokens.violet[500],
      linkTo: '/feedback?filter={"status":"new"}',
    },
  ];

  return (
    <Box
      sx={{
        display: 'grid',
        gridTemplateColumns: {
          xs: '1fr',
          sm: 'repeat(2, 1fr)',
          lg: 'repeat(5, 1fr)',
        },
        gap: 3,
      }}
    >
      {cards.map((card, index) => (
        <StatCard key={index} {...card} />
      ))}
    </Box>
  );
};

export default SystemStatusCards;
