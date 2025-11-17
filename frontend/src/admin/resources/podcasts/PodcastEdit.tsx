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
  BooleanInput,
} from 'react-admin';
import { Box, Typography } from '@mui/material';
import { CasterSelector } from './components/CasterSelector';
import { ContentAreaSelector } from './components/ContentAreaSelector';
import { SegmentMixDisplay } from './components/SegmentMixDisplay';
import { components } from '@/src/types/api/podcasts-core.generated';

type PodcastUpdateRequest = components['schemas']['PodcastUpdateRequest'];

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
    <Edit
      mutationMode="pessimistic"
      title="Edit Podcast"
      transform={(data: any) => {
        console.log('Updating podcast with data:', data);
        return data;
      }}
    >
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
          source="languageCode"
          validate={required()}
          choices={[
            { id: 'en', name: 'English' },
            { id: 'es', name: 'Spanish' },
            { id: 'fr', name: 'French' },
            { id: 'de', name: 'German' },
          ]}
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
          helperText="Target episode length in minutes"
        />

        {/* Read-only segment mix display */}
        <SegmentMixDisplay source="segmentMix" />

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
          helperText="Casters eligible to be guests in episodes"
        />
        <ContentAreaSelector
          source="contentAreaIds"
          label="Content Areas"
          helperText="Topics this podcast covers (max 5)"
        />
      </SimpleForm>
    </Edit>
  );
};
