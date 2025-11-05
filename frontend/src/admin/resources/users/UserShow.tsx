import { Show, SimpleShowLayout, TextField, EmailField, ChipField, DateField, NumberField } from 'react-admin';

export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcast_count" label="Podcasts" />
      <DateField source="created_at" showTime />
      <DateField source="last_login_at" showTime />
    </SimpleShowLayout>
  </Show>
);
