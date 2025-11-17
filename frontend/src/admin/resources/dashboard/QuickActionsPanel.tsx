/**
 * Quick Actions Panel Component
 *
 * Provides 4 action buttons for common admin tasks:
 * - Launch RSS Fetch
 * - Launch Classification
 * - View Task Queue
 * - System Settings
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React, { useState } from 'react';
import { Box, Button, CircularProgress } from '@mui/material';
import { RssFeed, Category, Queue as QueueIcon, Settings } from '@mui/icons-material';
import { useDataProvider, useNotify, useRedirect } from 'react-admin';

interface QuickActionsPanelProps {
  onActionComplete?: () => void;
}

const QuickActionsPanel: React.FC<QuickActionsPanelProps> = ({ onActionComplete }) => {
  const [loading, setLoading] = useState<string | null>(null);
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const redirect = useRedirect();

  const handleAction = async (action: string, endpoint: string) => {
    try {
      setLoading(action);
      const { data } = await dataProvider.create(endpoint, { data: {} });

      if (data.success) {
        notify(data.message, { type: 'success' });
        if (onActionComplete) {
          onActionComplete();
        }
      } else {
        notify(data.message, { type: 'warning' });
      }
    } catch (error) {
      notify(`Failed to ${action}`, { type: 'error' });
      console.error(`${action} error:`, error);
    } finally {
      setLoading(null);
    }
  };

  const actions = [
    {
      label: 'Launch RSS Fetch',
      icon: <RssFeed />,
      color: 'primary' as const,
      onClick: () => handleAction('launch RSS fetch', 'dashboard/actions/launch-rss-fetch'),
    },
    {
      label: 'Launch Classification',
      icon: <Category />,
      color: 'secondary' as const,
      onClick: () => handleAction('launch classification', 'dashboard/actions/launch-classification'),
    },
    {
      label: 'View Task Queue',
      icon: <QueueIcon />,
      color: 'info' as const,
      onClick: () => redirect('/task-queue'),
    },
    {
      label: 'System Settings',
      icon: <Settings />,
      color: 'inherit' as const,
      onClick: () => redirect('/settings'),
    },
  ];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      {actions.map((action, index) => (
        <Button
          key={index}
          variant="contained"
          color={action.color}
          startIcon={loading === action.label ? <CircularProgress size={20} /> : action.icon}
          onClick={action.onClick}
          disabled={loading !== null}
          fullWidth
          sx={{ justifyContent: 'flex-start', p: 1.5 }}
        >
          {action.label}
        </Button>
      ))}
    </Box>
  );
};

export default QuickActionsPanel;
