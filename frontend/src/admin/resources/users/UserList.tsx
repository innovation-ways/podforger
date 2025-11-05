import { List, Datagrid, TextField, EmailField, ChipField, DateField, NumberField, EditButton, DeleteButton, BulkDeleteButton, BulkUpdateButton, SearchInput, SelectInput } from 'react-admin';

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

export const UserList = () => (
  <List filters={userFilters} sort={{ field: 'created_at', order: 'DESC' }}>
    <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcast_count" label="Podcasts" />
      <DateField source="created_at" />
      <DateField source="last_login_at" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
