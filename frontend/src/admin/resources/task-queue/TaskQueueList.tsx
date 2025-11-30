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

import React, { useEffect, useState } from 'react';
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
  useUpdate,
  useRefresh,
  useNotify,
  useListContext,
  useRecordContext,
} from 'react-admin';
import {
  Chip,
  LinearProgress,
  Box,
  Typography,
  Tooltip,
  IconButton,
  Paper,
  Collapse,
  Button,
  Grid,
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
import FilterListIcon from '@mui/icons-material/FilterList';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ExpandLessIcon from '@mui/icons-material/ExpandLess';
import ClearAllIcon from '@mui/icons-material/ClearAll';
import { TaskQueue, TaskStatus, TASK_TYPES } from './types';

/**
 * Comprehensive filters for task queue list
 * All columns can be filtered
 */
const TaskQueueFilters = [
  <TextInput
    key="id"
    source="id"
    label="Task ID"
    resettable
    size="small"
    sx={{ minWidth: 120 }}
  />,
  <SelectInput
    key="taskType"
    source="taskType"
    label="Task Type"
    choices={TASK_TYPES.map((type) => ({
      id: type,
      name: type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
    }))}
    size="small"
    sx={{ minWidth: 160 }}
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
    size="small"
    sx={{ minWidth: 140 }}
  />,
  <SelectInput
    key="progressPercent"
    source="progressPercent"
    label="Progress"
    choices={[
      { id: '0', name: '0%' },
      { id: '25', name: '25%+' },
      { id: '50', name: '50%+' },
      { id: '75', name: '75%+' },
      { id: '100', name: '100%' },
    ]}
    size="small"
    sx={{ minWidth: 120 }}
  />,
  <DateInput
    key="createdDate_gte"
    source="createdDate_gte"
    label="Created After"
    size="small"
    sx={{ minWidth: 140 }}
  />,
  <DateInput
    key="createdDate_lte"
    source="createdDate_lte"
    label="Created Before"
    size="small"
    sx={{ minWidth: 140 }}
  />,
  <SelectInput
    key="retryCount"
    source="retryCount"
    label="Retried"
    choices={[
      { id: '0', name: 'Never (0)' },
      { id: '1', name: '1+ times' },
      { id: '2', name: '2+ times' },
      { id: '3', name: '3+ times' },
    ]}
    size="small"
    sx={{ minWidth: 130 }}
  />,
  <SelectInput
    key="hasError"
    source="hasError"
    label="Has Error"
    choices={[
      { id: 'true', name: 'Yes' },
      { id: 'false', name: 'No' },
    ]}
    size="small"
    sx={{ minWidth: 120 }}
  />,
];

/**
 * Collapsible Filter Panel Component
 * Elegant, organized filter UI that can be expanded/collapsed
 */
const FilterPanel: React.FC = () => {
  const [expanded, setExpanded] = useState(false);
  const { filterValues, setFilters, displayedFilters } = useListContext();
  const theme = useTheme();

  const hasActiveFilters = Object.keys(filterValues).length > 0;
  const activeFilterCount = Object.keys(filterValues).length;

  const clearAllFilters = () => {
    setFilters({}, []);
  };

  return (
    <Paper
      elevation={0}
      sx={{
        mb: 2,
        border: `1px solid ${alpha(theme.palette.divider, 0.12)}`,
        borderRadius: 2,
        overflow: 'hidden',
        backgroundColor: alpha(theme.palette.background.paper, 0.6),
        backdropFilter: 'blur(8px)',
      }}
    >
      {/* Filter Header */}
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          px: 2,
          py: 1.5,
          borderBottom: expanded ? `1px solid ${alpha(theme.palette.divider, 0.08)}` : 'none',
          cursor: 'pointer',
          transition: 'background-color 0.2s ease',
          '&:hover': {
            backgroundColor: alpha(theme.palette.action.hover, 0.04),
          },
        }}
        onClick={() => setExpanded(!expanded)}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <FilterListIcon
            sx={{
              color: hasActiveFilters ? 'primary.main' : 'text.secondary',
              fontSize: 20,
            }}
          />
          <Typography
            variant="subtitle2"
            sx={{
              fontWeight: 600,
              color: hasActiveFilters ? 'primary.main' : 'text.primary',
              letterSpacing: '0.02em',
            }}
          >
            Filters
          </Typography>
          {hasActiveFilters && (
            <Chip
              label={activeFilterCount}
              size="small"
              color="primary"
              sx={{
                height: 20,
                fontSize: '0.7rem',
                fontWeight: 600,
                '& .MuiChip-label': { px: 1 },
              }}
            />
          )}
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          {hasActiveFilters && (
            <Button
              size="small"
              startIcon={<ClearAllIcon sx={{ fontSize: 16 }} />}
              onClick={(e) => {
                e.stopPropagation();
                clearAllFilters();
              }}
              sx={{
                textTransform: 'none',
                fontSize: '0.75rem',
                color: 'text.secondary',
                '&:hover': {
                  color: 'error.main',
                  backgroundColor: alpha(theme.palette.error.main, 0.08),
                },
              }}
            >
              Clear all
            </Button>
          )}
          <IconButton size="small" sx={{ color: 'text.secondary' }}>
            {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </IconButton>
        </Box>
      </Box>

      {/* Filter Content */}
      <Collapse in={expanded}>
        <Box
          sx={{
            px: 2,
            py: 2,
            backgroundColor: alpha(theme.palette.background.default, 0.4),
          }}
        >
          <Grid container spacing={2}>
            {/* Row 1: Primary filters */}
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <TextInput
                source="id"
                label="Task ID"
                resettable
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <SelectInput
                source="taskType"
                label="Task Type"
                choices={TASK_TYPES.map((type) => ({
                  id: type,
                  name: type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
                }))}
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <SelectInput
                source="status"
                label="Status"
                choices={[
                  { id: 'pending', name: 'Pending' },
                  { id: 'running', name: 'Running' },
                  { id: 'completed', name: 'Completed' },
                  { id: 'failed', name: 'Failed' },
                  { id: 'cancelled', name: 'Cancelled' },
                ]}
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <SelectInput
                source="retryCount_gte"
                label="Min Retries"
                choices={[
                  { id: '0', name: 'Any' },
                  { id: '1', name: '1+' },
                  { id: '2', name: '2+' },
                  { id: '3', name: '3+' },
                ]}
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <SelectInput
                source="hasError"
                label="Has Error"
                choices={[
                  { id: 'true', name: 'Yes' },
                  { id: 'false', name: 'No' },
                ]}
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>

            {/* Row 2: Date filters */}
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <DateInput
                source="createdDate_gte"
                label="Created After"
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <DateInput
                source="createdDate_lte"
                label="Created Before"
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <DateInput
                source="startedAt_gte"
                label="Started After"
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <DateInput
                source="completedAt_gte"
                label="Completed After"
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3, lg: 2 }}>
              <TextInput
                source="errorMessage"
                label="Error Contains"
                resettable
                size="small"
                fullWidth
                helperText={false}
              />
            </Grid>
          </Grid>
        </Box>
      </Collapse>
    </Paper>
  );
};

/**
 * Actions toolbar for list view
 */
const TaskQueueListActions = () => (
  <TopToolbar>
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
 * Auto-refresh component for polling
 */
const AutoRefresh = () => {
  const refresh = useRefresh();

  useEffect(() => {
    const interval = setInterval(() => {
      refresh();
    }, 5000);

    return () => clearInterval(interval);
  }, [refresh]);

  return null;
};

/**
 * Scrollable table container with proper overflow handling
 */
const ScrollableTableContainer: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const theme = useTheme();

  return (
    <Paper
      elevation={0}
      sx={{
        border: `1px solid ${alpha(theme.palette.divider, 0.12)}`,
        borderRadius: 2,
        overflow: 'hidden',
      }}
    >
      <Box
        sx={{
          width: '100%',
          maxHeight: 'calc(100vh - 340px)',
          minHeight: 400,
          overflow: 'auto',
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
    </Paper>
  );
};

/**
 * Main task queue list component
 * Column order: ID, Task Type, Status, Progress, Created, Started, Completed, Retried, Error, Actions
 */
export const TaskQueueList: React.FC = () => {
  return (
    <List
      actions={<TaskQueueListActions />}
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
      <AutoRefresh />
      <FilterPanel />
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
