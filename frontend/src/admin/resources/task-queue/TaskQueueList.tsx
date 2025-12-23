/**
 * Task Queue List Component
 *
 * Features:
 * - Real-time polling every 5 seconds
 * - Progress bars for running tasks
 * - Comprehensive filtering with elegant collapsible filter panel
 * - Sortable columns (all columns)
 * - Proper scrollable table within container
 * - Cancel and retry actions
 * - Column order: ID, Task Type, Status, Progress, Created, Started, Completed, Retried, Error, Actions
 */

import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  FunctionField,
  NumberField,
  SelectInput,
  TextInput,
  DateInput,
  TopToolbar,
  ExportButton,
  FilterButton,
  useUpdate,
  useRefresh,
  useNotify,
  useRecordContext,
} from 'react-admin';
import {
  Chip,
  LinearProgress,
  Box,
  Typography,
  Tooltip,
  IconButton,
  alpha,
  useTheme,
} from '@mui/material';
import CancelIcon from '@mui/icons-material/Cancel';
import ReplayIcon from '@mui/icons-material/Replay';
import ScheduleIcon from '@mui/icons-material/Schedule';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty';
import PlayCircleIcon from '@mui/icons-material/PlayCircle';
import BlockIcon from '@mui/icons-material/Block';
import { TaskQueue, TaskStatus, TASK_TYPES } from './types';

/**
 * Task Queue Filters
 * Comprehensive filter set with Task Type, Task ID, Status, and Created Date
 */
const taskQueueFilters = [
  <TextInput
    key="id"
    source="id"
    label="Task ID"
    alwaysOn
    resettable
  />,
  <SelectInput
    key="taskType"
    source="taskType"
    label="Task Type"
    choices={TASK_TYPES.map(type => ({
      id: type,
      name: type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
    }))}
    alwaysOn
    resettable
  />,
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={[
      { id: 'pending', name: 'Pending' },
      { id: 'running', name: 'Running' },
      { id: 'completed', name: 'Completed' },
      { id: 'failed', name: 'Failed' },
      { id: 'cancelled', name: 'Cancelled' },
    ]}
    alwaysOn
    resettable
  />,
  <SelectInput
    key="createdDatePreset"
    source="createdDatePreset"
    label="Created"
    choices={[
      { id: 'all', name: 'All time' },
      { id: 'last_7_days', name: 'Last 7 days' },
      { id: 'last_30_days', name: 'Last 30 days' },
    ]}
    alwaysOn
    resettable
  />,
  <DateInput
    key="createdDateFrom"
    source="createdDateFrom"
    label="Created From (Custom)"
  />,
  <DateInput
    key="createdDateTo"
    source="createdDateTo"
    label="Created To (Custom)"
  />,
];

/**
 * Actions toolbar for list view
 */
const TaskQueueListActions = () => (
  <TopToolbar>
    <FilterButton />
    <ExportButton />
  </TopToolbar>
);

/**
 * Status icon mapping
 */
const StatusIcon: React.FC<{ status: TaskStatus }> = ({ status }) => {
  const iconMap: Record<TaskStatus, React.ReactNode> = {
    pending: <HourglassEmptyIcon fontSize="small" />,
    running: <PlayCircleIcon fontSize="small" />,
    completed: <CheckCircleIcon fontSize="small" />,
    failed: <ErrorIcon fontSize="small" />,
    cancelled: <BlockIcon fontSize="small" />,
  };
  return <>{iconMap[status]}</>;
};

/**
 * Enhanced status badge component with icon
 */
const StatusBadge: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record) return null;

  const colorMap: Record<TaskStatus, 'default' | 'primary' | 'success' | 'error' | 'warning'> = {
    pending: 'default',
    running: 'primary',
    completed: 'success',
    failed: 'error',
    cancelled: 'warning',
  };

  return (
    <Chip
      icon={<StatusIcon status={record.status} />}
      label={record.status.charAt(0).toUpperCase() + record.status.slice(1)}
      color={colorMap[record.status]}
      size="small"
      sx={{
        fontWeight: 500,
        minWidth: 95,
        '& .MuiChip-icon': {
          marginLeft: '4px',
        },
      }}
    />
  );
};

/**
 * Enhanced progress bar component
 */
