import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  NumberField,
  BooleanField,
  EditButton,
  BulkDeleteButton,
  BulkUpdateButton,
  TextInput,
  SelectInput,
  FunctionField,
  useDataProvider,
  useRefresh,
  useNotify,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BooleanInput,
} from 'react-admin';
import {
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogContentText,
  DialogActions,
  Button,
  Box,
} from '@mui/material';
import { useState } from 'react';
import { components } from '@/src/types/api/users.generated';

type AdminUserSummary = components['schemas']['AdminUserSummary'];

/**
 * Hook to fix horizontal overflow on parent containers
 * This ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    // Apply overflow fixes to parent containers
    const layoutContent = document.querySelector('.RaLayout-content') as HTMLElement;
    const mainContent = document.querySelector('.RaLayout-contentWithSidebar') as HTMLElement;
    const listMain = document.querySelector('.RaList-main') as HTMLElement;
    const paper = listMain?.querySelector('.MuiPaper-root') as HTMLElement;

    if (layoutContent) {
      layoutContent.style.maxWidth = '100%';
      layoutContent.style.overflowX = 'hidden';
    }
    if (mainContent) {
      mainContent.style.maxWidth = '100vw';
      mainContent.style.overflowX = 'hidden';
    }
    // Constrain the list main container to enable table scrolling
    if (listMain) {
      listMain.style.maxWidth = '100%';
      listMain.style.overflowX = 'auto';
    }
    if (paper) {
      paper.style.maxWidth = '100%';
    }

    // Cleanup on unmount
    return () => {
      if (layoutContent) {
        layoutContent.style.maxWidth = '';
        layoutContent.style.overflowX = '';
      }
      if (mainContent) {
        mainContent.style.maxWidth = '';
        mainContent.style.overflowX = '';
      }
      if (listMain) {
        listMain.style.maxWidth = '';
        listMain.style.overflowX = '';
      }
      if (paper) {
        paper.style.maxWidth = '';
      }
    };
  }, []);
};

/**
 * Filters for user list - all fields are filterable
 */
const UserFilters = [
  <TextInput
    key="email"
    source="email"
    label="Email"
    alwaysOn
    resettable
  />,
  <TextInput
    key="name"
    source="name"
    label="Name"
    resettable
  />,
  <SelectInput
    key="role"
    source="role"
    label="Role"
    choices={[
      { id: 'user', name: 'User' },
      { id: 'admin', name: 'Admin' },
    ]}
  />,
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={[
      { id: 'active', name: 'Active' },
      { id: 'inactive', name: 'Inactive' },
      { id: 'email_unverified', name: 'Email Unverified' },
    ]}
  />,
  <BooleanInput
    key="isVerified"
    source="isVerified"
    label="Verified"
  />,
];

const UserBulkActionButtons = () => (
  <>
    <BulkUpdateButton data={{ status: 'active' }} label="Activate" />
    <BulkUpdateButton data={{ status: 'inactive' }} label="Deactivate" />
    <BulkDeleteButton />
  </>
);

/**
 * Actions toolbar for list view
 */
const UserListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton label="Create User" />
    <ExportButton />
  </TopToolbar>
);

/**
 * Scrollable table wrapper component
 * Enables horizontal and vertical scrolling within the table container only
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      maxHeight: 'calc(100vh - 280px)',
      overflowX: 'auto',
      overflowY: 'auto',
      // Ensure table inside uses minimum width
      '& table': {
        minWidth: 1200,
      },
      '& .MuiTableCell-root': {
        padding: '12px 16px',
        whiteSpace: 'nowrap',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
        position: 'sticky',
        top: 0,
        zIndex: 1,
      },
      // Name column should be wider and can wrap
      '& .column-name .MuiTableCell-root, & td.column-name': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 180,
        maxWidth: 250,
      },
      // Email column styling
      '& .column-email .MuiTableCell-root, & td.column-email': {
        minWidth: 220,
      },
    }}
  >
    {children}
  </Box>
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

/**
 * Main user list component with enhanced table
 * Features:
 * - Horizontal and vertical scrolling within table container
 * - All columns sortable
 * - Comprehensive filtering for all fields
 * - Default sort by last login date (DESC)
 * - Wider name column for better visibility
 * - Delete button removed per requirements
 * @updated 2025-11-30
 */
export const UserList: React.FC = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={UserFilters}
      actions={<UserListActions />}
      sort={{ field: 'lastLoginAt', order: 'DESC' }}
      perPage={25}
      title="Users"
    >
      <ScrollableTableWrapper>
        <Datagrid
          rowClick="edit"
          bulkActionButtons={<UserBulkActionButtons />}
        >
          <TextField
            source="email"
            label="Email"
            sortable={true}
          />
          <TextField
            source="name"
            label="Name"
            sortable={true}
          />
          <FunctionField
            label="Role"
            sortable={true}
            sortBy="role"
            render={(record: AdminUserSummary) => <RoleField record={record} />}
          />
          <FunctionField
            label="Status"
            sortable={true}
            sortBy="status"
            render={(record: AdminUserSummary) => <StatusField record={record} />}
          />
          <BooleanField
            source="isVerified"
            label="Verified"
            sortable={true}
          />
          <NumberField
            source="podcastCount"
            label="Podcasts"
            sortable={true}
          />
          <DateField
            source="createdAt"
            label="Created"
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
            }}
          />
          <DateField
            source="lastLoginAt"
            label="Last Login"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            }}
          />
          <EditButton />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
