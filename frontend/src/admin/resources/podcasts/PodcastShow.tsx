import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ChipField,
  ReferenceArrayField,
  Datagrid,
  EditButton,
  DeleteButton,
  TopToolbar,
  useRecordContext,
  BooleanField,
  ArrayField,
  NumberField,
} from 'react-admin';
import { Box, Typography, Card, CardContent, Divider } from '@mui/material';
import { PodcastDuplicateButton } from './components/PodcastDuplicateButton';
import { SegmentMixDisplay } from './components/SegmentMixDisplay';
import { components } from '@/src/types/api/podcasts-core.generated';

type PodcastResponse = components['schemas']['PodcastResponse'];
type ContentAreaResponse = components['schemas']['ContentAreaResponse'];

/**
 * Actions toolbar for show view
 */
const PodcastShowActions = () => (
  <TopToolbar>
    <EditButton />
    <PodcastDuplicateButton />
    <DeleteButton mutationMode="pessimistic" />
  </TopToolbar>
);

/**
 * Cover image component with fallback
 */
const PodcastCoverImage: React.FC = () => {
  const record = useRecordContext<PodcastResponse>();
  const [imageError, setImageError] = React.useState(false);

  if (!record) return null;

  const coverImageUrl = imageError
    ? '/api/v1/podcasts/placeholder-cover'
    : `/api/v1/podcasts/${record.podcastId}/cover`;

  return (
    <Box sx={{ mb: 3 }}>
      <Typography variant="subtitle1" gutterBottom>
        Cover Image
      </Typography>
      <Card sx={{ maxWidth: 300 }}>
        <img
          src={coverImageUrl}
          alt={`${record.title} cover`}
          style={{
            width: '100%',
            height: 'auto',
            display: 'block'
          }}
          onError={() => setImageError(true)}
        />
      </Card>
    </Box>
  );
};

/**
 * Publication schedule display
 */
const PublicationScheduleDisplay: React.FC = () => {
  const record = useRecordContext();

  if (!record?.publicationSchedule) {
    return (
      <Box sx={{ my: 2 }}>
        <Typography variant="body2" color="text.secondary">
          No publication schedule configured
        </Typography>
      </Box>
    );
  }

  const { timeOfDay, dayOfWeek, days, dayOfMonth } = record.publicationSchedule;
  const frequency = record.episodeFrequency;

  let scheduleText = '';
  switch (frequency) {
    case 'daily':
      scheduleText = `Every day at ${timeOfDay}`;
      break;
    case 'weekly':
      const dayNames = ['', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
      scheduleText = `Every ${dayNames[dayOfWeek || 1]} at ${timeOfDay}`;
      break;
    case 'weekly_custom':
      scheduleText = `Weekly on ${days?.map((d: number) => dayNames[d]).join(', ')} at ${timeOfDay}`;
      break;
    case 'monthly':
      scheduleText = `Monthly on day ${dayOfMonth} at ${timeOfDay}`;
      break;
    default:
      scheduleText = 'Manual';
  }

  return (
    <Box sx={{ my: 2 }}>
      <Typography variant="subtitle2">Publication Schedule</Typography>
      <Typography variant="body1">{scheduleText}</Typography>
    </Box>
  );
};

/**
 * Main podcast show component
 */
export const PodcastShow: React.FC = () => {
  return (
    <Show actions={<PodcastShowActions />} title="Podcast Details">
      <SimpleShowLayout>
        {/* Cover Image */}
        <PodcastCoverImage />

        {/* Basic Information */}
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Basic Information
            </Typography>
            <TextField source="podcastId" label="ID" />
            <TextField source="title" label="Title" />
            <TextField source="description" label="Description" />
            <TextField source="languageCode" label="Language" />
            <BooleanField source="isActive" label="Active" />
            <TextField source="topicFocus" label="Topic Focus" emptyText="Not specified" />
          </CardContent>
        </Card>

        {/* Episode Configuration */}
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Episode Configuration
            </Typography>
            <TextField source="targetDurationMinutes" label="Target Duration (min)" />
            <ChipField source="episodeFrequency" label="Frequency" />
            <PublicationScheduleDisplay />
            <SegmentMixDisplay source="segmentMix" />
          </CardContent>
        </Card>

        {/* Metadata */}
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Metadata
            </Typography>
            <DateField source="createdDate" label="Created" showTime />
          </CardContent>
        </Card>

        {/* Relations */}
        <Divider sx={{ my: 3 }} />

        <Typography variant="h5" gutterBottom sx={{ mt: 3 }}>
          Related Entities
        </Typography>

        {/* Host Casters */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Host Casters
          </Typography>
          <ReferenceArrayField
            reference="casters"
            source="eligibleHostCasters"
            label={false}
          >
            <Datagrid bulkActionButtons={false}>
              <TextField source="name" label="Name" />
              <TextField source="voiceId" label="Voice ID" />
            </Datagrid>
          </ReferenceArrayField>
        </Box>

        {/* Guest Casters */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Guest Casters
          </Typography>
          <ReferenceArrayField
            reference="casters"
            source="eligibleGuestCasters"
            label={false}
          >
            <Datagrid bulkActionButtons={false}>
              <TextField source="name" label="Name" />
              <TextField source="voiceId" label="Voice ID" />
            </Datagrid>
          </ReferenceArrayField>
        </Box>

        {/* Content Areas */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Content Areas
          </Typography>
          {/* Display embedded contentAreas if available */}
          <ArrayField source="contentAreas" label={false}>
            <Datagrid bulkActionButtons={false}>
              <TextField source="name" label="Name" />
              <TextField source="description" label="Description" />
              <TextField source="slug" label="Slug" />
            </Datagrid>
          </ArrayField>
        </Box>
      </SimpleShowLayout>
    </Show>
  );
};
