/**
 * CasterShow - Elegant Caster Details View
 * ✅ UPDATED: Redesigned with card-based layout matching site aesthetic
 * Contract: api-contracts/v1/casters-api.yaml
 *
 * F105: Updated to display profilePic with fallback
 */

import React, { useState } from 'react';
import {
  Show,
  useRecordContext,
  EditButton,
  TopToolbar,
  ListButton,
  useNotify,
} from 'react-admin';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Chip,
  Grid,
  Divider,
  Avatar,
  IconButton,
  Tooltip,
  Paper,
  Stack,
} from '@mui/material';
import PersonIcon from '@mui/icons-material/Person';
import MicIcon from '@mui/icons-material/Mic';
import RecordVoiceOverIcon from '@mui/icons-material/RecordVoiceOver';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import StopIcon from '@mui/icons-material/Stop';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import LanguageIcon from '@mui/icons-material/Language';
import SpeedIcon from '@mui/icons-material/Speed';
import TuneIcon from '@mui/icons-material/Tune';
import PsychologyIcon from '@mui/icons-material/Psychology';
import WorkIcon from '@mui/icons-material/Work';
import { getCasterImageUrl } from '@/lib/utils/caster-image';

/**
 * Actions toolbar for show view
 */
const CasterShowActions = () => (
  <TopToolbar>
    <ListButton label="Back to List" />
    <EditButton label="Edit Caster" />
  </TopToolbar>
);

/**
 * Section header component
 */
const SectionHeader: React.FC<{ icon: React.ReactNode; title: string }> = ({ icon, title }) => (
  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
    <Box sx={{
      color: 'primary.main',
      display: 'flex',
      alignItems: 'center',
    }}>
      {icon}
    </Box>
    <Typography variant="h6" sx={{ fontWeight: 600, color: 'text.primary' }}>
      {title}
    </Typography>
  </Box>
);

/**
 * Info row component for displaying label-value pairs
 * Note: Using component="div" to allow nested block-level elements (Chip, Box)
 * without causing React hydration errors (div cannot be inside p)
 */
const InfoRow: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
  <Box sx={{ mb: 1.5 }}>
    <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 500, textTransform: 'uppercase', letterSpacing: 0.5 }}>
      {label}
    </Typography>
    <Typography variant="body1" component="div" sx={{ color: 'text.primary', mt: 0.25 }}>
      {value || '—'}
    </Typography>
  </Box>
);

/**
 * Voice preview button component
 *
 * F070: NextAuth.js Migration
 * Authentication is handled via httpOnly session cookies.
 */
