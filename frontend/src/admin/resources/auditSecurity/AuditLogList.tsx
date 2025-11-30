import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  NumberField,
  FunctionField,
  TextInput,
  SelectInput,
  DateInput,
  TopToolbar,
  ExportButton,
  FilterButton,
} from 'react-admin';
import { Box, Chip, Typography } from '@mui/material';
import { AuditLog, ActionType, ResourceType } from './types';

/**
 * Hook to fix horizontal overflow on parent containers
 * Ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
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
    if (listMain) {
      listMain.style.maxWidth = '100%';
      listMain.style.overflowX = 'auto';
    }
    if (paper) {
      paper.style.maxWidth = '100%';
    }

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
 * Scrollable table wrapper component with refined styling
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      overflowX: 'auto',
      overflowY: 'auto',
      maxHeight: 'calc(100vh - 280px)',
      borderRadius: 1,
      '& table': {
        minWidth: 1200,
        borderCollapse: 'separate',
        borderSpacing: 0,
      },
      '& .MuiTableCell-root': {
        padding: '12px 16px',
        whiteSpace: 'nowrap',
        borderBottom: '1px solid',
        borderBottomColor: 'divider',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
        position: 'sticky',
        top: 0,
        zIndex: 1,
        borderBottom: '2px solid',
        borderBottomColor: 'primary.main',
      },
      '& .MuiTableRow-root:hover': {
        backgroundColor: 'action.hover',
      },
      // Action type column styling
      '& .column-actionType .MuiTableCell-root, & td.column-actionType': {
        fontFamily: 'monospace',
        fontSize: '0.85rem',
      },
      // Email column can wrap if needed
      '& .column-email .MuiTableCell-root, & td.column-email': {
        maxWidth: 250,
        overflow: 'hidden',
        textOverflow: 'ellipsis',
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Action type choices for filter
 */
const actionTypeChoices: { id: ActionType; name: string }[] = [
  { id: 'create', name: 'Create' },
  { id: 'update', name: 'Update' },
  { id: 'delete', name: 'Delete' },
  { id: 'view', name: 'View' },
  { id: 'list', name: 'List' },
  { id: 'login', name: 'Login' },
  { id: 'logout', name: 'Logout' },
  { id: 'export', name: 'Export' },
  { id: 'import', name: 'Import' },
  { id: 'approve', name: 'Approve' },
  { id: 'reject', name: 'Reject' },
  { id: 'archive', name: 'Archive' },
  { id: 'restore', name: 'Restore' },
  { id: 'system', name: 'System' },
];

/**
 * Resource type choices for filter
 */
const resourceTypeChoices: { id: ResourceType; name: string }[] = [
  { id: 'user', name: 'User' },
  { id: 'podcast', name: 'Podcast' },
  { id: 'episode', name: 'Episode' },
  { id: 'caster', name: 'Caster' },
  { id: 'rss_source', name: 'RSS Source' },
  { id: 'content_area', name: 'Content Area' },
  { id: 'task_queue', name: 'Task Queue' },
  { id: 'scheduled_task', name: 'Scheduled Task' },
  { id: 'system', name: 'System' },
];

/**
 * Filters for audit log list - array format for better toolbar integration
 */
const AuditLogFilters = [
  <TextInput
    key="userId"
    source="userId"
    label="User ID"
    alwaysOn
    resettable
    sx={{ minWidth: 120 }}
  />,
  <TextInput
    key="email"
    source="email"
    label="Email"
    alwaysOn
    resettable
    sx={{ minWidth: 200 }}
  />,
  <SelectInput
    key="actionType"
    source="actionType"
    label="Action"
    choices={actionTypeChoices}
    sx={{ minWidth: 140 }}
  />,
  <SelectInput
    key="resourceType"
    source="resourceType"
    label="Resource"
    choices={resourceTypeChoices}
    sx={{ minWidth: 160 }}
  />,
  <TextInput
    key="resourceId"
    source="resourceId"
    label="Resource ID"
    sx={{ minWidth: 120 }}
  />,
  <DateInput
    key="dateFrom"
    source="dateFrom"
    label="From Date"
    sx={{ minWidth: 150 }}
  />,
  <DateInput
    key="dateTo"
    source="dateTo"
    label="To Date"
    sx={{ minWidth: 150 }}
  />,
];

/**
 * Actions toolbar for list view
 */
