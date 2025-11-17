/**
 * Scheduled Tasks Show Component
 */

import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  BooleanField,
  FunctionField,
} from 'react-admin';
import { Chip, Paper, Typography } from '@mui/material';
import cronstrue from 'cronstrue';
import { ScheduledTask } from './types';

export const ScheduledTasksShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" label="Schedule ID" />
      <TextField source="taskType" label="Task Type" />

      <FunctionField
        label="Cron Expression"
        render={(record: ScheduledTask) => {
          let description = '';
          try {
            description = cronstrue.toString(record.cronExpression);
          } catch (error) {
            description = 'Invalid cron expression';
          }

          return (
            <div>
              <Typography variant="body1" fontFamily="monospace">
                {record.cronExpression}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {description}
              </Typography>
            </div>
          );
        }}
      />

      <FunctionField
        label="Status"
        render={(record: ScheduledTask) => (
          <Chip
            label={record.isActive ? 'Active' : 'Inactive'}
            color={record.isActive ? 'success' : 'default'}
          />
        )}
      />

      <TextField source="description" label="Description" />

      <FunctionField
        label="Payload"
        render={(record: ScheduledTask) => (
          <Paper
            elevation={0}
            sx={{ p: 2, bgcolor: 'grey.100', overflow: 'auto', maxHeight: 300 }}
          >
            <pre>{JSON.stringify(record.payload, null, 2)}</pre>
          </Paper>
        )}
      />

      <DateField source="nextRunAt" label="Next Run" showTime />
      <DateField source="lastRunAt" label="Last Run" showTime />
      <TextField source="runCount" label="Total Runs" />
      <TextField source="lastTaskId" label="Last Task ID" />

      <DateField source="createdAt" label="Created" showTime />
    </SimpleShowLayout>
  </Show>
);
