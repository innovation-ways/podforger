import React from 'react';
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
 * Main podcast list component with enhanced table
 */
export const PodcastList: React.FC = () => {
  return (
    <List
      filters={PodcastFilters}
      actions={<PodcastListActions />}
      sort={{ field: 'podcastId', order: 'DESC' }}
      perPage={25}
      title="Podcasts"
    >
      <Box
        sx={{
          width: '100%',
          overflowX: 'auto',
          '& .RaDatagrid-root': {
            minWidth: '1200px',
          },
          '& .RaDatagrid-headerCell': {
            fontWeight: 600,
            backgroundColor: 'background.paper',
            whiteSpace: 'nowrap',
          },
          '& .RaDatagrid-rowCell': {
            whiteSpace: 'nowrap',
          },
          // Title column wider
          '& .column-title': {
            minWidth: '200px',
            maxWidth: '300px',
            whiteSpace: 'normal',
            wordBreak: 'break-word',
          },
          // Email column
          '& .column-userEmail': {
            minWidth: '180px',
          },
        }}
      >
        <Datagrid
          rowClick="show"
          bulkActionButtons={<PodcastBulkActions />}
          sx={{
            '& .MuiTableCell-root': {
              padding: '12px 16px',
            },
          }}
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
      </Box>
    </List>
  );
};
