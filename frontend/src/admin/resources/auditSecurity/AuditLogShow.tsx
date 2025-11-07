import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  FunctionField,
  useRecordContext,
} from 'react-admin';
import { Card, CardContent, Typography, Grid, Box, Chip } from '@mui/material';
import { AuditLog } from './types';

/**
 * Audit Log Show Component
 */
export const AuditLogShow: React.FC = () => {
  return (
    <Show title="Audit Log Details">
      <SimpleShowLayout>
        <TextField source="id" label="ID" />
        <FunctionField
          label="User"
          render={(record: AuditLog) => {
            if (!record.user) return <Chip label="System" />;
            return (
              <Box>
                <Typography>{record.user.email}</Typography>
                {record.user.first_name && (
                  <Typography variant="body2">
                    {record.user.first_name} {record.user.last_name}
                  </Typography>
                )}
              </Box>
            );
          }}
        />
        <TextField source="action_type" label="Action Type" />
        <TextField source="resource_type" label="Resource Type" />
        <TextField source="resource_id" label="Resource ID" />
        <TextField source="ip_address" label="IP Address" />
        <DateField source="created_at" label="Timestamp" showTime />
        <FunctionField
          label="Details"
          render={(record: AuditLog) => (
            <Box
              sx={{
                p: 2,
                backgroundColor: 'grey.100',
                borderRadius: 1,
                fontFamily: 'monospace',
                fontSize: '0.875rem',
                overflowX: 'auto',
              }}
            >
              <pre style={{ margin: 0 }}>
                {JSON.stringify(record.details, null, 2)}
              </pre>
            </Box>
          )}
        />
      </SimpleShowLayout>
    </Show>
  );
};
