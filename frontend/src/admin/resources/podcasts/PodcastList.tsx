import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  FunctionField,
  EditButton,
  DeleteButton,
  SelectInput,
  TextInput,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BooleanField,
  NumberField,
  NumberInput,
} from 'react-admin';
import { Box } from '@mui/material';
import { PodcastBulkActions } from './components/PodcastBulkActions';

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
 * Filters for podcast list - all fields are filterable
 */
const PodcastFilters = [
  <TextInput
    key="title"
    source="title"
    label="Title"
    alwaysOn
    resettable
  />,
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={[
      { id: 'active', name: 'Active' },
      { id: 'archived', name: 'Archived' },
    ]}
  />,
  <SelectInput
    key="languageCode"
    source="languageCode"
    label="Language"
    choices={[
      { id: 'en', name: 'English' },
      { id: 'es', name: 'Spanish' },
      { id: 'fr', name: 'French' },
      { id: 'de', name: 'German' },
    ]}
  />,
  <SelectInput
    key="scheduleFrequency"
    source="scheduleFrequency"
    label="Frequency"
    choices={[
      { id: 'Daily', name: 'Daily' },
      { id: 'Weekly', name: 'Weekly' },
      { id: 'Monthly', name: 'Monthly' },
      { id: 'Multiple', name: 'Multiple' },
      { id: 'N/A', name: 'No Schedule' },
    ]}
  />,
  <NumberInput
    key="userId"
    source="userId"
    label="User ID"
  />,
  <TextInput
    key="userEmail"
    source="userEmail"
    label="User Email"
  />,
];

/**
 * Actions toolbar for list view
 */
const PodcastListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton label="Create Podcast" />
    <ExportButton />
  </TopToolbar>
);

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
        minWidth: 1400,
      },
      '& .MuiTableCell-root': {
        padding: '12px 16px',
        whiteSpace: 'nowrap',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
      },
      // Title column can wrap
      '& .column-title .MuiTableCell-root, & td.column-title': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 200,
        maxWidth: 300,
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Main podcast list component with enhanced table
 */
export const PodcastList: React.FC = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={PodcastFilters}
      actions={<PodcastListActions />}
      sort={{ field: 'podcastId', order: 'DESC' }}
      perPage={25}
      title="Podcasts"
    >
      <ScrollableTableWrapper>
        <Datagrid
          rowClick="show"
          bulkActionButtons={<PodcastBulkActions />}
        >
          <NumberField
            source="podcastId"
            label="ID"
            sortable={true}
          />
          <TextField
            source="title"
            label="Title"
            sortable={true}
          />
          <NumberField
            source="userId"
            label="User ID"
            sortable={true}
          />
          <FunctionField
            source="userEmail"
            label="Email"
            sortable={true}
            render={(record: any) => record?.userEmail || '-'}
          />
          <TextField
            source="languageCode"
            label="Language"
            sortable={true}
          />
          <BooleanField
            source="isActive"
            label="Active"
            sortable={true}
          />
          <FunctionField
            source="scheduleFrequency"
            label="Frequency"
            sortable={true}
            render={(record: any) => {
              const frequency = record?.scheduleFrequency || 'N/A';
              // Apply color coding based on frequency
              const colors: Record<string, string> = {
                'Daily': '#4caf50',
                'Weekly': '#2196f3',
                'Monthly': '#9c27b0',
                'Multiple': '#ff9800',
                'N/A': '#9e9e9e',
              };
              return (
                <Box
                  component="span"
                  sx={{
                    color: colors[frequency] || 'inherit',
                    fontWeight: frequency !== 'N/A' ? 500 : 400,
                  }}
                >
                  {frequency}
                </Box>
              );
            }}
          />
          <NumberField
            source="targetDurationMinutes"
            label="Duration (min)"
            sortable={true}
          />
          <DateField
            source="createdDate"
            label="Created"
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
          <EditButton />
          <DeleteButton
            mutationMode="pessimistic"
            confirmTitle="Archive Podcast"
            confirmContent="Are you sure you want to archive this podcast? Episodes will remain but no new episodes will be generated."
          />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
