/**
 * Scheduled Tasks Edit Component
 */

import React from 'react';
import {
  Edit,
  SimpleForm,
  TextInput,
  BooleanInput,
  required,
  useNotify,
} from 'react-admin';
import { Typography, Box } from '@mui/material';

const validateCron = (value: string) => {
  if (!value) {
    return 'Cron expression is required';
  }

  const parts = value.trim().split(/\s+/);
  if (parts.length < 5 || parts.length > 6) {
    return 'Invalid cron expression format';
  }

  return undefined;
};

const validateJSON = (value: string) => {
  if (!value) return undefined;

  try {
    JSON.parse(value);
    return undefined;
  } catch (error) {
    return 'Invalid JSON format';
  }
};

export const ScheduledTasksEdit = () => {
  const notify = useNotify();

  const transform = (data: any) => {
    // Parse JSON payload if it's a string
    let payload = data.payload;
    if (typeof data.payload_json === 'string') {
      try {
        payload = JSON.parse(data.payload_json);
      } catch (error) {
        notify('Invalid JSON payload', { type: 'error' });
        throw new Error('Invalid JSON');
      }
    }

    return {
      task_type: data.task_type,
      cron_expression: data.cron_expression,
      payload,
      is_active: data.is_active,
      description: data.description,
    };
  };

  return (
    <Edit transform={transform}>
      <SimpleForm>
        <Typography variant="h6" gutterBottom>
          Edit Scheduled Task
        </Typography>

        <TextInput source="id" label="ID" disabled fullWidth />

        <TextInput
          source="task_type"
          label="Task Type"
          validate={[required()]}
          fullWidth
        />

        <TextInput
          source="cron_expression"
          label="Cron Expression"
          helperText='Examples: "0 */6 * * *" (every 6 hours), "0 0 * * *" (daily)'
          validate={[required(), validateCron]}
          fullWidth
        />

        <TextInput
          source="payload_json"
          label="Payload (JSON)"
          helperText="Task parameters as JSON"
          format={(value: any) => JSON.stringify(value, null, 2)}
          parse={(value: string) => value}
          validate={[validateJSON]}
          multiline
          rows={6}
          fullWidth
        />

        <TextInput
          source="description"
          label="Description"
          multiline
          rows={2}
          fullWidth
        />

        <BooleanInput source="is_active" label="Active" />

        <Box sx={{ mt: 2, p: 2, bgcolor: 'warning.light', borderRadius: 1 }}>
          <Typography variant="caption" color="warning.contrastText">
            <strong>Note:</strong> Deactivating this task will prevent it from
            running automatically. You can still test execute it manually.
          </Typography>
        </Box>
      </SimpleForm>
    </Edit>
  );
};
