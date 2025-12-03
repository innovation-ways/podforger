import { Button } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import StopIcon from '@mui/icons-material/Stop';
import { useState } from 'react';
import { useRecordContext, useNotify } from 'react-admin';

/**
 * ✅ UPDATED: Using camelCase field names from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 *
 * F070: NextAuth.js Migration
 * Authentication is handled via httpOnly session cookies.
 */
export const VoicePreviewField = ({ source }: { source: string; label?: string }) => {
  const record = useRecordContext();
  const notify = useNotify();
  const [playing, setPlaying] = useState(false);

  const handlePreview = async () => {
    if (!record) return;

    setPlaying(true);
    try {
      // Call backend API to generate and play sample
      // Authentication is handled via httpOnly session cookie (F070)
      const response = await fetch('/api/v1/admin/casters/preview-voice', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // Send httpOnly session cookie
        body: JSON.stringify({
          voiceFilename: record[source],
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
    <Button
      startIcon={playing ? <StopIcon /> : <PlayArrowIcon />}
      onClick={handlePreview}
      disabled={playing}
      size="small"
      variant="outlined"
    >
      {playing ? 'Playing...' : 'Preview'}
    </Button>
  );
};
