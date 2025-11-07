import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  FunctionField,
  Filter,
  TextInput,
  SelectInput,
  DateInput,
  useRecordContext,
} from 'react-admin';
import { Chip, Box } from '@mui/material';
import { AuditLog } from './types';

/**
 * Audit Log Filters
 */
const AuditLogFilters = () => (
  <Filter>
    <TextInput label="User ID" source="user_id" alwaysOn />
    <SelectInput
      label="Action Type"
      source="action_type"
      choices={[
        { id: 'create', name: 'Create' },
        { id: 'update', name: 'Update' },
        { id: 'delete', name: 'Delete' },
        { id: 'view', name: 'View' },
        { id: 'list', name: 'List' },
        { id: 'login', name: 'Login' },
        { id: 'logout', name: 'Logout' },
        { id: 'system', name: 'System' },
      ]}
      alwaysOn
    />
    <SelectInput
      label="Resource Type"
      source="resource_type"
      choices={[
        { id: 'user', name: 'User' },
        { id: 'podcast', name: 'Podcast' },
        { id: 'episode', name: 'Episode' },
        { id: 'caster', name: 'Caster' },
        { id: 'system', name: 'System' },
      ]}
      alwaysOn
    />
    <DateInput label="Date From" source="date_from" />
    <DateInput label="Date To" source="date_to" />
  </Filter>
);

/**
 * User Display Field
 */
const UserField: React.FC = () => {
  const record = useRecordContext<AuditLog>();

  if (!record || !record.user) {
    return <Chip label="System" size="small" color="default" />;
  }

  const fullName =
    record.user.first_name && record.user.last_name
      ? `${record.user.first_name} ${record.user.last_name}`
      : null;

  return (
    <Box>
      <div>{record.user.email}</div>
      {fullName && (
        <div style={{ fontSize: '0.875rem', color: 'text.secondary' }}>
          {fullName}
        </div>
      )}
    </Box>
  );
};

/**
 * Audit Log List Component
 */
export const AuditLogList: React.FC = () => {
  return (
    <List
      filters={<AuditLogFilters />}
      sort={{ field: 'created_at', order: 'DESC' }}
      perPage={25}
      title="Audit Logs"
    >
      <Datagrid rowClick="show" bulkActionButtons={false}>
        <TextField source="id" label="ID" />
        <FunctionField label="User" render={() => <UserField />} sortable={false} />
        <TextField source="action_type" label="Action" />
        <TextField source="resource_type" label="Resource" />
        <TextField source="resource_id" label="Resource ID" />
        <DateField
          source="created_at"
          label="Timestamp"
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
