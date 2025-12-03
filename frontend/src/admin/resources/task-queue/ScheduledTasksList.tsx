/**
 * Scheduled Tasks List Component
 *
 * Features:
 * - Scrollable table with horizontal/vertical overflow
 * - List all scheduled tasks with sortable columns
 * - Filter by task type, active status
 * - Human-readable cron descriptions
 * - Test execute button with correct API endpoint
 * - Active status as proper column
 */

import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  BooleanField,
  FunctionField,
  SelectInput,
  TextInput,
  EditButton,
  useRefresh,
  useNotify,
  Button,
  CreateButton,
  TopToolbar,
  FilterButton,
  NumberField,
} from 'react-admin';
import { Box, Chip, Typography } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import cronstrue from 'cronstrue';
import { ScheduledTask } from './types';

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
 * Scrollable table wrapper component
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      overflowX: 'auto',
      overflowY: 'visible',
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
      },
      // Description column can wrap
      '& .column-description .MuiTableCell-root, & td.column-description': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 150,
        maxWidth: 250,
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Filters for scheduled tasks list
 */
const scheduledTasksFilters = [
  <TextInput
    key="taskType"
    source="taskType"
    label="Task Type"
    alwaysOn
    resettable
  />,
  <SelectInput
    key="isActive"
    source="isActive"
    label="Status"
    choices={[
      { id: 'true', name: 'Active' },
      { id: 'false', name: 'Inactive' },
    ]}
  />,
];

const ListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton />
  </TopToolbar>
);

/**
 * Test execute button - uses direct fetch to POST endpoint
 *
 * F070: NextAuth.js Migration
 * Authentication is handled via httpOnly session cookies.
 */
const TestExecuteButton = ({ record }: { record?: ScheduledTask }) => {
  const refresh = useRefresh();
  const notify = useNotify();
  const [isLoading, setIsLoading] = React.useState(false);

  if (!record) return null;

  const handleTestExecute = async (e: React.MouseEvent) => {
    e.stopPropagation();

    if (!window.confirm(`Test execute scheduled task "${record.taskType}"?`)) {
      return;
    }

    setIsLoading(true);
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

      // Authentication is handled via httpOnly session cookie (F070)
      const response = await fetch(`${apiUrl}/admin/scheduled-tasks/${record.id}/test`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // Send httpOnly session cookie
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      notify(`Task queued with ID: ${data.queuedTaskId}`, { type: 'success' });
      refresh();
    } catch (error: unknown) {
      const errorMessage = error instanceof Error ? error.message : 'Failed to execute task';
      notify(`Error: ${errorMessage}`, { type: 'error' });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Button
      label="Test Execute"
      onClick={handleTestExecute}
      disabled={isLoading}
      startIcon={<PlayArrowIcon />}
      size="small"
      color="primary"
    />
  );
};

export const ScheduledTasksList = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={scheduledTasksFilters}
      sort={{ field: 'id', order: 'DESC' }}
      actions={<ListActions />}
      perPage={25}
      title="Scheduled Tasks"
    >
      <ScrollableTableWrapper>
        <Datagrid rowClick="show" bulkActionButtons={false}>
          <NumberField
            source="id"
            label="ID"
            sortable={true}
          />
          <TextField
            source="taskType"
            label="Task Type"
            sortable={true}
          />
          <FunctionField
            source="cronExpression"
            label="Schedule"
            sortable={true}
            render={(record: ScheduledTask) => {
              if (!record?.cronExpression) return null;
              let description = '';
              try {
                description = cronstrue.toString(record.cronExpression);
              } catch {
                description = 'Invalid cron';
              }
              return (
                <Box>
                  <Typography variant="body2" fontFamily="monospace" fontSize="0.85rem">
                    {record.cronExpression}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {description}
                  </Typography>
                </Box>
              );
            }}
          />
          <FunctionField
            source="isActive"
            label="Active"
            sortable={true}
            render={(record: ScheduledTask) => (
              <Chip
                label={record?.isActive ? 'Active' : 'Inactive'}
                color={record?.isActive ? 'success' : 'default'}
                size="small"
              />
            )}
          />
          <DateField
            source="nextRunAt"
            label="Next Run"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit'
            }}
          />
          <DateField
            source="lastRunAt"
            label="Last Run"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit'
            }}
          />
          <NumberField
            source="runCount"
            label="Run Count"
            sortable={true}
          />
          <FunctionField
            label="Actions"
            render={(record: ScheduledTask) => (
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                <TestExecuteButton record={record} />
                <EditButton />
              </Box>
            )}
          />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
