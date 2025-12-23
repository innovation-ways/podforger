/**
 * Recent Activity Feed Component
 *
 * Modern, clean activity feed with click-to-view details functionality.
 * Displays recent system activities with color-coded badges and timestamps.
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  CircularProgress,
  alpha,
  useTheme,
  Fade,
} from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import { ActivityEntry } from './types';
import { tokens } from '../../theme';
import ActivityDetailModal from './ActivityDetailModal';

const RecentActivityFeed: React.FC = () => {
  const [activities, setActivities] = useState<ActivityEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [selectedActivity, setSelectedActivity] = useState<ActivityEntry | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const limit = 5; // Show 5 items for a cleaner, shorter display

  const fetchActivities = async () => {
    try {
      setLoading(true);
      const offset = (page - 1) * limit;
      const response = await dataProvider.getList('dashboard/activity', {
        pagination: { page, perPage: limit },
        filter: {},
        sort: { field: 'createdAt', order: 'DESC' },
      });

      setActivities(response.data || []);
      setTotal(response.total || 0);
    } catch (error) {
      notify('Failed to load activity feed', { type: 'error' });
      console.error('Activity feed error:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchActivities();
  }, [page]);

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);

    if (diffMins < 60) {
      return `${diffMins}m ago`;
    } else if (diffMins < 1440) {
      return `${Math.floor(diffMins / 60)}h ago`;
    } else {
      return date.toLocaleDateString();
    }
  };

  const getActionColor = (actionType: string) => {
    const type = actionType.toLowerCase();
    if (type.includes('create') || type.includes('add')) return tokens.emerald[500];
    if (type.includes('delete') || type.includes('remove')) return tokens.rose[500];
    if (type.includes('update') || type.includes('edit')) return tokens.sky[500];
    if (type.includes('login') || type.includes('auth')) return tokens.amber[500];
    return tokens.slate[500];
  };

  const handleActivityClick = (activity: ActivityEntry) => {
    setSelectedActivity(activity);
    setModalOpen(true);
  };

  const handleModalClose = () => {
    setModalOpen(false);
    setTimeout(() => setSelectedActivity(null), 200); // Clear after animation
  };

  const handleLoadMore = () => {
    setPage(page + 1);
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress size={28} sx={{ color: tokens.emerald[500] }} />
      </Box>
    );
  }

  if (activities.length === 0) {
    return (
      <Box
        sx={{
          p: 4,
          textAlign: 'center',
          color: isDark ? tokens.slate[500] : tokens.slate[400],
        }}
      >
        <Typography sx={{ fontSize: '0.875rem' }}>No recent activity</Typography>
      </Box>
    );
  }

  return (
    <>
      <Box>
        {/* Activity List */}
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          {activities.map((activity, index) => {
            const actionColor = getActionColor(activity.actionType);

            return (
              <Fade in={true} timeout={300} style={{ transitionDelay: `${index * 50}ms` }} key={activity.id}>
                <Box
                  onClick={() => handleActivityClick(activity)}
                  sx={{
                    display: 'flex',
                    gap: 2,
                    p: 2,
                    borderRadius: 2,
                    backgroundColor: isDark ? alpha(tokens.slate[800], 0.3) : alpha(tokens.slate[100], 0.5),
                    border: `1px solid ${isDark ? alpha(tokens.slate[700], 0.3) : alpha(tokens.slate[200], 0.8)}`,
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    '&:hover': {
                      backgroundColor: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[200], 0.7),
                      borderColor: isDark ? tokens.slate[600] : tokens.slate[300],
                      transform: 'translateX(4px)',
                      boxShadow: isDark
                        ? `0 4px 12px ${alpha(tokens.slate[950], 0.5)}`
                        : `0 4px 12px ${alpha(tokens.slate[300], 0.3)}`,
                    },
                  }}
                >
                  {/* Status Indicator */}
                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'flex-start',
                      pt: 0.5,
                    }}
                  >
                    <Box
                      sx={{
                        width: 8,
                        height: 8,
                        borderRadius: '50%',
                        backgroundColor: actionColor,
                        boxShadow: `0 0 10px ${alpha(actionColor, 0.5)}`,
                      }}
                    />
                  </Box>

                  {/* Content */}
                  <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                    {/* User and Action */}
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.75, flexWrap: 'wrap' }}>
                      <Typography
                        sx={{
                          fontWeight: 600,
                          fontSize: '0.875rem',
                          color: isDark ? tokens.slate[200] : tokens.slate[800],
                        }}
                      >
                        {activity.userName}
                      </Typography>
                      <Box
                        sx={{
                          px: 1.5,
                          py: 0.5,
                          borderRadius: 1.5,
                          backgroundColor: alpha(actionColor, isDark ? 0.2 : 0.15),
                          border: `1px solid ${alpha(actionColor, isDark ? 0.3 : 0.25)}`,
                        }}
                      >
                        <Typography
                          sx={{
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.65rem',
                            fontWeight: 600,
                            color: actionColor,
                            textTransform: 'uppercase',
                            letterSpacing: '0.06em',
                          }}
                        >
                          {activity.actionType}
                        </Typography>
                      </Box>
                    </Box>

                    {/* Resource Info */}
                    {activity.resourceType && (
                      <Typography
                        sx={{
                          fontSize: '0.8rem',
                          color: isDark ? tokens.slate[400] : tokens.slate[600],
                          mb: 0.5,
                        }}
                      >
                        {activity.resourceType}
                        {activity.resourceId && (
                          <Typography
                            component="span"
                            sx={{
                              fontFamily: '"JetBrains Mono", monospace',
                              fontSize: '0.75rem',
                              color: isDark ? tokens.slate[500] : tokens.slate[500],
                              ml: 0.5,
                            }}
                          >
                            #{activity.resourceId}
                          </Typography>
                        )}
                      </Typography>
                    )}

                    {/* Timestamp */}
                    <Typography
                      sx={{
                        fontFamily: '"JetBrains Mono", monospace',
                        fontSize: '0.7rem',
                        color: isDark ? tokens.slate[600] : tokens.slate[400],
                      }}
                    >
                      {formatTimestamp(activity.createdAt)}
                    </Typography>
                  </Box>
                </Box>
              </Fade>
            );
          })}
        </Box>

        {/* Load More Button */}
        {activities.length < total && (
          <Box sx={{ display: 'flex', justifyContent: 'center', mt: 3 }}>
            <Button
              onClick={handleLoadMore}
              disabled={loading}
              endIcon={<ExpandMoreIcon />}
              sx={{
                textTransform: 'none',
                fontWeight: 500,
                fontSize: '0.8rem',
                color: tokens.emerald[500],
                borderColor: isDark ? alpha(tokens.emerald[500], 0.3) : alpha(tokens.emerald[500], 0.2),
                '&:hover': {
                  borderColor: tokens.emerald[500],
                  backgroundColor: alpha(tokens.emerald[500], isDark ? 0.1 : 0.05),
                },
              }}
              variant="outlined"
            >
              Load More Activities
            </Button>
          </Box>
        )}
      </Box>

      {/* Activity Detail Modal */}
      <ActivityDetailModal activity={selectedActivity} open={modalOpen} onClose={handleModalClose} />
    </>
  );
};

export default RecentActivityFeed;
