/**
 * Task Queue List Component
 *
 * Features:
 * - Real-time polling every 5 seconds
 * - Progress bars for running tasks
 * - Filter by status and task type
 * - Cancel and retry actions
 */

import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  FunctionField,
  SelectInput,
  useUpdate,
  useRefresh,
  useNotify,
  Button,
  useListContext,
} from 'react-admin';
import { Chip, LinearProgress, Box, Typography } from '@mui/material';
import CancelIcon from '@mui/icons-material/Cancel';
import ReplayIcon from '@mui/icons-material/Replay';
import { TaskQueue, TaskStatus, TASK_STATUS_COLORS, TASK_TYPES } from './types';

const taskQueueFilters = [
  <SelectInput
    source="status"
    choices={[
      { id: 'pending', name: 'Pending' },
      { id: 'running', name: 'Running' },
      { id: 'completed', name: 'Completed' },
      { id: 'failed', name: 'Failed' },
      { id: 'cancelled', name: 'Cancelled' },
    ]}
    key="status"
    label="Status"
  />,
  <SelectInput
    source="taskType"
    choices={TASK_TYPES.map((type) => ({ id: type, name: type }))}
    key="taskType"
    label="Task Type"
  />,
];

// Status badge component
const StatusField = ({ record, label }: { record?: TaskQueue; label?: string }) => {
  if (!record) return null;

  return (
    <Chip
      label={record.status}
      color={TASK_STATUS_COLORS[record.status] as any}
      size="small"
    />
  );
};

// Progress bar component
const ProgressField = ({ record, label }: { record?: TaskQueue; label?: string }) => {
  if (!record || record.status !== 'running') return null;

  return (
    <Box sx={{ width: '100%', minWidth: 100 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 0.5 }}>
        <Typography variant="body2" color="text.secondary">
          {record.progressPercent}%
        </Typography>
      </Box>
      <LinearProgress
        variant="determinate"
        value={record.progressPercent}
        sx={{ height: 8, borderRadius: 1 }}
      />
    </Box>
  );
};

// Cancel button component
const CancelTaskButton = ({ record }: { record?: TaskQueue }) => {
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
          onError: (error: any) => {
            notify(`Error: ${error.message || 'Failed to cancel task'}`, {
              type: 'error',
            });
          },
        }
      );
    } catch (error: any) {
      notify(`Error: ${error.message}`, { type: 'error' });
    }
  };

  return (
    <Button
      label="Cancel"
      onClick={handleCancel}
      disabled={isLoading}
      startIcon={<CancelIcon />}
      size="small"
    />
  );
};

// Retry button component
const RetryTaskButton = ({ record }: { record?: TaskQueue }) => {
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
          onError: (error: any) => {
            notify(`Error: ${error.message || 'Failed to retry task'}`, {
              type: 'error',
            });
          },
        }
      );
    } catch (error: any) {
      notify(`Error: ${error.message}`, { type: 'error' });
    }
  };

  return (
    <Button
      label="Retry"
      onClick={handleRetry}
      disabled={isLoading}
      startIcon={<ReplayIcon />}
      size="small"
      color="primary"
    />
  );
};

// Auto-refresh component for polling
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

export const TaskQueueList = () => (
  <List filters={taskQueueFilters} sort={{ field: 'createdDate', order: 'DESC' }}>
    <AutoRefresh />
    <Datagrid rowClick="show" bulkActionButtons={false}>
      <TextField source="id" label="ID" />
      <TextField source="taskType" label="Task Type" />
      <StatusField label="Status" />
      <ProgressField label="Progress" />
      <FunctionField
        label="Error"
        render={(record: TaskQueue) =>
          record.errorMessage ? (
            <Typography variant="body2" color="error" noWrap sx={{ maxWidth: 200 }}>
              {record.errorMessage}
            </Typography>
          ) : (
            '-'
          )
        }
      />
      <DateField source="createdDate" label="Created" showTime />
      <DateField source="startedAt" label="Started" showTime />
      <DateField source="completedAt" label="Completed" showTime />
      <FunctionField
        label="Actions"
        render={(record: TaskQueue) => (
          <Box sx={{ display: 'flex', gap: 1 }}>
            <CancelTaskButton record={record} />
            <RetryTaskButton record={record} />
          </Box>
        )}
      />
    </Datagrid>
  </List>
);
