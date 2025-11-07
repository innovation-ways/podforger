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
    <Create title="Create Podcast">
      <SimpleForm
        toolbar={<PodcastCreateToolbar />}
        defaultValues={{
          language: 'en',
          targetDurationMinutes: 15,
          episodeFrequency: 'daily',
          status: 'active',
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
          source="language"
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
          helperText="Target episode length in minutes"
        />

        <SelectInput
          source="episodeFrequency"
          validate={required()}
          choices={[
            { id: 'daily', name: 'Daily' },
            { id: 'weekly', name: 'Weekly' },
            { id: 'monthly', name: 'Monthly' },
            { id: 'manual', name: 'Manual' },
          ]}
          defaultValue="daily"
          helperText="How often new episodes are generated"
        />

        {/* Relations */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Casters & Content
          </Typography>
        </Box>
        <CasterSelector
          source="hostCasterId"
          label="Host Caster"
          helperText="Primary host for the podcast"
        />
        <CasterSelector
          source="guestCasterIds"
          label="Guest Casters"
          multiple
          helperText="Additional casters (optional)"
        />
        <ContentAreaSelector
          source="contentAreaIds"
          label="Content Areas"
          helperText="Topics this podcast covers"
        />
        <RSSSourceSelector
          source="rssSourceIds"
          label="RSS Sources"
          helperText="News sources for episode content"
        />
      </SimpleForm>
    </Create>
  );
};
