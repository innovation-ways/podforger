import React, { useState } from 'react';
import {
  Button,
  useDataProvider,
  useNotify,
  useRefresh,
  useRecordContext,
} from 'react-admin';
import { ContentCopy } from '@mui/icons-material';

interface PodcastDuplicateButtonProps {
  record?: { id: number; title: string };
}

/**
 * Button to duplicate a podcast with all relations
 */
export const PodcastDuplicateButton: React.FC<PodcastDuplicateButtonProps> = ({ record: propRecord }) => {
  const contextRecord = useRecordContext();
  const record = propRecord || contextRecord;

  const dataProvider = useDataProvider();
  const notify = useNotify();
  const refresh = useRefresh();
  const [loading, setLoading] = useState(false);

  if (!record) return null;

  const handleDuplicate = async () => {
    try {
      setLoading(true);

      // Call duplicate endpoint
      const response = await dataProvider.create(
        `admin/podcasts/${record.id}/duplicate`,
        { data: {} }
      );

      notify(`Podcast "${record.title}" duplicated successfully as "${response.data.title}"`, {
        type: 'success',
      });

      // Refresh list to show new podcast
      refresh();
    } catch (error: any) {
      notify(
        `Failed to duplicate podcast: ${error.message || 'Unknown error'}`,
        { type: 'error' }
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      label="Duplicate"
      onClick={handleDuplicate}
      disabled={loading}
      startIcon={<ContentCopy />}
      sx={{
        color: 'primary.main',
        '&:hover': {
          backgroundColor: 'primary.light',
        }
      }}
    />
  );
};
