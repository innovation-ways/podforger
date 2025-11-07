import React from 'react';
import {
  Edit,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  required,
  SaveButton,
  Toolbar,
  useRecordContext,
} from 'react-admin';
import { Box, Typography } from '@mui/material';
import { CasterSelector } from './components/CasterSelector';
import { ContentAreaSelector } from './components/ContentAreaSelector';
import { RSSSourceSelector } from './components/RSSSourceSelector';
import { SegmentMixDisplay } from './components/SegmentMixDisplay';

/**
 * Custom toolbar with save button only
 */
const PodcastEditToolbar = () => (
  <Toolbar>
    <SaveButton />
  </Toolbar>
);

/**
 * Podcast edit form component
 */
export const PodcastEdit: React.FC = () => {
  return (
    <Edit mutationMode="pessimistic" title="Edit Podcast">
      <SimpleForm toolbar={<PodcastEditToolbar />}>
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
          helperText="Primary language for episodes"
        />
        <SelectInput
          source="status"
          choices={[
            { id: 'active', name: 'Active' },
            { id: 'archived', name: 'Archived' },
          ]}
          helperText="Active podcasts generate episodes; archived do not"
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
          helperText="Target episode length in minutes"
        />

        {/* Read-only segment mix display */}
        <SegmentMixDisplay source="segmentMix" />

        <SelectInput
          source="episodeFrequency"
          validate={required()}
          choices={[
            { id: 'daily', name: 'Daily' },
            { id: 'weekly', name: 'Weekly' },
            { id: 'weekly_custom', name: 'Weekly (Custom Days)' },
            { id: 'monthly', name: 'Monthly' },
            { id: 'manual', name: 'Manual' },
          ]}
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
          helperText="Additional casters who can appear in episodes"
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
    </Edit>
  );
};
