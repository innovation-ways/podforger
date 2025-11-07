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
      <TextField source="task_type" label="Task Type" />

      <FunctionField
        label="Cron Expression"
        render={(record: ScheduledTask) => {
          let description = '';
          try {
            description = cronstrue.toString(record.cron_expression);
          } catch (error) {
            description = 'Invalid cron expression';
          }

          return (
            <div>
              <Typography variant="body1" fontFamily="monospace">
                {record.cron_expression}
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
            label={record.is_active ? 'Active' : 'Inactive'}
            color={record.is_active ? 'success' : 'default'}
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

      <DateField source="next_run_at" label="Next Run" showTime />
      <DateField source="last_run_at" label="Last Run" showTime />
      <TextField source="run_count" label="Total Runs" />
      <TextField source="last_task_id" label="Last Task ID" />

      <DateField source="created_date" label="Created" showTime />
      <DateField source="updated_date" label="Updated" showTime />
    </SimpleShowLayout>
  </Show>
);