const AuditLogListActions = () => (
  <TopToolbar>
    <FilterButton />
    <ExportButton />
  </TopToolbar>
);

/**
 * Action type badge with color coding
 */
const ActionTypeBadge: React.FC<{ actionType: ActionType }> = ({ actionType }) => {
  const colorMap: Record<ActionType, 'success' | 'info' | 'warning' | 'error' | 'default'> = {
    create: 'success',
    update: 'info',
    delete: 'error',
    view: 'default',
    list: 'default',
    login: 'success',
    logout: 'warning',
    export: 'info',
    import: 'info',
    approve: 'success',
    reject: 'error',
    archive: 'warning',
    restore: 'info',
    system: 'default',
  };

  return (
    <Chip
      label={actionType}
      size="small"
      color={colorMap[actionType] || 'default'}
      variant="outlined"
      sx={{
        fontFamily: 'monospace',
        fontSize: '0.75rem',
        fontWeight: 500,
      }}
    />
  );
};

/**
 * Resource type display with subtle styling
 */
const ResourceTypeBadge: React.FC<{ resourceType: ResourceType }> = ({ resourceType }) => {
  const displayName = resourceType.replace(/_/g, ' ');

  return (
    <Typography
      variant="body2"
      sx={{
        textTransform: 'capitalize',
        color: 'text.secondary',
        fontWeight: 500,
      }}
    >
      {displayName}
    </Typography>
  );
};

/**
 * Audit Log List Component - Redesigned with improved UX
 *
 * Features:
 * - Scrollable table (horizontal and vertical)
 * - All columns sortable
 * - Split user_id and email columns
 * - Clean filter toolbar with FilterButton
 * - Color-coded action types
 * - Consistent styling with other admin tables
 */
export const AuditLogList: React.FC = () => {
  useFixLayoutOverflow();

  return (
    <List
      filters={AuditLogFilters}
      actions={<AuditLogListActions />}
      sort={{ field: 'createdAt', order: 'DESC' }}
      perPage={25}
      title="Audit Logs"
    >
      <ScrollableTableWrapper>
        <Datagrid rowClick="show" bulkActionButtons={false}>
          <NumberField
            source="id"
            label="ID"
            sortable={true}
          />
          <FunctionField
            source="user.id"
            label="User ID"
            sortable={true}
            render={(record: AuditLog) => {
              if (!record?.user?.id) {
                return (
                  <Chip
                    label="System"
                    size="small"
                    color="default"
                    variant="filled"
                    sx={{ fontSize: '0.75rem' }}
                  />
                );
              }
              return (
                <Typography variant="body2" sx={{ fontWeight: 500 }}>
                  {record.user.id}
                </Typography>
              );
            }}
          />
          <FunctionField
            source="user.email"
            label="Email"
            sortable={true}
            render={(record: AuditLog) => {
              if (!record?.user?.email) {
                return (
                  <Typography variant="body2" color="text.disabled">
                    —
                  </Typography>
                );
              }
              return (
                <Box>
                  <Typography variant="body2" sx={{ fontWeight: 500 }}>
                    {record.user.email}
                  </Typography>
                  {record.user.firstName && record.user.lastName && (
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      sx={{ display: 'block' }}
                    >
                      {record.user.firstName} {record.user.lastName}
                    </Typography>
                  )}
                </Box>
              );
            }}
          />
          <FunctionField
            source="actionType"
            label="Action"
            sortable={true}
            render={(record: AuditLog) => (
              <ActionTypeBadge actionType={record.actionType} />
            )}
          />
          <FunctionField
            source="resourceType"
            label="Resource"
            sortable={true}
            render={(record: AuditLog) => (
              <ResourceTypeBadge resourceType={record.resourceType} />
            )}
          />
          <FunctionField
            source="resourceId"
            label="Resource ID"
            sortable={true}
            render={(record: AuditLog) => {
              if (record.resourceId === null || record.resourceId === undefined) {
                return (
                  <Typography variant="body2" color="text.disabled">
                    —
                  </Typography>
                );
              }
              return (
                <Chip
                  label={`#${record.resourceId}`}
                  size="small"
                  variant="outlined"
                  sx={{
                    fontSize: '0.75rem',
                    fontWeight: 500,
                    borderColor: 'divider',
                  }}
                />
              );
            }}
          />
          <DateField
            source="createdAt"
            label="Timestamp"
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
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
