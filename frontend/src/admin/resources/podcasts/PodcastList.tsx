import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  ChipField,
  FunctionField,
  EditButton,
  DeleteButton,
  SelectInput,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BulkDeleteButton,
  BooleanField,
  NumberField,
} from 'react-admin';
import { PodcastDuplicateButton } from './components/PodcastDuplicateButton';
import { PodcastBulkActions } from './components/PodcastBulkActions';
import { components } from '@/src/types/api/podcasts-core.generated';

type PodcastResponse = components['schemas']['PodcastResponse'];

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
      sort={{ field: 'createdDate', order: 'DESC' }}
      perPage={25}
      title="Podcasts"
    >
      <Datagrid rowClick="show" bulkActionButtons={<PodcastBulkActions />}>
        <TextField source="podcastId" label="ID" />
        <TextField source="title" label="Title" />
        <TextField source="languageCode" label="Language" />
        <BooleanField source="isActive" label="Active" />
        <FunctionField
          label="Frequency"
          render={(record: PodcastResponse) => (record as any).episodeFrequency?.replace('_', ' ').toUpperCase() || 'N/A'}
        />
        <NumberField source="targetDurationMinutes" label="Duration (min)" />
        <DateField
          source="createdDate"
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
