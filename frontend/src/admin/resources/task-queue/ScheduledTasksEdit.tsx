/**
 * Scheduled Tasks Edit Component
 *
 * Features:
 * - Edit cron expression with validation
 * - Edit payload template as JSON
 * - Toggle active status
 * - Edit description
 */

import React from 'react';
import {
  Edit,
  SimpleForm,
  TextInput,
  BooleanInput,
  required,
  useNotify,
  useRecordContext,
} from 'react-admin';
import { Typography, Box } from '@mui/material';

const validateCron = (value: string) => {
  if (!value) {
    return 'Cron expression is required';
  }

  const parts = value.trim().split(/\s+/);
  if (parts.length < 5 || parts.length > 6) {
    return 'Invalid cron expression format (should be 5 or 6 parts)';
  }

  return undefined;
};

const validateJSON = (value: unknown) => {
  // Handle null and undefined explicitly
  if (value === null || value === undefined) return undefined;
  // If value is an object (already parsed JSON), it's valid
  if (typeof value === 'object') return undefined;
  // If value is not a string, it's valid (will default to {})
  if (typeof value !== 'string') return undefined;
  // If value is an empty string, it's valid
  if (value.trim() === '') return undefined;

  try {
    JSON.parse(value);
    return undefined;
  } catch {
    return 'Invalid JSON format';
  }
};

/**
 * Custom payload input that handles JSON conversion
 */
const PayloadInput = () => {
  const record = useRecordContext();

  // Format payload object to JSON string for display
  const formatPayload = (value: unknown): string => {
    if (!value || (typeof value === 'object' && Object.keys(value as object).length === 0)) {
      return '';
    }
    if (typeof value === 'string') {
      return value;
    }
    try {
      return JSON.stringify(value, null, 2);
    } catch {
      return '';
    }
  };

  // Parse JSON string back to object
  const parsePayload = (value: string): string => {
    // Keep as string - the transform will handle parsing
    return value;
  };

  return (
    <TextInput
      source="payload"
      label="Payload Template (JSON)"
      helperText="Task parameters as JSON (supports {date}, {timestamp} placeholders). Leave empty for {}"
      format={formatPayload}
      parse={parsePayload}
      validate={[validateJSON]}
      multiline
      rows={6}
      fullWidth
      defaultValue={record?.payload || {}}
    />
  );
};

export const ScheduledTasksEdit = () => {
  const notify = useNotify();

  const transform = (data: Record<string, unknown>) => {
    // Parse JSON payload if it's a string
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
      isActive: data.isActive,
      description: data.description || null,
    };
  };

  return (
    <Edit transform={transform} mutationMode="pessimistic">
      <SimpleForm>
        <Typography variant="h6" gutterBottom>
          Edit Scheduled Task
        </Typography>

        <TextInput source="id" label="ID" disabled fullWidth />

        <TextInput
          source="taskType"
          label="Task Type"
          disabled
          fullWidth
          helperText="Task type cannot be changed after creation"
        />

        <TextInput
          source="cronExpression"
          label="Cron Expression"
          helperText='Examples: "0 */6 * * *" (every 6 hours), "0 0 * * *" (daily at midnight)'
          validate={[required(), validateCron]}
          fullWidth
        />

        <PayloadInput />

        <TextInput
          source="description"
          label="Description"
          helperText="Optional human-readable description"
          multiline
          rows={2}
          fullWidth
        />

        <BooleanInput
          source="isActive"
          label="Active"
          helperText="Toggle to enable or disable this scheduled task"
        />

        <Box sx={{ mt: 2, p: 2, bgcolor: 'action.hover', borderRadius: 1 }}>
          <Typography variant="caption" color="text.secondary">
            <strong>Note:</strong> Task Type cannot be changed after creation.
            Changes take effect immediately when saved.
          </Typography>
        </Box>
      </SimpleForm>
    </Edit>
  );
};
