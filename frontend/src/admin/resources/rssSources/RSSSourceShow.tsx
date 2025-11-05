import { Show, SimpleShowLayout, TextField, BooleanField, DateField } from 'react-admin';

export const RSSSourceShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" />
      <TextField source="category" />
      <TextField source="description" />
      <TextField source="fetch_frequency" />
      <BooleanField source="enabled" />
      <DateField source="last_fetch_at" showTime />
      <DateField source="created_at" showTime />
    </SimpleShowLayout>
  </Show>
);
