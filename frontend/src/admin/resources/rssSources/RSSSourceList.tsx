import { List, Datagrid, TextField, BooleanField, DateField, EditButton, DeleteButton, SearchInput, SelectInput, FunctionField } from 'react-admin';

const rssSourceFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="category" choices={[
    { id: 'Technology', name: 'Technology' },
    { id: 'Business', name: 'Business' },
    { id: 'Science', name: 'Science' },
    { id: 'Health', name: 'Health' },
    { id: 'Politics', name: 'Politics' },
    { id: 'Entertainment', name: 'Entertainment' },
    { id: 'Sports', name: 'Sports' },
    { id: 'Other', name: 'Other' },
  ]} key="category" />,
  <SelectInput source="is_active" label="Active" choices={[
    { id: 'true', name: 'Active' },
    { id: 'false', name: 'Inactive' },
  ]} key="is_active" />,
  <SelectInput source="fetch_interval_minutes" label="Frequency" choices={[
    { id: 30, name: 'Every 30 minutes' },
    { id: 60, name: 'Hourly' },
    { id: 120, name: 'Every 2 hours' },
    { id: 360, name: 'Every 6 hours' },
    { id: 720, name: 'Every 12 hours' },
    { id: 1440, name: 'Daily' },
  ]} key="fetch_interval_minutes" />,
];

const formatFrequency = (minutes: number) => {
  if (minutes === 30) return 'Every 30 minutes';
  if (minutes === 60) return 'Hourly';
  if (minutes === 120) return 'Every 2 hours';
  if (minutes === 360) return 'Every 6 hours';
  if (minutes === 720) return 'Every 12 hours';
  if (minutes === 1440) return 'Daily';
  return `${minutes} minutes`;
};

export const RSSSourceList = () => (
  <List filters={rssSourceFilters} sort={{ field: 'created_at', order: 'DESC' }}>
    <Datagrid rowClick="edit">
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" label="Feed URL" />
      <TextField source="category" />
      <BooleanField source="is_active" label="Active" />
      <FunctionField
        source="fetch_interval_minutes"
        label="Frequency"
        render={(record: any) => formatFrequency(record.fetch_interval_minutes)}
      />
      <DateField source="last_fetched_at" label="Last Fetched" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
