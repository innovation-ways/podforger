import { Show, SimpleShowLayout, TextField, EmailField, ChipField, DateField, NumberField, BooleanField } from 'react-admin';

export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <BooleanField source="isVerified" label="Email Verified" />
      <NumberField source="podcastCount" label="Podcasts" />
      <DateField source="createdAt" showTime label="Created" />
      <DateField source="lastLoginAt" showTime label="Last Login" />
    </SimpleShowLayout>
  </Show>
);
