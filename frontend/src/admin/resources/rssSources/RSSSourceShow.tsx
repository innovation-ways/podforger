import { Show, SimpleShowLayout, TextField, BooleanField, DateField, FunctionField } from 'react-admin';
import type { components } from '@/src/types/api/rss-sources.generated';

type RssSourceResponse = components['schemas']['RssSourceResponse'];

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
      <TextField source="feedUrl" label="Feed URL" />
      <TextField source="description" />
      <TextField source="category" />
      <FunctionField
        source="fetchIntervalMinutes"
        label="Fetch Frequency"
        render={(record: RssSourceResponse) => formatFrequency(record.fetchIntervalMinutes)}
      />
      <BooleanField source="isActive" label="Active" />
      <DateField source="lastFetchedAt" label="Last Fetched" showTime />
      <DateField source="createdAt" label="Created" showTime />
      <DateField source="updatedAt" label="Updated" showTime />
    </SimpleShowLayout>
  </Show>
);
