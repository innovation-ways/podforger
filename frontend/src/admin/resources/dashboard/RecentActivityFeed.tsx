/**
 * Recent Activity Feed Component
 *
 * Displays recent audit log entries with pagination.
 * Shows user actions, timestamps, and affected resources.
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  List,
  ListItem,
  ListItemText,
  Typography,
  Chip,
  Pagination,
  CircularProgress,
} from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import { ActivityEntry } from './types';

const RecentActivityFeed: React.FC = () => {
  const [activities, setActivities] = useState<ActivityEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const dataProvider = useDataProvider();
  const notify = useNotify();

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

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
        <CircularProgress size={30} />
      </Box>
    );
  }

  if (activities.length === 0) {
    return (
      <Typography color="text.secondary">No recent activity</Typography>
    );
  }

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

  return (
    <Box>
      <List dense>
        {activities.map((activity) => (
          <ListItem key={activity.id} divider>
            <ListItemText
              primary={
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Typography variant="body2">{activity.userName}</Typography>
                  <Chip label={activity.actionType} size="small" />
                </Box>
              }
              secondary={
                <>
                  <Typography variant="caption" display="block">
                    {activity.resourceType && `${activity.resourceType} #${activity.resourceId}`}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {formatTimestamp(activity.createdAt)}
                  </Typography>
                </>
              }
            />
          </ListItem>
        ))}
      </List>

      {total > limit && (
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 2 }}>
          <Pagination
            count={Math.ceil(total / limit)}
            page={page}
            onChange={(_, value) => setPage(value)}
            size="small"
          />
        </Box>
      )}
    </Box>
  );
};

export default RecentActivityFeed;
