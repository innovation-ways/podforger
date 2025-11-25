/**
 * Recent Activity Feed Component
 *
 * Refined activity timeline with modern styling and clean typography.
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Pagination,
  CircularProgress,
  alpha,
  useTheme,
} from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import { ActivityEntry } from './types';
import { tokens } from '../../theme';

const RecentActivityFeed: React.FC = () => {
  const [activities, setActivities] = useState<ActivityEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const limit = 10;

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
    <Box>
      {/* Activity List */}
      <Box sx={{ display: 'flex', flexDirection: 'column' }}>
        {activities.map((activity, index) => {
          const actionColor = getActionColor(activity.actionType);
          const isLast = index === activities.length - 1;

          return (
            <Box
              key={activity.id}
              sx={{
                display: 'flex',
                gap: 2,
                py: 2,
                px: 1,
                borderBottom: isLast ? 'none' : `1px solid ${isDark ? tokens.slate[800] : tokens.slate[100]}`,
                transition: 'background-color 0.15s ease',
                borderRadius: 1,
                '&:hover': {
                  backgroundColor: isDark ? alpha(tokens.slate[800], 0.3) : alpha(tokens.slate[100], 0.5),
                },
              }}
            >
              {/* Timeline dot */}
              <Box
                sx={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  pt: 0.5,
                }}
              >
                <Box
                  sx={{
                    width: 10,
                    height: 10,
                    borderRadius: '50%',
                    backgroundColor: actionColor,
                    boxShadow: `0 0 8px ${alpha(actionColor, 0.4)}`,
                  }}
                />
                {!isLast && (
                  <Box
                    sx={{
                      width: 2,
                      flexGrow: 1,
                      backgroundColor: isDark ? tokens.slate[800] : tokens.slate[200],
                      mt: 1,
                      borderRadius: 1,
                    }}
                  />
                )}
              </Box>

              {/* Content */}
              <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                  <Typography
                    sx={{
                      fontWeight: 500,
                      fontSize: '0.875rem',
                      color: isDark ? tokens.slate[200] : tokens.slate[800],
                    }}
                  >
                    {activity.userName}
                  </Typography>
                  <Box
                    sx={{
                      px: 1,
                      py: 0.25,
                      borderRadius: 1,
                      backgroundColor: alpha(actionColor, isDark ? 0.15 : 0.1),
                    }}
                  >
                    <Typography
                      sx={{
                        fontFamily: '"JetBrains Mono", monospace',
                        fontSize: '0.65rem',
                        fontWeight: 500,
                        color: actionColor,
                        textTransform: 'uppercase',
                        letterSpacing: '0.05em',
                      }}
                    >
                      {activity.actionType}
                    </Typography>
                  </Box>
                </Box>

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

                <Typography
                  sx={{
                    fontFamily: '"JetBrains Mono", monospace',
                    fontSize: '0.7rem',
                    color: isDark ? tokens.slate[500] : tokens.slate[400],
                  }}
                >
                  {formatTimestamp(activity.createdAt)}
                </Typography>
              </Box>
            </Box>
          );
        })}
      </Box>

      {/* Pagination */}
      {total > limit && (
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'center',
            pt: 2,
            mt: 1,
            borderTop: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          }}
        >
          <Pagination
            count={Math.ceil(total / limit)}
            page={page}
            onChange={(_, value) => setPage(value)}
            size="small"
            sx={{
              '& .MuiPaginationItem-root': {
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: '0.75rem',
                color: isDark ? tokens.slate[400] : tokens.slate[600],
                '&.Mui-selected': {
                  backgroundColor: alpha(tokens.emerald[500], isDark ? 0.15 : 0.1),
                  color: tokens.emerald[isDark ? 400 : 600],
                },
              },
            }}
          />
        </Box>
      )}
    </Box>
  );
};

export default RecentActivityFeed;
