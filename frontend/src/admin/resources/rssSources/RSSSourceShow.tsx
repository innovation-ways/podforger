import { Show, SimpleShowLayout, TextField, BooleanField, DateField, FunctionField } from 'react-admin';

const formatFrequency = (minutes: number) => {
  if (minutes === 30) return 'Every 30 minutes';
  if (minutes === 60) return 'Hourly';
  if (minutes === 120) return 'Every 2 hours';
  if (minutes === 360) return 'Every 6 hours';
  if (minutes === 720) return 'Every 12 hours';
  if (minutes === 1440) return 'Daily';
  return `${minutes} minutes`;
};

export const RSSSourceShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" label="Feed URL" />
      <TextField source="description" />
      <TextField source="category" />
      <FunctionField
        source="fetch_interval_minutes"
        label="Fetch Frequency"
        render={(record: any) => formatFrequency(record.fetch_interval_minutes)}
      />
      <BooleanField source="is_active" label="Active" />
      <DateField source="last_fetched_at" label="Last Fetched" showTime />
      <DateField source="created_at" label="Created" showTime />
      <DateField source="updated_at" label="Updated" showTime />
    </SimpleShowLayout>
  </Show>
);
