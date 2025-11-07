import { Edit, SimpleForm, TextInput, SelectInput, BooleanInput, DateTimeInput, required, maxLength, regex } from 'react-admin';

const urlRegex = /^https?:\/\/.+/;

export const RSSSourceEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(200)]} fullWidth />
      <TextInput source="feed_url" label="Feed URL" validate={[required(), regex(urlRegex, 'Must be a valid HTTP or HTTPS URL')]} fullWidth />
      <TextInput source="description" multiline rows={3} fullWidth />
      <SelectInput source="category" choices={[
        { id: 'Technology', name: 'Technology' },
        { id: 'Business', name: 'Business' },
        { id: 'Science', name: 'Science' },
        { id: 'Health', name: 'Health' },
        { id: 'Politics', name: 'Politics' },
        { id: 'Entertainment', name: 'Entertainment' },
        { id: 'Sports', name: 'Sports' },
        { id: 'Other', name: 'Other' },
      ]} />
      <SelectInput source="fetch_interval_minutes" label="Fetch Frequency" choices={[
        { id: 30, name: 'Every 30 minutes' },
        { id: 60, name: 'Hourly' },
        { id: 120, name: 'Every 2 hours' },
        { id: 360, name: 'Every 6 hours' },
        { id: 720, name: 'Every 12 hours' },
        { id: 1440, name: 'Daily' },
      ]} validate={required()} />
      <BooleanInput source="is_active" label="Active" />
      <DateTimeInput source="last_fetched_at" label="Last Fetched" disabled />
    </SimpleForm>
  </Edit>
);
