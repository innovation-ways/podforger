import { List, Datagrid, TextField, ChipField, DateField, NumberField, BooleanField, EditButton, DeleteButton, BulkDeleteButton, BulkUpdateButton, SearchInput, SelectInput, FunctionField, useDataProvider, useRefresh, useNotify } from 'react-admin';
import { Chip, Dialog, DialogTitle, DialogContent, DialogContentText, DialogActions, Button } from '@mui/material';
import { useState } from 'react';
import { components } from '@/src/types/api/users.generated';

type AdminUserSummary = components['schemas']['AdminUserSummary'];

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
const StatusField = ({ record }: { record: AdminUserSummary }) => {
  const dataProvider = useDataProvider();
  const refresh = useRefresh();
  const notify = useNotify();
  const [open, setOpen] = useState(false);
  const [pendingStatus, setPendingStatus] = useState<string | null>(null);

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation(); // Prevent row click
    const newStatus = record.status === 'active' ? 'inactive' : 'active';
    setPendingStatus(newStatus);
    setOpen(true);
  };

  const handleConfirm = async () => {
    setOpen(false);
    if (!pendingStatus) return;

    try {
      await dataProvider.update('users', {
        id: record.id,
        data: { status: pendingStatus },
        previousData: record,
      });

      notify(`User ${pendingStatus === 'active' ? 'activated' : 'deactivated'}`, { type: 'success' });
      refresh();
    } catch (error) {
      notify('Error updating user status', { type: 'error' });
    } finally {
      setPendingStatus(null);
    }
  };

  const handleCancel = () => {
    setOpen(false);
    setPendingStatus(null);
  };

  return (
    <>
      <Chip
        label={record.status}
        color={record.status === 'active' ? 'success' : 'default'}
        onClick={handleClick}
        sx={{ cursor: 'pointer' }}
      />
      <Dialog open={open} onClose={handleCancel}>
        <DialogTitle>Change User Status</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to {pendingStatus === 'active' ? 'activate' : 'deactivate'} this user?
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCancel}>No</Button>
          <Button onClick={handleConfirm} color="primary" autoFocus>
            Yes
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

// Clickable role chip component
const RoleField = ({ record }: { record: AdminUserSummary }) => {
  const dataProvider = useDataProvider();
  const refresh = useRefresh();
  const notify = useNotify();
  const [open, setOpen] = useState(false);
  const [pendingRole, setPendingRole] = useState<string | null>(null);

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation(); // Prevent row click
    const newRole = record.role === 'user' ? 'admin' : 'user';
    setPendingRole(newRole);
    setOpen(true);
  };

  const handleConfirm = async () => {
    setOpen(false);
    if (!pendingRole) return;

    try {
      await dataProvider.update('users', {
        id: record.id,
        data: { role: pendingRole },
        previousData: record,
      });

      notify(`User role changed to ${pendingRole}`, { type: 'success' });
      refresh();
    } catch (error) {
      notify('Error updating user role', { type: 'error' });
    } finally {
      setPendingRole(null);
    }
  };

  const handleCancel = () => {
    setOpen(false);
    setPendingRole(null);
  };

  return (
    <>
      <Chip
        label={record.role}
        color={record.role === 'admin' ? 'primary' : 'default'}
        onClick={handleClick}
        sx={{ cursor: 'pointer' }}
      />
      <Dialog open={open} onClose={handleCancel}>
        <DialogTitle>Change User Role</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to change this user's role from "{record.role}" to "{pendingRole}"?
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCancel}>No</Button>
          <Button onClick={handleConfirm} color="primary" autoFocus>
            Yes
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export const UserList = () => (
  <List filters={userFilters} sort={{ field: 'createdAt', order: 'DESC' }}>
    <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
      <TextField source="email" />
      <TextField source="name" />
      <FunctionField label="Role" render={(record: AdminUserSummary) => <RoleField record={record} />} />
      <FunctionField label="Status" render={(record: AdminUserSummary) => <StatusField record={record} />} />
      <BooleanField source="isVerified" label="Verified" />
      <NumberField source="podcastCount" label="Podcasts" />
      <DateField source="createdAt" label="Created" />
      <DateField source="lastLoginAt" label="Last Login" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
