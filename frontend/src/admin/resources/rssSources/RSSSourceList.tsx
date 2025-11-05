import { List, Datagrid, TextField, BooleanField, DateField, EditButton, DeleteButton, SearchInput, SelectInput } from 'react-admin';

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
  <SelectInput source="enabled" choices={[
    { id: 'true', name: 'Enabled' },
    { id: 'false', name: 'Disabled' },
  ]} key="enabled" />,
];

export const RSSSourceList = () => (
  <List filters={rssSourceFilters} sort={{ field: 'created_at', order: 'DESC' }}>
    <Datagrid rowClick="edit">
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" />
      <TextField source="category" />
      <BooleanField source="enabled" />
      <TextField source="fetch_frequency" label="Frequency" />
      <DateField source="last_fetch_at" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
