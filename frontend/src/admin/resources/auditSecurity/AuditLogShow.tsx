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
                {record.user.firstName && (
                  <Typography variant="body2">
                    {record.user.firstName} {record.user.lastName}
                  </Typography>
                )}
              </Box>
            );
          }}
        />
        <TextField source="actionType" label="Action Type" />
        <TextField source="resourceType" label="Resource Type" />
        <TextField source="resourceId" label="Resource ID" />
        <TextField source="ipAddress" label="IP Address" />
        <DateField source="createdAt" label="Timestamp" showTime />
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
