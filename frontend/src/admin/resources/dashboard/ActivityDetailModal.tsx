/**
 * Activity Detail Modal Component
 *
 * Displays comprehensive details about a specific activity entry
 * with structured information presentation.
 */

import React from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  IconButton,
  Box,
  Typography,
  Divider,
  Chip,
  alpha,
  useTheme,
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import { ActivityEntry } from './types';
import { tokens } from '../../theme';

interface ActivityDetailModalProps {
  activity: ActivityEntry | null;
  open: boolean;
  onClose: () => void;
}

const ActivityDetailModal: React.FC<ActivityDetailModalProps> = ({
  activity,
  open,
  onClose,
}) => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  if (!activity) return null;

  const formatFullTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    return date.toLocaleString('en-US', {
      weekday: 'short',
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };

  const getActionColor = (actionType: string) => {
    const type = actionType.toLowerCase();
    if (type.includes('create') || type.includes('add')) return tokens.emerald[500];
    if (type.includes('delete') || type.includes('remove')) return tokens.rose[500];
    if (type.includes('update') || type.includes('edit')) return tokens.sky[500];
    if (type.includes('login') || type.includes('auth')) return tokens.amber[500];
    return tokens.slate[500];
  };

  const actionColor = getActionColor(activity.actionType);

  const renderDetailSection = (label: string, value: any) => {
    if (!value) return null;

    return (
      <Box sx={{ mb: 2 }}>
        <Typography
          sx={{
            fontSize: '0.7rem',
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
            color: isDark ? tokens.slate[500] : tokens.slate[400],
            mb: 0.5,
          }}
        >
          {label}
        </Typography>
        <Typography
          sx={{
            fontSize: '0.875rem',
            color: isDark ? tokens.slate[200] : tokens.slate[800],
            fontFamily: typeof value === 'object' ? '"JetBrains Mono", monospace' : 'inherit',
          }}
        >
          {typeof value === 'object' ? JSON.stringify(value, null, 2) : value}
        </Typography>
      </Box>
    );
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="sm"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 3,
          backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
          backgroundImage: 'none',
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        },
      }}
    >
      {/* Header */}
      <DialogTitle
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          pb: 2,
          borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box
            sx={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              backgroundColor: actionColor,
              boxShadow: `0 0 12px ${alpha(actionColor, 0.5)}`,
            }}
          />
          <Typography
            variant="h6"
            sx={{
              fontWeight: 600,
              fontSize: '1.125rem',
              color: isDark ? tokens.slate[100] : tokens.slate[900],
            }}
          >
            Activity Details
          </Typography>
        </Box>
        <IconButton
          onClick={onClose}
          size="small"
          sx={{
            color: isDark ? tokens.slate[400] : tokens.slate[600],
            '&:hover': {
              backgroundColor: isDark
                ? alpha(tokens.slate[800], 0.5)
                : alpha(tokens.slate[200], 0.5),
            },
          }}
        >
          <CloseIcon fontSize="small" />
        </IconButton>
      </DialogTitle>

      {/* Content */}
      <DialogContent sx={{ pt: 3, pb: 3 }}>
        {/* Action Type Badge */}
        <Box sx={{ mb: 3 }}>
          <Chip
            label={activity.actionType}
            sx={{
              backgroundColor: alpha(actionColor, isDark ? 0.15 : 0.1),
              color: actionColor,
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: '0.7rem',
              fontWeight: 600,
              letterSpacing: '0.05em',
              textTransform: 'uppercase',
              border: `1px solid ${alpha(actionColor, isDark ? 0.3 : 0.2)}`,
            }}
          />
        </Box>

        <Divider sx={{ mb: 3, borderColor: isDark ? tokens.slate[800] : tokens.slate[200] }} />

        {/* User Information */}
        {renderDetailSection('User', activity.userName)}
        {activity.userEmail && renderDetailSection('Email', activity.userEmail)}

        {/* Resource Information */}
        {activity.resourceType && renderDetailSection('Resource Type', activity.resourceType)}
        {activity.resourceId && renderDetailSection('Resource ID', `#${activity.resourceId}`)}

        {/* Timestamp */}
        {renderDetailSection('Timestamp', formatFullTimestamp(activity.createdAt))}

        {/* IP Address */}
        {activity.ipAddress && renderDetailSection('IP Address', activity.ipAddress)}

        {/* Additional Details */}
        {activity.details && Object.keys(activity.details).length > 0 && (
          <>
            <Divider sx={{ my: 3, borderColor: isDark ? tokens.slate[800] : tokens.slate[200] }} />
            <Typography
              sx={{
                fontSize: '0.7rem',
                fontWeight: 600,
                textTransform: 'uppercase',
                letterSpacing: '0.08em',
                color: isDark ? tokens.slate[500] : tokens.slate[400],
                mb: 1.5,
              }}
            >
              Additional Details
            </Typography>
            <Box
              sx={{
                backgroundColor: isDark ? tokens.slate[950] : tokens.slate[50],
                border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
                borderRadius: 2,
                p: 2,
              }}
            >
              {Object.entries(activity.details).map(([key, value]) => (
                <Box key={key} sx={{ mb: 1.5, '&:last-child': { mb: 0 } }}>
                  <Typography
                    sx={{
                      fontSize: '0.7rem',
                      fontWeight: 600,
                      color: isDark ? tokens.slate[500] : tokens.slate[500],
                      mb: 0.25,
                    }}
                  >
                    {key}:
                  </Typography>
                  <Typography
                    sx={{
                      fontSize: '0.8rem',
                      fontFamily: '"JetBrains Mono", monospace',
                      color: isDark ? tokens.slate[300] : tokens.slate[700],
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word',
                    }}
                  >
                    {typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}
                  </Typography>
                </Box>
              ))}
            </Box>
          </>
        )}

        {/* Activity ID */}
        <Box
          sx={{
            mt: 3,
            pt: 2,
            borderTop: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          }}
        >
          <Typography
            sx={{
              fontSize: '0.7rem',
              fontFamily: '"JetBrains Mono", monospace',
              color: isDark ? tokens.slate[600] : tokens.slate[400],
              textAlign: 'center',
            }}
          >
            Activity ID: {activity.id}
          </Typography>
        </Box>
      </DialogContent>
    </Dialog>
  );
};

export default ActivityDetailModal;
