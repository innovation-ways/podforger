import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  ChipField,
  EditButton,
  DeleteButton,
  SelectInput,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BulkDeleteButton,
} from 'react-admin';
import { PodcastDuplicateButton } from './components/PodcastDuplicateButton';
import { PodcastBulkActions } from './components/PodcastBulkActions';

/**
 * Filters for podcast list
 */
const PodcastFilters = [
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={[
      { id: 'active', name: 'Active' },
      { id: 'archived', name: 'Archived' },
    ]}
    alwaysOn
  />,
  <SelectInput
    key="language"
    source="language"
    label="Language"
    choices={[
      { id: 'en', name: 'English' },
      { id: 'es', name: 'Spanish' },
      { id: 'fr', name: 'French' },
      { id: 'de', name: 'German' },
    ]}
  />,
  <SelectInput
    key="episodeFrequency"
    source="episodeFrequency"
    label="Frequency"
    choices={[
      { id: 'daily', name: 'Daily' },
      { id: 'weekly', name: 'Weekly' },
      { id: 'weekly_custom', name: 'Weekly Custom' },
      { id: 'monthly', name: 'Monthly' },
      { id: 'manual', name: 'Manual' },
    ]}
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
 * Main podcast list component
 */
export const PodcastList: React.FC = () => {
  return (
    <List
      filters={PodcastFilters}
      actions={<PodcastListActions />}
      bulkActionButtons={<PodcastBulkActions />}
      sort={{ field: 'created_at', order: 'DESC' }}
      perPage={25}
      title="Podcasts"
    >
      <Datagrid rowClick="show">
        <TextField source="id" label="ID" />
        <TextField source="title" label="Title" />
        <TextField source="language" label="Language" />
        <ChipField
          source="status"
          label="Status"
          sx={(theme) => ({
            '& .MuiChip-root': {
              backgroundColor: (record: any) =>
                record.status === 'active'
                  ? theme.palette.success.main
                  : theme.palette.grey[400],
              color: theme.palette.getContrastText(
                record?.status === 'active'
                  ? theme.palette.success.main
                  : theme.palette.grey[400]
              ),
            },
          })}
        />
        <ChipField
          source="episodeFrequency"
          label="Frequency"
          transform={(value: string) => value.replace('_', ' ').toUpperCase()}
        />
        <DateField
          source="createdAt"
          label="Created"
          showTime
          options={{
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
          }}
        />
        <EditButton />
        <PodcastDuplicateButton />
        <DeleteButton
          mutationMode="pessimistic"
          confirmTitle="Archive Podcast"
          confirmContent="Are you sure you want to archive this podcast? Episodes will remain but no new episodes will be generated."
        />
      </Datagrid>
    </List>
  );
};
