/**
 * Episode Show Component - Detail View
 */

import React, { useState } from "react";
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ReferenceField,
  FunctionField,
  TopToolbar,
  EditButton,
  ListButton,
  useRecordContext,
} from "react-admin";
import { Chip, Box, Typography } from "@mui/material";
import { AudioControls } from "./components/AudioControls";
import { AudioStatusPanel } from "./components/AudioStatusPanel";
import type { components } from "@/src/types/api/audio.generated";

type EpisodeAudioStatusResponse = components['schemas']['EpisodeAudioStatusResponse'];

const STATUS_COLORS: Record<string, any> = {
  pending: "default",
  generating_content: "info",
  generating_topics: "info",
  writing_script: "info",
  generating_audio: "info",
  processing_audio: "info",
  concatenating_audio: "info",
  completed: "success",
  failed: "error",
  cancelled: "warning",
  archived: "default",
};

const STATUS_LABELS: Record<string, string> = {
  pending: "Pending",
  generating_content: "Generating Content",
  generating_topics: "Generating Topics",
  writing_script: "Writing Script",
  generating_audio: "Generating Audio",
  processing_audio: "Processing Audio",
  concatenating_audio: "Concatenating Audio",
  completed: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
  archived: "Archived",
};

const StatusBadge = ({ record }: any) => {
  if (!record) return null;
  const status = record.status;
  const color = STATUS_COLORS[status] || "default";
  const label = STATUS_LABELS[status] || status;
  return <Chip label={label} color={color} />;
};

const ShowActions = () => (
  <TopToolbar>
    <ListButton />
    <EditButton />
  </TopToolbar>
);

const AudioSection = () => {
  const record = useRecordContext();
  const [audioStatus, setAudioStatus] = useState<EpisodeAudioStatusResponse | null>(null);

  if (!record) return null;

  return (
    <>
      {/* Audio Controls */}
      <Box sx={{ mt: 3 }}>
        <Typography variant="h6" gutterBottom>
          Audio Generation
        </Typography>
        <AudioControls
          episodeId={record.id}
          currentStatus={record.status}
          onStatusUpdate={setAudioStatus}
        />
      </Box>

      {/* Audio Status Panel */}
      <Box sx={{ mt: 3 }}>
        <AudioStatusPanel
          episodeId={record.id}
          autoRefresh={record.status === 'generating_audio' || record.status === 'processing_audio'}
          refreshInterval={5000}
        />
      </Box>
    </>
  );
};

export const EpisodeShow = () => (
  <Show actions={<ShowActions />}>
    <SimpleShowLayout>
      <TextField source="id" label="Episode ID" />
      <ReferenceField source="podcast_id" reference="podcasts" label="Podcast">
        <TextField source="title" />
      </ReferenceField>
      <TextField source="episode_number" label="Episode #" />
      <TextField source="title" />
      <TextField source="description" />
      <FunctionField
        label="Status"
        render={(record: any) => <StatusBadge record={record} />}
      />
      <TextField source="audio_file_path" label="Audio File" />
      <FunctionField
        source="duration_seconds"
        label="Duration"
        render={(record: any) => {
          if (!record.duration_seconds) return 'N/A';
          const minutes = Math.floor(record.duration_seconds / 60);
          const seconds = record.duration_seconds % 60;
          return `${minutes}:${seconds.toString().padStart(2, '0')} (${record.duration_seconds}s)`;
        }}
      />
      <FunctionField
        source="file_size_bytes"
        label="File Size"
        render={(record: any) => {
          if (!record.file_size_bytes) return 'N/A';
          const mb = (record.file_size_bytes / (1024 * 1024)).toFixed(2);
          return `${mb} MB (${record.file_size_bytes} bytes)`;
        }}
      />
      <DateField source="created_at" label="Created" showTime />
      <DateField source="updated_at" label="Updated" showTime />
      <DateField source="completed_at" label="Completed" showTime />
      <DateField source="published_at" label="Published" showTime />

      {/* Audio Generation Section */}
      <AudioSection />
    </SimpleShowLayout>
  </Show>
);
