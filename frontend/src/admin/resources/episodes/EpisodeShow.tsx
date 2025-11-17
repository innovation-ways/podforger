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
          episodeId={Number(record.id)}
          currentStatus={record.status}
          onStatusUpdate={setAudioStatus}
        />
      </Box>

      {/* Audio Status Panel */}
      <Box sx={{ mt: 3 }}>
        <AudioStatusPanel
          episodeId={Number(record.id)}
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
      <ReferenceField source="podcastId" reference="podcasts" label="Podcast">
        <TextField source="title" />
      </ReferenceField>
      <TextField source="episodeNumber" label="Episode #" />
      <TextField source="title" />
      <TextField source="description" />
      <FunctionField
        label="Status"
        render={(record: any) => <StatusBadge record={record} />}
      />
      <TextField source="audioFilePath" label="Audio File" />
      <FunctionField
        source="durationSeconds"
        label="Duration"
        render={(record: any) => {
          if (!record.durationSeconds) return 'N/A';
          const minutes = Math.floor(record.durationSeconds / 60);
          const seconds = record.durationSeconds % 60;
          return `${minutes}:${seconds.toString().padStart(2, '0')} (${record.durationSeconds}s)`;
        }}
      />
      <FunctionField
        source="fileSizeBytes"
        label="File Size"
        render={(record: any) => {
          if (!record.fileSizeBytes) return 'N/A';
          const mb = (record.fileSizeBytes / (1024 * 1024)).toFixed(2);
          return `${mb} MB (${record.fileSizeBytes} bytes)`;
        }}
      />
      <DateField source="createdAt" label="Created" showTime />
      <DateField source="updatedAt" label="Updated" showTime />
      <DateField source="completedAt" label="Completed" showTime />
      <DateField source="publishedAt" label="Published" showTime />
    </SimpleShowLayout>
  </Show>
);
