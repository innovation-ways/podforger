import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  Chip,
  Alert,
} from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty';
import { audioService } from '@/src/services/audioService';
import type { components } from '@/src/types/api/audio.generated';

type EpisodeAudioStatusResponse = components['schemas']['EpisodeAudioStatusResponse'];
type SegmentAudioStatus = components['schemas']['SegmentAudioStatus'];

interface AudioStatusPanelProps {
  episodeId: number;
  autoRefresh?: boolean;
  refreshInterval?: number;
}

export const AudioStatusPanel: React.FC<AudioStatusPanelProps> = ({
  episodeId,
  autoRefresh = false,
  refreshInterval = 5000,
}) => {
  const [status, setStatus] = useState<EpisodeAudioStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchStatus();

    if (autoRefresh) {
      const interval = setInterval(fetchStatus, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [episodeId, autoRefresh, refreshInterval]);

  const fetchStatus = async () => {
    try {
      const data = await audioService.getEpisodeAudioStatus(episodeId);
      setStatus(data);
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const getSegmentStatusIcon = (segmentStatus: string) => {
    switch (segmentStatus) {
      case 'completed':
        return <CheckCircleIcon color="success" />;
      case 'failed':
        return <ErrorIcon color="error" />;
      case 'generating_audio':
      case 'processing_audio':
        return <HourglassEmptyIcon color="info" />;
      default:
        return <HourglassEmptyIcon color="disabled" />;
    }
  };

  const getSegmentStatusColor = (segmentStatus: string): 'success' | 'error' | 'info' | 'default' => {
    switch (segmentStatus) {
      case 'completed':
        return 'success';
      case 'failed':
        return 'error';
      case 'generating_audio':
      case 'processing_audio':
        return 'info';
      default:
        return 'default';
    }
  };

  if (loading) {
    return <LinearProgress />;
  }

  if (error) {
    return (
      <Alert severity="error">
        Failed to load audio status: {error}
      </Alert>
    );
  }

  if (!status) {
    return null;
  }

  const completionPercentage = audioService.getCompletionPercentage(status);

  return (
    <Card>
      <CardContent>
        <Box sx={{ mb: 3 }}>
          <Typography variant="h6" gutterBottom>
            Episode Audio Status
          </Typography>
          <Chip label={status.status} color="primary" size="small" />
        </Box>

        {/* Overall Progress */}
        <Box sx={{ mb: 3 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
            <Typography variant="body2">Overall Progress</Typography>
            <Typography variant="body2">{completionPercentage}%</Typography>
          </Box>
          <LinearProgress variant="determinate" value={completionPercentage} />
        </Box>

        {/* Episode Audio Info */}
        {status.audioFilePath && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" gutterBottom>
              Final Audio
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Path: {status.audioFilePath}
            </Typography>
            {status.totalDurationSeconds && (
              <Typography variant="body2" color="text.secondary">
                Duration: {Math.floor(status.totalDurationSeconds / 60)}m {status.totalDurationSeconds % 60}s
              </Typography>
            )}
            {status.finalAudioUrl && (
              <Typography variant="body2">
                <a href={status.finalAudioUrl} target="_blank" rel="noopener noreferrer">
                  Download Audio
                </a>
              </Typography>
            )}
          </Box>
        )}

        {/* Segment Status List */}
        <Typography variant="subtitle2" gutterBottom>
          Segment Status ({status.segments.length} segments)
        </Typography>
        <List dense>
          {status.segments.map((segment: SegmentAudioStatus) => (
            <ListItem key={segment.segmentId}>
              <Box sx={{ mr: 2 }}>
                {getSegmentStatusIcon(segment.status)}
              </Box>
              <ListItemText
                primary={`Segment ${segment.segmentOrder}: ${segment.segmentType}`}
                secondary={
                  <>
                    {segment.durationSeconds && `Duration: ${segment.durationSeconds}s`}
                    {segment.audioFilePath && ` • Path: ${segment.audioFilePath}`}
                    {segment.errorMessage && (
                      <Typography color="error" variant="caption" display="block">
                        Error: {segment.errorMessage}
                      </Typography>
                    )}
                  </>
                }
              />
              <Chip
                label={segment.status}
                color={getSegmentStatusColor(segment.status)}
                size="small"
              />
            </ListItem>
          ))}
        </List>
      </CardContent>
    </Card>
  );
};
