import { Edit, SimpleForm, TextInput, SelectInput, required } from 'react-admin';

export const UserEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="email" disabled fullWidth />
      <TextInput source="name" fullWidth />
      <SelectInput source="role" choices={[
        { id: 'user', name: 'User' },
        { id: 'admin', name: 'Admin' },
      ]} validate={required()} />
      <SelectInput source="status" choices={[
        { id: 'active', name: 'Active' },
        { id: 'inactive', name: 'Inactive' },
      ]} validate={required()} />
    </SimpleForm>
  </Edit>
);
