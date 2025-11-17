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
    <TextInput label="User ID" source="userId" alwaysOn />
    <SelectInput
      label="Action Type"
      source="actionType"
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
      source="resourceType"
      choices={[
        { id: 'user', name: 'User' },
        { id: 'podcast', name: 'Podcast' },
        { id: 'episode', name: 'Episode' },
        { id: 'caster', name: 'Caster' },
        { id: 'system', name: 'System' },
      ]}
      alwaysOn
    />
    <DateInput label="Date From" source="dateFrom" />
    <DateInput label="Date To" source="dateTo" />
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
    record.user.firstName && record.user.lastName
      ? `${record.user.firstName} ${record.user.lastName}`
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
      sort={{ field: 'createdAt', order: 'DESC' }}
      perPage={25}
      title="Audit Logs"
    >
      <Datagrid rowClick="show" bulkActionButtons={false}>
        <TextField source="id" label="ID" />
        <FunctionField label="User" render={() => <UserField />} sortable={false} />
        <TextField source="actionType" label="Action" />
        <TextField source="resourceType" label="Resource" />
        <TextField source="resourceId" label="Resource ID" />
        <DateField
          source="createdAt"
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
