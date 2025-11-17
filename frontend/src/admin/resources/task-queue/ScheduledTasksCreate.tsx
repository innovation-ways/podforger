/**
 * Scheduled Tasks Create Component
 */

import React from 'react';
import {
  Create,
  SimpleForm,
  TextInput,
  BooleanInput,
  required,
  useNotify,
  useRedirect,
} from 'react-admin';
import { Typography, Box } from '@mui/material';

const validateCron = (value: string) => {
  if (!value) {
    return 'Cron expression is required';
  }

  // Basic cron validation (5 or 6 fields)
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

export const ScheduledTasksCreate = () => {
  const notify = useNotify();
  const redirect = useRedirect();

  const transform = (data: any) => {
    // Parse JSON payload
    let payload = {};
    if (data.payload_json) {
      try {
        payload = JSON.parse(data.payload_json);
      } catch (error) {
        notify('Invalid JSON payload', { type: 'error' });
        throw new Error('Invalid JSON');
      }
    }

    return {
      taskType: data.taskType,
      cronExpression: data.cronExpression,
      payload: payload,
      isActive: data.isActive ?? true,
      description: data.description,
    };
  };

  return (
    <Create transform={transform}>
      <SimpleForm>
        <Typography variant="h6" gutterBottom>
          Create Scheduled Task
        </Typography>

        <TextInput
          source="taskType"
          label="Task Type"
          helperText="e.g., episode_generation, rss_fetch_single, rss_fetch_all, classify_articles"
          validate={[required()]}
          fullWidth
        />

        <TextInput
          source="cronExpression"
          label="Cron Expression"
          helperText='Examples: "0 */6 * * *" (every 6 hours), "0 0 * * *" (daily at midnight)'
          validate={[required(), validateCron]}
          fullWidth
        />

        <TextInput
          source="payload_json"
          label="Payload Template (JSON)"
          helperText="Task parameters as JSON (supports {date}, {timestamp} placeholders). Leave empty for empty object {}"
          validate={[validateJSON]}
          multiline
          rows={6}
          fullWidth
        />

        <TextInput
          source="description"
          label="Description"
          helperText="Optional human-readable description"
          multiline
          rows={2}
          fullWidth
        />

        <BooleanInput source="isActive" label="Active" defaultValue={true} />

        <Box sx={{ mt: 2, p: 2, bgcolor: 'info.light', borderRadius: 1 }}>
          <Typography variant="caption" color="info.contrastText">
            <strong>Note:</strong> The task will be automatically enqueued according
            to the cron schedule when active.
          </Typography>
        </Box>
      </SimpleForm>
    </Create>
  );
};
