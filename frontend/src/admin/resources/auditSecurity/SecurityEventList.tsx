import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  BooleanField,
  FunctionField,
  Filter,
  SelectInput,
  BooleanInput,
  useRecordContext,
} from 'react-admin';
import { Chip } from '@mui/material';
import { SecurityEvent } from './types';

/**
 * Security Event Filters
 */
const SecurityEventFilters = () => (
  <Filter>
    <SelectInput
      label="Event Type"
      source="eventType"
      choices={[
        { id: 'failed_login', name: 'Failed Login' },
        { id: 'unauthorized_access', name: 'Unauthorized Access' },
        { id: 'suspicious_activity', name: 'Suspicious Activity' },
        { id: 'account_lockout', name: 'Account Lockout' },
      ]}
      alwaysOn
    />
    <SelectInput
      label="Severity"
      source="severity"
      choices={[
        { id: 'low', name: 'Low' },
        { id: 'medium', name: 'Medium' },
        { id: 'high', name: 'High' },
        { id: 'critical', name: 'Critical' },
      ]}
      alwaysOn
    />
    <BooleanInput label="Show Resolved" source="resolved" defaultValue={false} />
  </Filter>
);

/**
 * Severity Badge
 */
const SeverityBadge: React.FC<{ severity: string }> = ({ severity }) => {
  const colorMap: Record<string, 'error' | 'warning' | 'info' | 'default'> = {
    critical: 'error',
    high: 'error',
    medium: 'warning',
    low: 'info',
  };

  return (
    <Chip
      label={severity.toUpperCase()}
      color={colorMap[severity] || 'default'}
      size="small"
    />
  );
};

/**
 * Security Event List Component
 */
export const SecurityEventList: React.FC = () => {
  return (
    <List
      filters={<SecurityEventFilters />}
      sort={{ field: 'createdAt', order: 'DESC' }}
      perPage={25}
      title="Security Events"
    >
      <Datagrid rowClick="show">
        <TextField source="id" label="ID" />
        <TextField source="eventType" label="Event Type" />
        <FunctionField
          label="Severity"
          render={(record: SecurityEvent) => (
            <SeverityBadge severity={record.severity} />
          )}
        />
        <TextField source="ipAddress" label="IP Address" />
        <BooleanField source="resolved" label="Resolved" />
        <DateField
          source="createdAt"
          label="Occurred At"
          showTime
          options={{
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
          }}
        />
      </Datagrid>
    </List>
  );
};
