/**
 * Task Queue Show Component
 *
 * Features:
 * - Real-time polling for task progress
 * - JSON payload and result display
 * - Error message display for failed tasks
 */

import React, { useEffect } from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  FunctionField,
  useRefresh,
  useShowContext,
} from 'react-admin';
import { Chip, LinearProgress, Box, Typography, Paper } from '@mui/material';
import { TaskQueue, TASK_STATUS_COLORS } from './types';

// Auto-refresh component for polling
const AutoRefresh = () => {
  const refresh = useRefresh();
  const { record } = useShowContext<TaskQueue>();

  useEffect(() => {
    // Poll every 5 seconds for running tasks
    if (record?.status === 'running' || record?.status === 'pending') {
      const interval = setInterval(() => {
        refresh();
      }, 5000);

      return () => clearInterval(interval);
    }
  }, [record?.status, refresh]);

  return null;
};

export const TaskQueueShow = () => (
  <Show>
    <AutoRefresh />
    <SimpleShowLayout>
      <TextField source="id" label="Task ID" />
      <TextField source="taskType" label="Task Type" />

      <FunctionField
        label="Status"
        render={(record: TaskQueue) => (
          <Chip
            label={record.status}
            color={TASK_STATUS_COLORS[record.status] as any}
          />
        )}
      />

      <FunctionField
        label="Progress"
        render={(record: TaskQueue) =>
          record.status === 'running' ? (
            <Box sx={{ width: '100%', maxWidth: 300 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                <Typography variant="body1" sx={{ mr: 2 }}>
                  {record.progressPercent}%
                </Typography>
              </Box>
              <LinearProgress
                variant="determinate"
                value={record.progressPercent}
                sx={{ height: 10, borderRadius: 1 }}
              />
            </Box>
          ) : (
            '-'
          )
        }
      />

      <TextField source="priority" label="Priority" />
      <TextField source="retry_count" label="Retry Count" />
      <TextField source="max_retries" label="Max Retries" />

      <FunctionField
        label="Task Payload"
        render={(record: TaskQueue) => (
          <Paper
            elevation={0}
            sx={{ p: 2, bgcolor: 'grey.100', overflow: 'auto', maxHeight: 300 }}
          >
            <pre>{JSON.stringify(record.taskPayload, null, 2)}</pre>
          </Paper>
        )}
      />

      <FunctionField
        label="Result"
        render={(record: TaskQueue) =>
          record.result ? (
            <Paper
              elevation={0}
              sx={{ p: 2, bgcolor: 'grey.100', overflow: 'auto', maxHeight: 300 }}
            >
              <pre>{JSON.stringify(record.result, null, 2)}</pre>
            </Paper>
          ) : (
            <Typography variant="body2" color="text.secondary">
              No result yet
            </Typography>
          )
        }
      />

      <FunctionField
        label="Error Message"
        render={(record: TaskQueue) =>
          record.errorMessage ? (
            <Paper
              elevation={0}
              sx={{ p: 2, bgcolor: 'error.light', color: 'error.contrastText' }}
            >
              <Typography variant="body1">{record.errorMessage}</Typography>
            </Paper>
          ) : (
            <Typography variant="body2" color="text.secondary">
              No errors
            </Typography>
          )
        }
      />

      <DateField source="created_date" label="Created" showTime />
      <DateField source="scheduled_for" label="Scheduled For" showTime />
      <DateField source="started_at" label="Started At" showTime />
      <DateField source="completed_at" label="Completed At" showTime />
    </SimpleShowLayout>
  </Show>
);