const ProgressDisplay: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record) return null;

  if (record.status === 'running') {
    return (
      <Box sx={{ width: 100, minWidth: 80 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
          <Typography variant="caption" color="primary.main" fontWeight={600}>
            {record.progressPercent}%
          </Typography>
        </Box>
        <LinearProgress
          variant="determinate"
          value={record.progressPercent}
          sx={{
            height: 6,
            borderRadius: 3,
            backgroundColor: 'action.hover',
            '& .MuiLinearProgress-bar': {
              borderRadius: 3,
            },
          }}
        />
      </Box>
    );
  }

  if (record.status === 'completed') {
    return (
      <Typography variant="body2" color="success.main" fontWeight={500}>
        100%
      </Typography>
    );
  }

  return (
    <Typography variant="body2" color="text.secondary">
      —
    </Typography>
  );
};

/**
 * Task type display with formatting
 */
const TaskTypeDisplay: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record?.taskType) return <span>—</span>;

  const formatted = record.taskType
    .replace(/_/g, ' ')
    .replace(/\b\w/g, l => l.toUpperCase());

  const typeColors: Record<string, string> = {
    'episode_generation': '#2196f3',
    'rss_fetch': '#4caf50',
    'rss_fetch_all': '#43a047',
    'rss_fetch_single': '#66bb6a',
    'classification': '#9c27b0',
    'topic_generation': '#ff9800',
    'audio_generation': '#e91e63',
  };

  return (
    <Tooltip title={record.taskType} arrow placement="top">
      <Box
        component="span"
        sx={{
          color: typeColors[record.taskType] || 'text.primary',
          fontWeight: 500,
          display: 'inline-flex',
          alignItems: 'center',
          gap: 0.5,
          whiteSpace: 'nowrap',
        }}
      >
        <ScheduleIcon sx={{ fontSize: 16, opacity: 0.7 }} />
        {formatted}
      </Box>
    </Tooltip>
  );
};

/**
 * Error message display with truncation and tooltip
 */
const ErrorDisplay: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record?.errorMessage) {
    return (
      <Typography variant="body2" color="text.secondary">
        —
      </Typography>
    );
  }

  return (
    <Tooltip title={record.errorMessage} arrow placement="top">
      <Typography
        variant="body2"
        color="error.main"
        sx={{
          maxWidth: 180,
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap',
          cursor: 'help',
        }}
      >
        {record.errorMessage}
      </Typography>
    </Tooltip>
  );
};

/**
 * Cancel button component
 */
const CancelTaskButton: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  const [update, { isLoading }] = useUpdate();
  const refresh = useRefresh();
  const notify = useNotify();

  if (!record || !['pending', 'running'].includes(record.status)) {
    return null;
  }

  const handleCancel = async (e: React.MouseEvent) => {
    e.stopPropagation();

    if (!window.confirm(`Cancel task ${record.id}?`)) {
      return;
    }

    try {
      await update(
        'task-queue',
        {
          id: record.id,
          data: { action: 'cancel' },
          previousData: record,
        },
        {
          onSuccess: () => {
            notify('Task cancelled successfully', { type: 'success' });
            refresh();
          },
          onError: (error: unknown) => {
            const errorObj = error as { message?: string };
            notify(`Error: ${errorObj.message || 'Failed to cancel task'}`, {
              type: 'error',
            });
          },
        }
      );
    } catch (error: unknown) {
      const errorObj = error as { message?: string };
      notify(`Error: ${errorObj.message}`, { type: 'error' });
    }
  };

  return (
    <Tooltip title="Cancel Task" arrow>
      <IconButton
        onClick={handleCancel}
        disabled={isLoading}
        size="small"
        color="warning"
        sx={{
          '&:hover': {
            backgroundColor: 'warning.light',
            color: 'warning.contrastText',
          },
        }}
      >
        <CancelIcon fontSize="small" />
      </IconButton>
    </Tooltip>
  );
};

/**
 * Retry button component
 */
const RetryTaskButton: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  const [update, { isLoading }] = useUpdate();
  const refresh = useRefresh();
  const notify = useNotify();

  if (!record || record.status !== 'failed') {
    return null;
  }

  const handleRetry = async (e: React.MouseEvent) => {
    e.stopPropagation();

    try {
      await update(
        'task-queue',
        {
          id: record.id,
          data: { action: 'retry' },
          previousData: record,
        },
        {
          onSuccess: () => {
            notify('Task queued for retry', { type: 'success' });
            refresh();
          },
          onError: (error: unknown) => {
            const errorObj = error as { message?: string };
            notify(`Error: ${errorObj.message || 'Failed to retry task'}`, {
              type: 'error',
            });
          },
        }
      );
    } catch (error: unknown) {
      const errorObj = error as { message?: string };
      notify(`Error: ${errorObj.message}`, { type: 'error' });
    }
  };

  return (
    <Tooltip title="Retry Task" arrow>
      <IconButton
        onClick={handleRetry}
        disabled={isLoading}
        size="small"
        color="primary"
        sx={{
          '&:hover': {
            backgroundColor: 'primary.light',
            color: 'primary.contrastText',
          },
        }}
      >
        <ReplayIcon fontSize="small" />
      </IconButton>
    </Tooltip>
  );
};

/**
 * Actions column component
 */
const ActionsDisplay: React.FC = () => {
  return (
    <Box sx={{ display: 'flex', gap: 0.5, justifyContent: 'center' }}>
      <CancelTaskButton />
      <RetryTaskButton />
    </Box>
  );
};

