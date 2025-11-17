import React from 'react';
import {
  Create,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  required,
  SaveButton,
  Toolbar,
} from 'react-admin';
import { Box, Typography, Alert } from '@mui/material';
import { CasterSelector } from './components/CasterSelector';
import { ContentAreaSelector } from './components/ContentAreaSelector';
import { RSSSourceSelector } from './components/RSSSourceSelector';
import { components } from '@/src/types/api/podcasts-core.generated';

type PodcastCreateRequest = components['schemas']['PodcastCreateRequest'];

/**
 * Custom toolbar for create form
 */
const PodcastCreateToolbar = () => (
  <Toolbar>
    <SaveButton />
  </Toolbar>
);

/**
 * Podcast create form component (simplified version)
 */
export const PodcastCreate: React.FC = () => {
  return (
    <Create
      title="Create Podcast"
      transform={(data: any) => {
        // Transform to match API contract
        console.log('Creating podcast with data:', data);
        return data;
      }}
    >
      <SimpleForm
        toolbar={<PodcastCreateToolbar />}
        defaultValues={{
          languageCode: 'en',
          targetDurationMinutes: 15,
        }}
      >
        <Alert severity="info" sx={{ mb: 2 }}>
          This is a simplified admin creation form. For full podcast configuration
          with segment mix and scheduling, use the{' '}
          <strong>Podcast Wizard</strong> in the main application.
        </Alert>

        {/* Basic Information */}
        <Typography variant="h6" gutterBottom>
          Basic Information
        </Typography>
        <TextInput
          source="title"
          validate={required()}
          fullWidth
          helperText="Podcast title (required)"
        />
        <TextInput
          source="description"
          multiline
          rows={4}
          fullWidth
          helperText="Brief description of the podcast"
        />
        <SelectInput
          source="languageCode"
          validate={required()}
          choices={[
            { id: 'en', name: 'English' },
            { id: 'es', name: 'Spanish' },
            { id: 'fr', name: 'French' },
            { id: 'de', name: 'German' },
          ]}
          defaultValue="en"
          helperText="Primary language for episodes"
        />
        <TextInput
          source="topicFocus"
          multiline
          rows={2}
          fullWidth
          helperText="Optional: Describe the topic focus for this podcast"
        />

        {/* Episode Configuration */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Episode Configuration
          </Typography>
        </Box>
        <NumberInput
          source="targetDurationMinutes"
          validate={required()}
          min={5}
          max={120}
          defaultValue={15}
          helperText="Target episode length in minutes (5-120)"
        />

        {/* Relations */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Casters & Content
          </Typography>
        </Box>
        <CasterSelector
          source="eligibleHostCasters"
          label="Eligible Host Casters"
          multiple
          helperText="Casters eligible to host episodes"
        />
        <CasterSelector
          source="eligibleGuestCasters"
          label="Eligible Guest Casters"
          multiple
          helperText="Casters eligible to be guests (optional)"
        />
      </SimpleForm>
    </Create>
  );
};
