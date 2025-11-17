/**
 * Scheduled Tasks List Component
 *
 * Features:
 * - List all scheduled tasks
 * - Filter by active status
 * - Test execute button
 * - Human-readable cron descriptions
 */

import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  BooleanField,
  FunctionField,
  SelectInput,
  EditButton,
  DeleteButton,
  useUpdate,
  useRefresh,
  useNotify,
  Button,
  CreateButton,
  TopToolbar,
} from 'react-admin';
import { Chip, Typography } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import cronstrue from 'cronstrue';
import { ScheduledTask } from './types';

const scheduledTasksFilters = [
  <SelectInput
    source="isActive"
    choices={[
      { id: true, name: 'Active' },
      { id: false, name: 'Inactive' },
    ]}
    key="isActive"
    label="Status"
  />,
];

const ListActions = () => (
  <TopToolbar>
    <CreateButton />
  </TopToolbar>
);

// Test execute button
const TestExecuteButton = ({ record }: { record?: ScheduledTask }) => {
  const [update, { isLoading }] = useUpdate();
  const refresh = useRefresh();
  const notify = useNotify();

  if (!record) return null;

  const handleTestExecute = async (e: React.MouseEvent) => {
    e.stopPropagation();

    if (!window.confirm(`Test execute scheduled task "${record.taskType}"?`)) {
      return;
    }

    try {
      await update(
        'scheduled-tasks',
        {
          id: record.id,
          data: { action: 'test_execute' },
          previousData: record,
        },
        {
          onSuccess: (data: any) => {
            notify(`Task queued with ID: ${data.queuedTaskId}`, { type: 'success' });
            refresh();
          },
          onError: (error: any) => {
            notify(`Error: ${error.message || 'Failed to execute task'}`, {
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
      label="Test Execute"
      onClick={handleTestExecute}
      disabled={isLoading}
      startIcon={<PlayArrowIcon />}
      size="small"
      color="primary"
    />
  );
};

// Cron expression field with human-readable description
const CronField = ({ record, label }: { record?: ScheduledTask; label?: string }) => {
  if (!record) return null;

  let description = '';
  try {
    description = cronstrue.toString(record.cronExpression);
  } catch (error) {
    description = 'Invalid cron expression';
  }

  return (
    <div>
      <Typography variant="body2" fontFamily="monospace">
        {record.cronExpression}
      </Typography>
      <Typography variant="caption" color="text.secondary">
        {description}
      </Typography>
    </div>
  );
};

// Active status chip
const ActiveField = ({ record, label }: { record?: ScheduledTask; label?: string }) => {
  if (!record) return null;

  return (
    <Chip
      label={record.isActive ? 'Active' : 'Inactive'}
      color={record.isActive ? 'success' : 'default'}
      size="small"
    />
  );
};

export const ScheduledTasksList = () => (
  <List
    filters={scheduledTasksFilters}
    sort={{ field: 'createdAt', order: 'DESC' }}
    actions={<ListActions />}
  >
    <Datagrid rowClick="show" bulkActionButtons={false}>
      <TextField source="id" label="ID" />
      <TextField source="taskType" label="Task Type" />
      <CronField label="Schedule" />
      <ActiveField label="Status" />
      <DateField source="nextRunAt" label="Next Run" showTime />
      <DateField source="lastRunAt" label="Last Run" showTime />
      <TextField source="runCount" label="Run Count" />
      <FunctionField
        label="Actions"
        render={(record: ScheduledTask) => (
          <div style={{ display: 'flex', gap: 8 }}>
            <TestExecuteButton record={record} />
            <EditButton />
            <DeleteButton />
          </div>
        )}
      />
    </Datagrid>
  </List>
);
