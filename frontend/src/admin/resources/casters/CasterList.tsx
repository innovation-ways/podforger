/**
 * ✅ UPDATED: Using camelCase field names from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 */

import { List, Datagrid, TextField, ImageField, ChipField, EditButton, DeleteButton, SearchInput, SelectInput, BooleanField } from 'react-admin';
import { VoicePreviewField } from './VoicePreviewField';

const casterFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="role" choices={[
    { id: 'host', name: 'Host' },
    { id: 'guest', name: 'Guest' },
  ]} key="role" />,
  <SelectInput source="isActive" choices={[
    { id: true, name: 'Active' },
    { id: false, name: 'Inactive' },
  ]} key="isActive" />,
];

export const CasterList = () => (
  <List filters={casterFilters} sort={{ field: 'casterName', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <TextField source="casterName" label="Name" />
      <TextField source="voiceFilename" label="Voice File" />
      <ChipField source="role" />
      <BooleanField source="isActive" label="Active" />
      <VoicePreviewField source="voiceFilename" label="Voice Preview" />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
