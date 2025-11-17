import React from 'react';
import { useRecordContext } from 'react-admin';
import { Box, Typography, Chip, Grid } from '@mui/material';
import { SegmentMix, SegmentConfig } from '../types';

interface SegmentMixDisplayProps {
  source: string;
}

/**
 * Display segment mix configuration (read-only)
 */
export const SegmentMixDisplay: React.FC<SegmentMixDisplayProps> = ({ source }) => {
  const record = useRecordContext();

  if (!record || !record[source]) {
    return (
      <Box sx={{ my: 2 }}>
        <Typography variant="body2" color="text.secondary">
          No segment mix configured
        </Typography>
      </Box>
    );
  }

  const segmentMix: SegmentMix = record[source];

  const getSegmentDuration = (config: SegmentConfig): number => {
    return config.estimatedMinutes || config.targetMinutes || 0;
  };

  const segmentEntries = Object.entries(segmentMix.segments);
  const includedSegments = segmentEntries.filter(([_, config]) => config.included);

  return (
    <Box sx={{ my: 2 }}>
      <Typography variant="subtitle2" gutterBottom>
        Segment Mix
      </Typography>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        Total Duration: {segmentMix.totalDurationMinutes} minutes
      </Typography>

      <Grid container spacing={1} sx={{ mt: 1 }}>
        {includedSegments.map(([segmentName, config]) => {
          const duration = getSegmentDuration(config);
          const percentage = Math.round((duration / segmentMix.totalDurationMinutes) * 100);

          return (
            <Grid key={segmentName}>
              <Chip
                label={`${segmentName}: ${duration}min (${percentage}%)`}
                size="small"
                color="primary"
                variant="outlined"
                sx={{ textTransform: 'capitalize' }}
              />
            </Grid>
          );
        })}
      </Grid>

      <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
        To modify segment mix, use the Podcast Wizard
      </Typography>
    </Box>
  );
};