const VoicePreviewButton: React.FC = () => {
  const record = useRecordContext();
  const notify = useNotify();
  const [playing, setPlaying] = useState(false);

  const handlePreview = async () => {
    if (!record) return;

    setPlaying(true);
    try {
      // Authentication is handled via httpOnly session cookie (F070)
      const response = await fetch('/api/v1/admin/casters/preview-voice', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // Send httpOnly session cookie
        body: JSON.stringify({
          voiceFilename: record.voiceFilename,
          text: `Hello, I'm ${record.casterName}, and this is what I sound like.`
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to generate voice preview');
      }

      const audioBlob = await response.blob();
      const audioUrl = URL.createObjectURL(audioBlob);
      const audio = new Audio(audioUrl);

      audio.onended = () => {
        setPlaying(false);
        URL.revokeObjectURL(audioUrl);
      };

      audio.onerror = () => {
        setPlaying(false);
        notify('Failed to play audio', { type: 'error' });
        URL.revokeObjectURL(audioUrl);
      };

      audio.play();
    } catch {
      setPlaying(false);
      notify('Failed to preview voice', { type: 'error' });
    }
  };

  return (
    <Tooltip title={playing ? 'Playing...' : 'Preview Voice'}>
      <IconButton
        onClick={handlePreview}
        disabled={playing}
        sx={{
          backgroundColor: 'primary.main',
          color: 'white',
          '&:hover': {
            backgroundColor: 'primary.dark',
          },
          '&.Mui-disabled': {
            backgroundColor: 'action.disabledBackground',
          },
        }}
      >
        {playing ? <StopIcon /> : <PlayArrowIcon />}
      </IconButton>
    </Tooltip>
  );
};

/**
 * Main caster details content component
 */
const CasterShowContent: React.FC = () => {
  const record = useRecordContext();
  const [imageError, setImageError] = useState(false);

  if (!record) return null;

  const roleColor = record.role === 'host' ? 'primary' : 'secondary';

  // F105: Get profile pic URL with fallback
  const avatarUrl = record.profilePic && !imageError
    ? getCasterImageUrl(record.profilePic)
    : null;

  return (
    <Box sx={{ p: 3 }}>
      {/* Header Section */}
      <Paper
        elevation={0}
        sx={{
          p: 3,
          mb: 3,
          background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.08) 0%, rgba(139, 92, 246, 0.08) 100%)',
          borderRadius: 2,
          border: '1px solid',
          borderColor: 'divider',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 3 }}>
          {/* F105: Display profile pic if available */}
          {avatarUrl ? (
            <Avatar
              src={avatarUrl}
              alt={record.casterName}
              sx={{
                width: 80,
                height: 80,
              }}
              imgProps={{
                onError: () => setImageError(true),
              }}
            />
          ) : (
            <Avatar
              sx={{
                width: 80,
                height: 80,
                backgroundColor: 'primary.main',
                fontSize: '2rem',
              }}
            >
              <PersonIcon sx={{ fontSize: '2.5rem' }} />
            </Avatar>
          )}

          <Box sx={{ flex: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 1 }}>
              <Typography variant="h4" sx={{ fontWeight: 700, color: 'text.primary' }}>
                {record.casterName}
              </Typography>
              <Chip
                label={record.role}
                color={roleColor}
                size="medium"
                sx={{ fontWeight: 600, textTransform: 'capitalize' }}
              />
              <Chip
                icon={record.isActive ? <CheckCircleIcon /> : <CancelIcon />}
                label={record.isActive ? 'Active' : 'Inactive'}
                color={record.isActive ? 'success' : 'default'}
                variant="outlined"
                size="medium"
              />
            </Box>

            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, color: 'text.secondary' }}>
              <Typography variant="body2">
                ID: {record.casterId}
              </Typography>
              <Typography variant="body2">•</Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                <LanguageIcon fontSize="small" />
                <Typography variant="body2">
                  {record.languageCode?.toUpperCase() || 'EN'}
                </Typography>
              </Box>
            </Box>
          </Box>

          <VoicePreviewButton />
        </Box>
      </Paper>

      <Grid container spacing={3}>
        {/* Voice Configuration Section */}
        <Grid size={{ xs: 12, md: 6 }}>
          <Card variant="outlined" sx={{ height: '100%' }}>
            <CardContent>
              <SectionHeader icon={<MicIcon />} title="Voice Configuration" />
              <Divider sx={{ mb: 2 }} />

              <Grid container spacing={2}>
                <Grid size={{ xs: 12 }}>
                  <InfoRow
                    label="Voice Provider"
                    value={record.voiceProvider || 'VibeVoice'}
                  />
                </Grid>
                <Grid size={{ xs: 12 }}>
                  <InfoRow
                    label="Voice File"
                    value={
                      <Chip
                        icon={<RecordVoiceOverIcon />}
                        label={record.voiceFilename || 'Not set'}
                        variant="outlined"
                        size="small"
                      />
                    }
                  />
                </Grid>
                <Grid size={{ xs: 6 }}>
                  <InfoRow
                    label="Speed"
                    value={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <SpeedIcon fontSize="small" color="action" />
                        <span>{record.voiceSpeed ?? 100}%</span>
                      </Box>
                    }
                  />
                </Grid>
                <Grid size={{ xs: 6 }}>
                  <InfoRow
                    label="Pitch"
                    value={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <TuneIcon fontSize="small" color="action" />
                        <span>{record.voicePitch ?? 100}%</span>
                      </Box>
                    }
                  />
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* Biography Section */}
        <Grid size={{ xs: 12, md: 6 }}>
          <Card variant="outlined" sx={{ height: '100%' }}>
            <CardContent>
              <SectionHeader icon={<PersonIcon />} title="Biography" />
              <Divider sx={{ mb: 2 }} />

              <Typography
                variant="body1"
                sx={{
                  color: 'text.primary',
                  lineHeight: 1.7,
                  whiteSpace: 'pre-wrap',
                }}
              >
                {record.casterBio || 'No biography available.'}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        {/* Personality Traits Section */}
        <Grid size={{ xs: 12, md: 6 }}>
          <Card variant="outlined" sx={{ height: '100%' }}>
            <CardContent>
              <SectionHeader icon={<PsychologyIcon />} title="Personality Traits" />
              <Divider sx={{ mb: 2 }} />

              <Typography
                variant="body1"
                sx={{
                  color: 'text.primary',
                  lineHeight: 1.7,
                  whiteSpace: 'pre-wrap',
                }}
              >
                {record.personalityTraits || 'No personality traits defined.'}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        {/* Expertise Areas Section */}
        <Grid size={{ xs: 12, md: 6 }}>
          <Card variant="outlined" sx={{ height: '100%' }}>
            <CardContent>
              <SectionHeader icon={<WorkIcon />} title="Expertise Areas" />
              <Divider sx={{ mb: 2 }} />

              {record.expertiseAreas && record.expertiseAreas.length > 0 ? (
                <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                  {record.expertiseAreas.map((area: string, index: number) => (
                    <Chip
                      key={index}
                      label={area}
                      color="primary"
                      variant="outlined"
                      size="small"
                      sx={{ mb: 1 }}
                    />
                  ))}
                </Stack>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  No expertise areas defined.
                </Typography>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

/**
 * Main CasterShow component
 */
export const CasterShow: React.FC = () => (
  <Show actions={<CasterShowActions />} title="Caster Details">
    <CasterShowContent />
  </Show>
);
