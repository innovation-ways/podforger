/**
 * Task Queue List Component
 *
 * Features:
 * - Real-time polling every 5 seconds
 * - Progress bars for running tasks
 * - Comprehensive filtering by all fields
 * - Sortable columns
 * - Scrollable table within container
 * - Cancel and retry actions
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
  TopToolbar,
  ExportButton,
  FilterButton,
  useUpdate,
  useRefresh,
  useNotify,
  Button,
  useListContext,
  useRecordContext,
} from 'react-admin';
import { Chip, LinearProgress, Box, Typography, Tooltip, IconButton } from '@mui/material';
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
 * Hook to fix horizontal overflow on parent containers
 * Ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    // Target all parent containers that might cause page-level horizontal scroll
    const html = document.documentElement;
    const body = document.body;
    const layoutContent = document.querySelector('.RaLayout-content') as HTMLElement;
    const mainContent = document.querySelector('.RaLayout-contentWithSidebar') as HTMLElement;
    const listMain = document.querySelector('.RaList-main') as HTMLElement;
    const listContent = document.querySelector('.RaList-content') as HTMLElement;
    const paper = listMain?.querySelector('.MuiPaper-root') as HTMLElement;

    // Prevent page-level horizontal scrolling
    html.style.overflowX = 'hidden';
    body.style.overflowX = 'hidden';

    if (layoutContent) {
      layoutContent.style.maxWidth = '100%';
      layoutContent.style.overflowX = 'hidden';
    }
    if (mainContent) {
      mainContent.style.maxWidth = '100%';
      mainContent.style.overflowX = 'hidden';
    }
    if (listMain) {
      listMain.style.maxWidth = '100%';
      listMain.style.overflowX = 'hidden';
    }
    if (listContent) {
      listContent.style.maxWidth = '100%';
      listContent.style.overflowX = 'hidden';
    }
    if (paper) {
      paper.style.maxWidth = '100%';
      paper.style.overflowX = 'hidden';
    }

    return () => {
      html.style.overflowX = '';
      body.style.overflowX = '';
      if (layoutContent) {
        layoutContent.style.maxWidth = '';
        layoutContent.style.overflowX = '';
      }
      if (mainContent) {
        mainContent.style.maxWidth = '';
        mainContent.style.overflowX = '';
      }
      if (listMain) {
        listMain.style.maxWidth = '';
        listMain.style.overflowX = '';
      }
      if (listContent) {
        listContent.style.maxWidth = '';
        listContent.style.overflowX = '';
      }
      if (paper) {
        paper.style.maxWidth = '';
        paper.style.overflowX = '';
      }
    };
  }, []);
};

/**
 * Scrollable table wrapper component
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      overflowX: 'auto',
      overflowY: 'visible',
      '& table': {
        minWidth: 1200,
      },
      '& .MuiTableCell-root': {
        padding: '12px 16px',
        whiteSpace: 'nowrap',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
        position: 'sticky',
        top: 0,
        zIndex: 1,
      },
      '& .column-errorMessage .MuiTableCell-root, & td.column-errorMessage': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 150,
        maxWidth: 250,
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Comprehensive filters for task queue list
 */
const TaskQueueFilters = [
  <TextInput
    key="id"
    source="id"
    label="Task ID"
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
  />,
  <SelectInput
    key="taskType"
    source="taskType"
    label="Task Type"
    choices={TASK_TYPES.map((type) => ({
      id: type,
      name: type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
    }))}
    alwaysOn
  />,
  <SelectInput
    key="priority"
    source="priority"
    label="Priority"
    choices={[
      { id: 0, name: 'Normal (0)' },
      { id: 5, name: 'Medium (5)' },
      { id: 10, name: 'High (10)' },
    ]}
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
 * Enhanced status badge component with icon - uses useRecordContext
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
        '& .MuiChip-icon': {
          marginLeft: '4px',
        },
      }}
    />
  );
};

/**
 * Enhanced progress bar component - uses useRecordContext
 */
const ProgressDisplay: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record) return null;

  // Show progress for running tasks
  if (record.status === 'running') {
    return (
      <Box sx={{ width: 120, minWidth: 100 }}>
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

  // Show completion indicator for completed tasks
  if (record.status === 'completed') {
    return (
      <Typography variant="body2" color="success.main" fontWeight={500}>
        100%
      </Typography>
    );
  }

  // Show dash for other statuses
  return (
    <Typography variant="body2" color="text.secondary">
      -
    </Typography>
  );
};

/**
 * Task type display with formatting - uses useRecordContext
 */
const TaskTypeDisplay: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record?.taskType) return <span>-</span>;

  // Format task type for display
  const formatted = record.taskType
    .replace(/_/g, ' ')
    .replace(/\b\w/g, l => l.toUpperCase());

  // Color coding based on task type
  const typeColors: Record<string, string> = {
    'episode_generation': '#2196f3',
    'rss_fetch': '#4caf50',
    'rss_fetch_all': '#4caf50',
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
        }}
      >
        <ScheduleIcon sx={{ fontSize: 16, opacity: 0.7 }} />
        {formatted}
      </Box>
    </Tooltip>
  );
};

/**
 * Error message display with truncation and tooltip - uses useRecordContext
 */
const ErrorDisplay: React.FC = () => {
  const record = useRecordContext<TaskQueue>();
  if (!record?.errorMessage) {
    return (
      <Typography variant="body2" color="text.secondary">
        -
      </Typography>
    );
  }

  return (
    <Tooltip title={record.errorMessage} arrow placement="top">
      <Typography
        variant="body2"
        color="error.main"
        sx={{
          maxWidth: 200,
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
 * Cancel button component - uses useRecordContext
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
 * Retry button component - uses useRecordContext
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
 * Actions column component - uses child components with useRecordContext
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
 * Auto-refresh component for polling
 */
const AutoRefresh = () => {
  const refresh = useRefresh();
  const { data } = useListContext();

  useEffect(() => {
    // Poll every 5 seconds
    const interval = setInterval(() => {
      refresh();
    }, 5000);

    return () => clearInterval(interval);
  }, [refresh]);

  return null;
};

/**
 * Main task queue list component
 */
export const TaskQueueList: React.FC = () => {
  useFixLayoutOverflow();

  return (
    <List
      filters={TaskQueueFilters}
      actions={<TaskQueueListActions />}
      sort={{ field: 'createdDate', order: 'DESC' }}
      perPage={25}
      title="Task Queue"
    >
      <AutoRefresh />
      <ScrollableTableWrapper>
        <Datagrid
          rowClick="show"
          bulkActionButtons={false}
          sx={{
            '& .RaDatagrid-row:hover': {
              backgroundColor: 'action.hover',
            },
          }}
        >
          <NumberField
            source="id"
            label="ID"
            sortable={true}
          />
          <FunctionField
            source="taskType"
            label="Task Type"
            sortable={true}
            render={() => <TaskTypeDisplay />}
          />
          <FunctionField
            source="status"
            label="Status"
            sortable={true}
            render={() => <StatusBadge />}
          />
          <FunctionField
            source="progressPercent"
            label="Progress"
            sortable={true}
            render={() => <ProgressDisplay />}
          />
          <NumberField
            source="priority"
            label="Priority"
            sortable={true}
          />
          <NumberField
            source="retryCount"
            label="Retries"
            sortable={true}
          />
          <FunctionField
            source="errorMessage"
            label="Error"
            sortable={true}
            render={() => <ErrorDisplay />}
          />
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
          <FunctionField
            label="Actions"
            render={() => <ActionsDisplay />}
          />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
