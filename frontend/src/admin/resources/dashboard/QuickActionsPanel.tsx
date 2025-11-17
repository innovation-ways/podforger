/**
 * Quick Actions Panel Component
 *
 * Provides 4 action buttons for common admin tasks:
 * - Launch RSS Fetch (with source selection dialog)
 * - Launch Classification (redirects to Launch Processes)
 * - View Task Queue
 * - System Settings
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React, { useState } from 'react';
import {
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Checkbox,
  ListItemText,
  Chip,
  SelectChangeEvent,
} from '@mui/material';
import { RssFeed, Category, Queue as QueueIcon, Settings } from '@mui/icons-material';
import { useNotify, useRedirect } from 'react-admin';

interface QuickActionsPanelProps {
  onActionComplete?: () => void;
}

interface RSSSource {
  rss_id: number;
  rss_name: string;
  feed_url: string;
}

interface Podcast {
  podcast_id: number;
  title: string;
}

const QuickActionsPanel: React.FC<QuickActionsPanelProps> = ({ onActionComplete }) => {
  const [loading, setLoading] = useState<string | null>(null);
  const notify = useNotify();
  const redirect = useRedirect();

  // RSS Fetch dialog state
  const [rssDialogOpen, setRssDialogOpen] = useState(false);
  const [rssSources, setRssSources] = useState<RSSSource[]>([]);
  const [selectedSources, setSelectedSources] = useState<number[]>([]);
  const [loadingSources, setLoadingSources] = useState(false);

  // Classification dialog state
  const [classDialogOpen, setClassDialogOpen] = useState(false);
  const [podcasts, setPodcasts] = useState<Podcast[]>([]);
  const [selectedPodcast, setSelectedPodcast] = useState<number | ''>('');
  const [classLimit, setClassLimit] = useState(100);
  const [loadingPodcasts, setLoadingPodcasts] = useState(false);

  // Open RSS Fetch dialog and load sources
  const handleOpenRssDialog = async () => {
    setRssDialogOpen(true);
    setLoadingSources(true);
    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/rss-sources', {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });
      if (!response.ok) throw new Error('Failed to load RSS sources');
      const data = await response.json();
      setRssSources(data);
    } catch (error) {
      notify('Failed to load RSS sources', { type: 'error' });
      console.error(error);
    } finally {
      setLoadingSources(false);
    }
  };

  // Launch RSS Fetch
  const handleLaunchRssFetch = async (fetchAll: boolean) => {
    if (!fetchAll && selectedSources.length === 0) {
      notify('Please select at least one RSS source', { type: 'warning' });
      return;
    }

    setLoading('rss-fetch');
    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/rss-fetch', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          sourceIds: fetchAll ? null : selectedSources,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch RSS fetch');

      const data = await response.json();
      notify(data.message || 'RSS fetch launched successfully', { type: 'success' });
      setRssDialogOpen(false);
      setSelectedSources([]);
      if (onActionComplete) {
        onActionComplete();
      }
    } catch (error) {
      notify('Failed to launch RSS fetch', { type: 'error' });
      console.error('RSS fetch error:', error);
    } finally {
      setLoading(null);
    }
  };

  const handleSourceChange = (event: SelectChangeEvent<number[]>) => {
    const value = event.target.value;
    setSelectedSources(typeof value === 'string' ? [] : value);
  };

  // Open Classification dialog and load podcasts
  const handleOpenClassDialog = async () => {
    setClassDialogOpen(true);
    setLoadingPodcasts(true);
    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/podcasts', {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });
      if (!response.ok) throw new Error('Failed to load podcasts');
      const data = await response.json();
      setPodcasts(data);
    } catch (error) {
      notify('Failed to load podcasts', { type: 'error' });
      console.error(error);
    } finally {
      setLoadingPodcasts(false);
    }
  };

  // Launch Classification
  const handleLaunchClassification = async () => {
    if (selectedPodcast === '') {
      notify('Please select a podcast', { type: 'warning' });
      return;
    }

    setLoading('classification');
    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/classify', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          podcast_id: selectedPodcast,
          limit: classLimit,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch classification');

      const data = await response.json();
      notify(data.message || 'Classification launched successfully', { type: 'success' });
      setClassDialogOpen(false);
      setSelectedPodcast('');
      if (onActionComplete) {
        onActionComplete();
      }
    } catch (error) {
      notify('Failed to launch classification', { type: 'error' });
      console.error('Classification error:', error);
    } finally {
      setLoading(null);
    }
  };

  const actions = [
    {
      label: 'Launch RSS Fetch',
      icon: <RssFeed />,
      color: 'primary' as const,
      onClick: handleOpenRssDialog,
    },
    {
      label: 'Launch Classification',
      icon: <Category />,
      color: 'secondary' as const,
      onClick: handleOpenClassDialog,
    },
    {
      label: 'View Task Queue',
      icon: <QueueIcon />,
      color: 'info' as const,
      onClick: () => redirect('/task-queue'),
    },
    {
      label: 'System Settings',
      icon: <Settings />,
      color: 'inherit' as const,
      onClick: () => redirect('/llm-configs'),
    },
  ];

  return (
    <>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        {actions.map((action, index) => (
          <Button
            key={index}
            variant="contained"
            color={action.color}
            startIcon={loading !== null ? <CircularProgress size={20} /> : action.icon}
            onClick={action.onClick}
            disabled={loading !== null}
            fullWidth
            sx={{ justifyContent: 'flex-start', p: 1.5 }}
          >
            {action.label}
          </Button>
        ))}
      </Box>

      {/* RSS Fetch Dialog */}
      <Dialog open={rssDialogOpen} onClose={() => setRssDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Launch RSS Feed Fetch</DialogTitle>
        <DialogContent>
          {loadingSources ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
              <CircularProgress />
            </Box>
          ) : (
            <FormControl fullWidth sx={{ mt: 2 }}>
              <InputLabel>Select RSS Sources (optional)</InputLabel>
              <Select
                multiple
                value={selectedSources}
                onChange={handleSourceChange}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {selected.map((id) => {
                      const source = rssSources.find((s) => s.rss_id === id);
                      return <Chip key={id} label={source?.rss_name || id} size="small" />;
                    })}
                  </Box>
                )}
              >
                {rssSources.map((source) => (
                  <MenuItem key={source.rss_id} value={source.rss_id}>
                    <Checkbox checked={selectedSources.indexOf(source.rss_id) > -1} />
                    <ListItemText primary={source.rss_name} secondary={source.feed_url} />
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRssDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={() => handleLaunchRssFetch(false)}
            disabled={loading !== null || selectedSources.length === 0}
            variant="contained"
            color="primary"
          >
            Fetch Selected ({selectedSources.length})
          </Button>
          <Button
            onClick={() => handleLaunchRssFetch(true)}
            disabled={loading !== null}
            variant="contained"
            color="secondary"
          >
            Fetch All Sources
          </Button>
        </DialogActions>
      </Dialog>

      {/* Classification Dialog */}
      <Dialog open={classDialogOpen} onClose={() => setClassDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Launch Article Classification</DialogTitle>
        <DialogContent>
          {loadingPodcasts ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
              <CircularProgress />
            </Box>
          ) : (
            <>
              <FormControl fullWidth sx={{ mt: 2, mb: 2 }}>
                <InputLabel>Select Podcast</InputLabel>
                <Select
                  value={selectedPodcast}
                  onChange={(e) => setSelectedPodcast(e.target.value as number)}
                >
                  {podcasts.map((podcast) => (
                    <MenuItem key={podcast.podcast_id} value={podcast.podcast_id}>
                      {podcast.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <FormControl fullWidth>
                <InputLabel>Article Limit</InputLabel>
                <Select
                  value={classLimit}
                  onChange={(e) => setClassLimit(e.target.value as number)}
                >
                  <MenuItem value={50}>50 articles</MenuItem>
                  <MenuItem value={100}>100 articles</MenuItem>
                  <MenuItem value={200}>200 articles</MenuItem>
                  <MenuItem value={500}>500 articles</MenuItem>
                </Select>
              </FormControl>
            </>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setClassDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleLaunchClassification}
            disabled={loading !== null || selectedPodcast === ''}
            variant="contained"
            color="primary"
          >
            Launch Classification
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default QuickActionsPanel;
