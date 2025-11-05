import { List, Datagrid, TextField, ChipField, DateField, NumberField, EditButton, DeleteButton, BulkDeleteButton, BulkUpdateButton, SearchInput, SelectInput, FunctionField, useUpdate, useRefresh, useNotify } from 'react-admin';
import { Chip } from '@mui/material';

const userFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="role" choices={[
    { id: 'user', name: 'User' },
    { id: 'admin', name: 'Admin' },
  ]} key="role" />,
  <SelectInput source="status" choices={[
    { id: 'active', name: 'Active' },
    { id: 'inactive', name: 'Inactive' },
    { id: 'email_unverified', name: 'Email Unverified' },
  ]} key="status" />,
];

const UserBulkActionButtons = () => (
  <>
    <BulkUpdateButton data={{ status: 'active' }} label="Activate" />
    <BulkUpdateButton data={{ status: 'inactive' }} label="Deactivate" />
    <BulkDeleteButton />
  </>
);

// Clickable status chip component
const StatusField = ({ record }: any) => {
  const [update] = useUpdate();
  const refresh = useRefresh();
  const notify = useNotify();

  const handleClick = async (e: React.MouseEvent) => {
    e.stopPropagation(); // Prevent row click
    const newStatus = record.status === 'active' ? 'inactive' : 'active';
    try {
      await update(
        'users',
        { id: record.id, data: { status: newStatus }, previousData: record },
        {
          onSuccess: () => {
            notify(`User ${newStatus === 'active' ? 'activated' : 'deactivated'}`, { type: 'success' });
            refresh();
          },
          onError: () => {
            notify('Error updating user status', { type: 'error' });
          },
        }
      );
    } catch (error) {
      notify('Error updating user status', { type: 'error' });
    }
  };

  return (
    <Chip
      label={record.status}
      color={record.status === 'active' ? 'success' : 'default'}
      onClick={handleClick}
      sx={{ cursor: 'pointer' }}
    />
  );
};

// Clickable role chip component
const RoleField = ({ record }: any) => {
  const [update] = useUpdate();
  const refresh = useRefresh();
  const notify = useNotify();

  const handleClick = async (e: React.MouseEvent) => {
    e.stopPropagation(); // Prevent row click
    const newRole = record.role === 'user' ? 'admin' : 'user';
    try {
      await update(
        'users',
        { id: record.id, data: { role: newRole }, previousData: record },
        {
          onSuccess: () => {
            notify(`User role changed to ${newRole}`, { type: 'success' });
            refresh();
          },
          onError: () => {
            notify('Error updating user role', { type: 'error' });
          },
        }
      );
    } catch (error) {
      notify('Error updating user role', { type: 'error' });
    }
  };

  return (
    <Chip
      label={record.role}
      color={record.role === 'admin' ? 'primary' : 'default'}
      onClick={handleClick}
      sx={{ cursor: 'pointer' }}
    />
  );
};

export const UserList = () => (
  <List filters={userFilters} sort={{ field: 'created_at', order: 'DESC' }}>
    <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
      <TextField source="email" />
      <TextField source="name" />
      <FunctionField label="Role" render={(record: any) => <RoleField record={record} />} />
      <FunctionField label="Status" render={(record: any) => <StatusField record={record} />} />
      <NumberField source="podcast_count" label="Podcasts" />
      <DateField source="created_at" />
      <DateField source="last_login_at" label="Last Login" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
