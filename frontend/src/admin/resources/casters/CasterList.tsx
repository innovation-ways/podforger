import { List, Datagrid, TextField, ImageField, ChipField, EditButton, DeleteButton, SearchInput, SelectInput, BooleanField } from 'react-admin';
import { VoicePreviewField } from './VoicePreviewField';

const casterFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="role" choices={[
    { id: 'host', name: 'Host' },
    { id: 'guest', name: 'Guest' },
  ]} key="role" />,
  <SelectInput source="is_active" choices={[
    { id: true, name: 'Active' },
    { id: false, name: 'Inactive' },
  ]} key="is_active" />,
];

export const CasterList = () => (
  <List filters={casterFilters} sort={{ field: 'caster_name', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <TextField source="caster_name" label="Name" />
      <TextField source="voice_filename" label="Voice File" />
      <ChipField source="role" />
      <BooleanField source="is_active" label="Active" />
      <VoicePreviewField source="voice_filename" label="Voice Preview" />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
