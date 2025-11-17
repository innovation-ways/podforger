import React, { useState } from 'react';
import { Button, CircularProgress, Box, Chip } from '@mui/material';
import { useNotify, useRefresh } from 'react-admin';
import MicIcon from '@mui/icons-material/Mic';
import MergeTypeIcon from '@mui/icons-material/MergeType';
import { audioService } from '@/src/services/audioService';
import type { components } from '@/src/types/api/audio.generated';

type EpisodeAudioStatusResponse = components['schemas']['EpisodeAudioStatusResponse'];

interface AudioControlsProps {
  episodeId: number;
  currentStatus: string;
  onStatusUpdate?: (status: EpisodeAudioStatusResponse) => void;
}

export const AudioControls: React.FC<AudioControlsProps> = ({
  episodeId,
  currentStatus,
  onStatusUpdate,
}) => {
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);
  const notify = useNotify();
  const refresh = useRefresh();

  const handleGenerateAudio = async () => {
    setLoading(true);
    try {
      const response = await audioService.generateEpisodeAudio(episodeId);
      notify(`Audio generation queued: ${response.jobId}`, { type: 'success' });

      // Start polling for status
      setPolling(true);
      setTimeout(() => pollStatus(), 3000);
    } catch (error) {
      notify(`Error: ${(error as Error).message}`, { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleConcatenate = async () => {
    setLoading(true);
    try {
      const response = await audioService.concatenateEpisode(episodeId, {
        crossfadeMs: 500, // Default 500ms crossfade
      });
      notify(`Concatenation queued: ${response.jobId}`, { type: 'success' });

      // Start polling for status
      setPolling(true);
      setTimeout(() => pollStatus(), 3000);
    } catch (error) {
      notify(`Error: ${(error as Error).message}`, { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const pollStatus = async () => {
    try {
      const status = await audioService.getEpisodeAudioStatus(episodeId);

      // Update parent component
      if (onStatusUpdate) {
        onStatusUpdate(status);
      }

      // Check terminal states
      if (status.status === 'completed') {
        notify('Audio generation completed!', { type: 'success' });
        setPolling(false);
        refresh(); // Refresh React-Admin view
      } else if (status.status === 'failed') {
        notify('Audio generation failed', { type: 'error' });
        setPolling(false);
        refresh();
      } else {
        // Continue polling
        setTimeout(() => pollStatus(), 5000);
      }
    } catch (error) {
      console.error('Polling error:', error);
      setPolling(false);
    }
  };

  // Determine button states based on episode status
  const canGenerateAudio = currentStatus === 'writing_script' || currentStatus === 'script_generation';
  const canConcatenate = currentStatus === 'processing_audio' || currentStatus === 'generating_audio';
  const isProcessing = currentStatus === 'generating_audio' || currentStatus === 'processing_audio' || currentStatus === 'concatenating_audio';

  return (
    <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
      <Button
        variant="contained"
        startIcon={loading || polling ? <CircularProgress size={20} /> : <MicIcon />}
        onClick={handleGenerateAudio}
        disabled={!canGenerateAudio || loading || polling}
        color="primary"
      >
        {polling ? 'Generating...' : 'Generate Audio'}
      </Button>

      <Button
        variant="contained"
        startIcon={loading || polling ? <CircularProgress size={20} /> : <MergeTypeIcon />}
        onClick={handleConcatenate}
        disabled={!canConcatenate || loading || polling}
        color="secondary"
      >
        {polling ? 'Concatenating...' : 'Concatenate Audio'}
      </Button>

      {isProcessing && (
        <Chip
          label="Audio Processing..."
          color="info"
          size="small"
        />
      )}
    </Box>
  );
};