/**
 * Hook for auto-refresh polling
 * Used as a hook instead of component to avoid interfering with List children
 */
const useAutoRefresh = () => {
  const refresh = useRefresh();

  useEffect(() => {
    const interval = setInterval(() => {
      refresh();
    }, 5000);

    return () => clearInterval(interval);
  }, [refresh]);
};

/**
 * Scrollable table container with proper overflow handling
 * Simplified structure matching UserList pattern for React Admin compatibility
 */
const ScrollableTableContainer: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const theme = useTheme();

  return (
    <Box
      sx={{
        width: '100%',
        maxHeight: 'calc(100vh - 340px)',
        minHeight: 400,
        overflowX: 'auto',
        overflowY: 'auto',
        // Custom scrollbar styling
        '&::-webkit-scrollbar': {
          width: 8,
          height: 8,
        },
        '&::-webkit-scrollbar-track': {
          backgroundColor: alpha(theme.palette.action.hover, 0.4),
          borderRadius: 4,
        },
        '&::-webkit-scrollbar-thumb': {
          backgroundColor: alpha(theme.palette.text.secondary, 0.3),
          borderRadius: 4,
          '&:hover': {
            backgroundColor: alpha(theme.palette.text.secondary, 0.5),
          },
        },
        // Table styles
        '& table': {
          minWidth: 1400,
          borderCollapse: 'separate',
          borderSpacing: 0,
        },
        '& .MuiTableCell-root': {
          padding: '12px 16px',
          whiteSpace: 'nowrap',
          borderBottom: `1px solid ${alpha(theme.palette.divider, 0.08)}`,
        },
        '& .MuiTableCell-head': {
          fontWeight: 600,
          backgroundColor: alpha(theme.palette.background.paper, 0.95),
          position: 'sticky',
          top: 0,
          zIndex: 2,
          borderBottom: `2px solid ${alpha(theme.palette.primary.main, 0.2)}`,
          fontSize: '0.8125rem',
          letterSpacing: '0.02em',
          color: theme.palette.text.secondary,
          textTransform: 'uppercase',
        },
        '& .MuiTableRow-root:hover': {
          backgroundColor: alpha(theme.palette.action.hover, 0.04),
        },
        '& .column-errorMessage .MuiTableCell-root, & td.column-errorMessage': {
          whiteSpace: 'normal',
          wordBreak: 'break-word',
          minWidth: 150,
          maxWidth: 200,
        },
      }}
    >
      {children}
    </Box>
  );
};

/**
 * Main task queue list component
 * Column order: ID, Task Type, Status, Progress, Created, Started, Completed, Retried, Error, Actions
 */
export const TaskQueueList: React.FC = () => {
  // Enable auto-refresh polling without adding a child component
  useAutoRefresh();

  return (
    <List
      actions={<TaskQueueListActions />}
      filters={taskQueueFilters}
      filterDefaultValues={{ createdDatePreset: 'all' }}
      sort={{ field: 'createdDate', order: 'DESC' }}
      perPage={25}
      title="Task Queue"
      sx={{
        '& .RaList-main': {
          maxWidth: '100%',
        },
        '& .RaList-content': {
          backgroundColor: 'transparent',
          boxShadow: 'none',
        },
      }}
    >
      <ScrollableTableContainer>
        <Datagrid
          rowClick="show"
          bulkActionButtons={false}
        >
          {/* Column 1: ID */}
          <NumberField
            source="id"
            label="ID"
            sortable={true}
          />

          {/* Column 2: Task Type */}
          <FunctionField
            source="taskType"
            label="Task Type"
            sortable={true}
            render={() => <TaskTypeDisplay />}
          />

          {/* Column 3: Status */}
          <FunctionField
            source="status"
            label="Status"
            sortable={true}
            render={() => <StatusBadge />}
          />

          {/* Column 4: Progress */}
          <FunctionField
            source="progressPercent"
            label="Progress"
            sortable={true}
            render={() => <ProgressDisplay />}
          />

          {/* Column 5: Created */}
          <DateField
            source="createdDate"
            label="Created"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            }}
          />

          {/* Column 6: Started */}
          <DateField
            source="startedAt"
            label="Started"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            }}
          />

          {/* Column 7: Completed */}
          <DateField
            source="completedAt"
            label="Completed"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            }}
          />

          {/* Column 8: Retried */}
          <NumberField
            source="retryCount"
            label="Retried"
            sortable={true}
          />

          {/* Column 9: Error */}
          <FunctionField
            source="errorMessage"
            label="Error"
            sortable={true}
            render={() => <ErrorDisplay />}
          />

          {/* Column 10: Actions */}
          <FunctionField
            label="Actions"
            render={() => <ActionsDisplay />}
          />
        </Datagrid>
      </ScrollableTableContainer>
    </List>
  );
};
