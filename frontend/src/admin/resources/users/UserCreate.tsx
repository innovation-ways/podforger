import { Create, SimpleForm, TextInput, PasswordInput, SelectInput, BooleanInput, email, required } from 'react-admin';

// Custom password validator matching backend requirements
const validatePassword = (value: string) => {
  if (!value) return undefined;
  if (value.length < 12) {
    return 'Password must be at least 12 characters long';
  }
  if (!/[A-Z]/.test(value)) {
    return 'Password must contain at least one uppercase letter';
  }
  if (!/[a-z]/.test(value)) {
    return 'Password must contain at least one lowercase letter';
  }
  if (!/\d/.test(value)) {
    return 'Password must contain at least one digit';
  }
  if (!/[!@#$%^&*(),.?":{}|<>]/.test(value)) {
    return 'Password must contain at least one special character';
  }
  return undefined;
};

export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput
        source="password"
        validate={[required(), validatePassword]}
        fullWidth
        helperText="Min 12 chars, uppercase, lowercase, digit, special character"
      />
      <SelectInput source="role" choices={[
        { id: 'user', name: 'User' },
        { id: 'admin', name: 'Admin' },
      ]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[
        { id: 'active', name: 'Active' },
        { id: 'inactive', name: 'Inactive' },
      ]} defaultValue="active" validate={required()} />
      <BooleanInput source="sendWelcomeEmail" label="Send Welcome Email" defaultValue={true} />
    </SimpleForm>
  </Create>
);
