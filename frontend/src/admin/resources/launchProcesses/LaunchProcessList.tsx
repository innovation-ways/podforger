/**
 * Launch Process - Main interface for launching tasks
 * Provides three sections: RSS Feed Retrieval, Classification, Episode Generation
 */

'use client';

import React, { useState } from 'react';
import {
  Card,
  CardContent,
  Button,
  Typography,
  Box,
  CircularProgress,
  Alert,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Checkbox,
  ListItemText,
  SelectChangeEvent,
  Chip,
} from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import RssFeedIcon from '@mui/icons-material/RssFeed';
import CategoryIcon from '@mui/icons-material/Category';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';

import { components } from '@/src/types/api/admin.generated';

type RSSSource = components['schemas']['RssSourceInfo'];
type Podcast = components['schemas']['PodcastInfo'];

export const LaunchProcessList = () => {
  const dataProvider = useDataProvider();
  const notify = useNotify();

  // RSS Feed State
  const [rssSources, setRssSources] = useState<RSSSource[]>([]);
  const [selectedSources, setSelectedSources] = useState<number[]>([]);
  const [loadingRSS, setLoadingRSS] = useState(false);
  const [fetchingRSS, setFetchingRSS] = useState(false);

  // Classification State
  const [podcasts, setPodcasts] = useState<Podcast[]>([]);
  const [selectedPodcastClass, setSelectedPodcastClass] = useState<number | ''>('');
  const [classLimit, setClassLimit] = useState(100);
  const [loadingPodcasts, setLoadingPodcasts] = useState(false);
  const [classifying, setClassifying] = useState(false);

  // Episode Generation State
  const [selectedPodcastEpisode, setSelectedPodcastEpisode] = useState<number | ''>('');
  const [episodeDate, setEpisodeDate] = useState<Date | null>(new Date());
  const [generatingEpisode, setGeneratingEpisode] = useState(false);

  // Load RSS Sources
  const loadRSSSources = async () => {
    setLoadingRSS(true);
    try {
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/rss-sources', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });
      if (!response.ok) throw new Error('Failed to load RSS sources');
      const data = await response.json();
      setRssSources(data);
    } catch (error) {
      notify('Failed to load RSS sources', { type: 'error' });
      console.error(error);
    } finally {
      setLoadingRSS(false);
    }
  };

  // Load Podcasts
  const loadPodcasts = async () => {
    setLoadingPodcasts(true);
    try {
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/podcasts', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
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

  // Launch RSS Feed Retrieval
  const handleLaunchRSSFetch = async (fetchAll: boolean) => {
    if (!fetchAll && selectedSources.length === 0) {
      notify('Please select at least one RSS source', { type: 'warning' });
      return;
    }

    setFetchingRSS(true);
    try {
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/rss-fetch', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          sourceIds: fetchAll ? null : selectedSources,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch RSS fetch');

      const data = await response.json();
      notify(data.message, { type: 'success' });
      setSelectedSources([]);
    } catch (error) {
      notify('Failed to launch RSS fetch', { type: 'error' });
      console.error(error);
    } finally {
      setFetchingRSS(false);
    }
  };

  // Launch Classification
  const handleLaunchClassification = async () => {
    if (selectedPodcastClass === '') {
      notify('Please select a podcast', { type: 'warning' });
      return;
    }

    setClassifying(true);
    try {
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/classify', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          podcastId: selectedPodcastClass,
          limit: classLimit,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch classification');

      const data = await response.json();
      notify(data.message, { type: 'success' });
      setSelectedPodcastClass('');
    } catch (error) {
      notify('Failed to launch classification', { type: 'error' });
      console.error(error);
    } finally {
      setClassifying(false);
    }
  };

  // Launch Episode Generation
  const handleLaunchEpisodeGeneration = async () => {
    if (selectedPodcastEpisode === '') {
      notify('Please select a podcast', { type: 'warning' });
      return;
    }
    if (!episodeDate) {
      notify('Please select a date', { type: 'warning' });
      return;
    }

    setGeneratingEpisode(true);
    try {
      const formattedDate = episodeDate.toISOString().split('T')[0];
      const response = await fetch('http://localhost:8000/api/v1/admin/launch-processes/generate-episode', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          podcastId: selectedPodcastEpisode,
          date: formattedDate,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch episode generation');

      const data = await response.json();
      notify(data.message, { type: 'success' });
      setSelectedPodcastEpisode('');
      setEpisodeDate(new Date());
    } catch (error) {
      notify('Failed to launch episode generation', { type: 'error' });
      console.error(error);
    } finally {
      setGeneratingEpisode(false);
    }
  };

  // Handle multi-select change
  const handleSourceChange = (event: SelectChangeEvent<number[]>) => {
    const value = event.target.value;
    setSelectedSources(typeof value === 'string' ? [] : value);
  };

  return (
    <Box sx={{ padding: 3 }}>
      <Typography variant="h4" gutterBottom>
        Launch Processes
      </Typography>
      <Typography variant="body2" color="textSecondary" gutterBottom sx={{ mb: 3 }}>
        Manually trigger RSS feed retrieval, article classification, and episode generation
      </Typography>

      {/* RSS Feed Retrieval Section */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
            <RssFeedIcon sx={{ mr: 1, color: 'primary.main' }} />
            <Typography variant="h6">Launch RSS Feed Retrieval</Typography>
          </Box>

          {rssSources.length === 0 && (
            <Button
              variant="outlined"
              onClick={loadRSSSources}
              disabled={loadingRSS}
              startIcon={loadingRSS ? <CircularProgress size={20} /> : null}
            >
              {loadingRSS ? 'Loading...' : 'Load RSS Sources'}
            </Button>
          )}

          {rssSources.length > 0 && (
            <>
              <FormControl fullWidth sx={{ mb: 2 }}>
                <InputLabel>Select RSS Sources</InputLabel>
                <Select
                  multiple
                  value={selectedSources}
                  onChange={handleSourceChange}
                  renderValue={(selected) => (
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                      {selected.map((id) => {
                        const source = rssSources.find((s) => s.rssId === id);
                        return <Chip key={id} label={source?.rssName || id} size="small" />;
                      })}
                    </Box>
                  )}
                >
                  {rssSources.map((source) => (
                    <MenuItem key={source.rssId} value={source.rssId}>
                      <Checkbox checked={selectedSources.indexOf(source.rssId) > -1} />
                      <ListItemText primary={source.rssName} secondary={source.feedUrl} />
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <Box sx={{ display: 'flex', gap: 2 }}>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={() => handleLaunchRSSFetch(false)}
                  disabled={fetchingRSS || selectedSources.length === 0}
                  startIcon={fetchingRSS ? <CircularProgress size={20} /> : <PlayArrowIcon />}
                >
                  Fetch Selected ({selectedSources.length})
                </Button>
                <Button
                  variant="contained"
                  color="secondary"
                  onClick={() => handleLaunchRSSFetch(true)}
                  disabled={fetchingRSS}
                  startIcon={fetchingRSS ? <CircularProgress size={20} /> : <PlayArrowIcon />}
                >
                  Fetch All Active Sources
                </Button>
              </Box>
            </>
          )}
        </CardContent>
      </Card>

      {/* Classification Section */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
            <CategoryIcon sx={{ mr: 1, color: 'primary.main' }} />
            <Typography variant="h6">Launch RSS Classification</Typography>
          </Box>

          {podcasts.length === 0 && (
            <Button
              variant="outlined"
              onClick={loadPodcasts}
              disabled={loadingPodcasts}
              startIcon={loadingPodcasts ? <CircularProgress size={20} /> : null}
            >
              {loadingPodcasts ? 'Loading...' : 'Load Podcasts'}
            </Button>
          )}

          {podcasts.length > 0 && (
            <>
              <FormControl fullWidth sx={{ mb: 2 }}>
                <InputLabel>Select Podcast</InputLabel>
                <Select
                  value={selectedPodcastClass}
                  onChange={(e) => setSelectedPodcastClass(e.target.value as number)}
                >
                  {podcasts.map((podcast) => (
                    <MenuItem key={podcast.podcastId} value={podcast.podcastId}>
                      {podcast.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <TextField
                label="Article Limit"
                type="number"
                value={classLimit}
                onChange={(e) => setClassLimit(parseInt(e.target.value))}
                fullWidth
                sx={{ mb: 2 }}
                inputProps={{ min: 1, max: 1000 }}
              />

              <Button
                variant="contained"
                color="primary"
                onClick={handleLaunchClassification}
                disabled={classifying || selectedPodcastClass === ''}
                startIcon={classifying ? <CircularProgress size={20} /> : <PlayArrowIcon />}
              >
                Launch Classification
              </Button>
            </>
          )}
        </CardContent>
      </Card>

      {/* Episode Generation Section */}
      <Card>
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
            <PlayArrowIcon sx={{ mr: 1, color: 'primary.main' }} />
            <Typography variant="h6">Launch Episode Generation</Typography>
          </Box>

          {podcasts.length === 0 && (
            <Button
              variant="outlined"
              onClick={loadPodcasts}
              disabled={loadingPodcasts}
              startIcon={loadingPodcasts ? <CircularProgress size={20} /> : null}
            >
              {loadingPodcasts ? 'Loading...' : 'Load Podcasts'}
            </Button>
          )}

          {podcasts.length > 0 && (
            <>
              <FormControl fullWidth sx={{ mb: 2 }}>
                <InputLabel>Select Podcast</InputLabel>
                <Select
                  value={selectedPodcastEpisode}
                  onChange={(e) => setSelectedPodcastEpisode(e.target.value as number)}
                >
                  {podcasts.map((podcast) => (
                    <MenuItem key={podcast.podcastId} value={podcast.podcastId}>
                      {podcast.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  label="Episode Date"
                  value={episodeDate}
                  onChange={(newValue) => setEpisodeDate(newValue)}
                  slotProps={{
                    textField: {
                      fullWidth: true,
                      sx: { mb: 2 },
                    },
                  }}
                />
              </LocalizationProvider>

              <Button
                variant="contained"
                color="primary"
                onClick={handleLaunchEpisodeGeneration}
                disabled={generatingEpisode || selectedPodcastEpisode === '' || !episodeDate}
                startIcon={generatingEpisode ? <CircularProgress size={20} /> : <PlayArrowIcon />}
              >
                Generate Episode
              </Button>
            </>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};
