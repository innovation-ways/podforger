import { Create, SimpleForm, TextInput, PasswordInput, SelectInput, BooleanInput, email, required, minLength } from 'react-admin';

export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput source="password" validate={[required(), minLength(8)]} fullWidth />
      <SelectInput source="role" choices={[
        { id: 'user', name: 'User' },
        { id: 'admin', name: 'Admin' },
      ]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[
        { id: 'active', name: 'Active' },
        { id: 'inactive', name: 'Inactive' },
      ]} defaultValue="active" validate={required()} />
      <BooleanInput source="send_welcome_email" defaultValue={true} />
    </SimpleForm>
  </Create>
);
