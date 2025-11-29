/**
 * Scheduled Tasks Create Component
 *
 * Features:
 * - Create new scheduled tasks
 * - Task type selection with validation
 * - Cron expression with validation
 * - JSON payload template
 * - Active status toggle
 */

import React from 'react';
import {
  Create,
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

  // Basic cron validation (5 or 6 fields)
  const parts = value.trim().split(/\s+/);
  if (parts.length < 5 || parts.length > 6) {
    return 'Invalid cron expression format (should be 5 or 6 parts)';
  }

  return undefined;
};

const validateJSON = (value: string) => {
  if (!value || value.trim() === '') return undefined;

  try {
    JSON.parse(value);
    return undefined;
  } catch {
    return 'Invalid JSON format';
  }
};

export const ScheduledTasksCreate = () => {
  const notify = useNotify();

  const transform = (data: Record<string, unknown>) => {
    // Parse JSON payload if it's a non-empty string
    let payload = {};
    if (typeof data.payload === 'string') {
      const payloadStr = (data.payload as string).trim();
      if (payloadStr !== '') {
        try {
          payload = JSON.parse(payloadStr);
        } catch {
          notify('Invalid JSON payload', { type: 'error' });
          throw new Error('Invalid JSON');
        }
      }
    } else if (typeof data.payload === 'object' && data.payload !== null) {
      payload = data.payload;
    }

    // Return the data with proper field names (camelCase - dataProvider will convert to snake_case)
    return {
      taskType: data.taskType,
      cronExpression: data.cronExpression,
      payload: payload,
      isActive: data.isActive ?? true,
      description: data.description || null,
    };
  };

  return (
    <Create transform={transform} redirect="list">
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
          source="payload"
          label="Payload Template (JSON)"
          helperText="Task parameters as JSON (supports {date}, {timestamp} placeholders). Leave empty for {}"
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

        <Box sx={{ mt: 2, p: 2, bgcolor: 'action.hover', borderRadius: 1 }}>
          <Typography variant="caption" color="text.secondary">
            <strong>Note:</strong> The task will be automatically enqueued according
            to the cron schedule when active.
          </Typography>
        </Box>
      </SimpleForm>
    </Create>
  );
};
