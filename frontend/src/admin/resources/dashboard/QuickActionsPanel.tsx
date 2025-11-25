/**
 * Quick Actions Panel Component
 *
 * Refined action buttons with clean styling and modern interactions.
 * Provides quick access to common admin operations.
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
  Typography,
  alpha,
  useTheme,
} from '@mui/material';
import {
  RssFeed,
  Category,
  Queue as QueueIcon,
  Settings,
  ArrowForward,
} from '@mui/icons-material';
import { useNotify, useRedirect } from 'react-admin';
import { tokens } from '../../theme';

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

interface ActionButtonProps {
  label: string;
  description: string;
  icon: React.ReactNode;
  onClick: () => void;
  disabled?: boolean;
  loading?: boolean;
  variant?: 'primary' | 'secondary' | 'tertiary';
}

const ActionButton: React.FC<ActionButtonProps> = ({
  label,
  description,
  icon,
  onClick,
  disabled,
  loading,
  variant = 'secondary',
}) => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const getVariantStyles = () => {
    switch (variant) {
      case 'primary':
        return {
          background: `linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`,
          color: '#ffffff',
          border: 'none',
          '&:hover': {
            background: `linear-gradient(135deg, ${tokens.emerald[400]} 0%, ${tokens.emerald[500]} 100%)`,
            boxShadow: `0 4px 12px ${alpha(tokens.emerald[500], 0.3)}`,
          },
        };
      case 'secondary':
        return {
          background: isDark ? tokens.slate[800] : tokens.slate[100],
          color: isDark ? tokens.slate[100] : tokens.slate[900],
          border: `1px solid ${isDark ? tokens.slate[700] : tokens.slate[200]}`,
          '&:hover': {
            background: isDark ? tokens.slate[700] : tokens.slate[200],
            borderColor: isDark ? tokens.slate[600] : tokens.slate[300],
          },
        };
      case 'tertiary':
        return {
          background: 'transparent',
          color: isDark ? tokens.slate[300] : tokens.slate[700],
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          '&:hover': {
            background: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[100], 0.8),
            borderColor: isDark ? tokens.slate[700] : tokens.slate[300],
          },
        };
    }
  };

  return (
    <Button
      onClick={onClick}
      disabled={disabled || loading}
      fullWidth
      sx={{
        ...getVariantStyles(),
        borderRadius: 2,
        p: 2,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'flex-start',
        gap: 2,
        textAlign: 'left',
        textTransform: 'none',
        transition: 'all 0.2s ease',
        '&:disabled': {
          opacity: 0.6,
        },
      }}
    >
      <Box
        sx={{
          width: 40,
          height: 40,
          borderRadius: 2,
          backgroundColor: variant === 'primary' ? alpha('#ffffff', 0.15) : alpha(tokens.emerald[500], isDark ? 0.15 : 0.1),
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
        }}
      >
        {loading ? (
          <CircularProgress size={20} sx={{ color: variant === 'primary' ? '#ffffff' : tokens.emerald[500] }} />
        ) : (
          <Box sx={{ color: variant === 'primary' ? '#ffffff' : tokens.emerald[500], display: 'flex' }}>
            {icon}
          </Box>
        )}
      </Box>
      <Box sx={{ flexGrow: 1, minWidth: 0 }}>
        <Typography
          sx={{
            fontWeight: 600,
            fontSize: '0.875rem',
            lineHeight: 1.3,
          }}
        >
          {label}
        </Typography>
        <Typography
          sx={{
            fontSize: '0.75rem',
            color: variant === 'primary' ? alpha('#ffffff', 0.8) : isDark ? tokens.slate[400] : tokens.slate[500],
            lineHeight: 1.3,
          }}
        >
          {description}
        </Typography>
      </Box>
      <ArrowForward sx={{ fontSize: 18, opacity: 0.5, flexShrink: 0 }} />
    </Button>
  );
};

const QuickActionsPanel: React.FC<QuickActionsPanelProps> = ({ onActionComplete }) => {
  const [loading, setLoading] = useState<string | null>(null);
  const notify = useNotify();
  const redirect = useRedirect();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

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
      description: 'Fetch articles from RSS sources',
      icon: <RssFeed sx={{ fontSize: 20 }} />,
      onClick: handleOpenRssDialog,
      variant: 'primary' as const,
    },
    {
      label: 'Launch Classification',
      description: 'Classify unprocessed articles',
      icon: <Category sx={{ fontSize: 20 }} />,
      onClick: handleOpenClassDialog,
      variant: 'secondary' as const,
    },
    {
      label: 'View Task Queue',
      description: 'Monitor running processes',
      icon: <QueueIcon sx={{ fontSize: 20 }} />,
      onClick: () => redirect('/task-queue'),
      variant: 'tertiary' as const,
    },
    {
      label: 'System Settings',
      description: 'Configure LLM and system options',
      icon: <Settings sx={{ fontSize: 20 }} />,
      onClick: () => redirect('/llm-configs'),
      variant: 'tertiary' as const,
    },
  ];

  return (
    <>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
        {actions.map((action, index) => (
          <ActionButton
            key={index}
            label={action.label}
            description={action.description}
            icon={action.icon}
            onClick={action.onClick}
            disabled={loading !== null}
            loading={loading === (index === 0 ? 'rss-fetch' : index === 1 ? 'classification' : null)}
            variant={action.variant}
          />
        ))}
      </Box>

      {/* RSS Fetch Dialog */}
      <Dialog
        open={rssDialogOpen}
        onClose={() => setRssDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
            border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            borderRadius: 3,
          },
        }}
      >
        <DialogTitle
          sx={{
            borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            fontWeight: 600,
          }}
        >
          Launch RSS Feed Fetch
        </DialogTitle>
        <DialogContent sx={{ pt: 3 }}>
          {loadingSources ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
              <CircularProgress sx={{ color: tokens.emerald[500] }} />
            </Box>
          ) : (
            <FormControl fullWidth sx={{ mt: 1 }}>
              <InputLabel>Select RSS Sources (optional)</InputLabel>
              <Select
                multiple
                value={selectedSources}
                onChange={handleSourceChange}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {selected.map((id) => {
                      const source = rssSources.find((s) => s.rss_id === id);
                      return (
                        <Chip
                          key={id}
                          label={source?.rss_name || id}
                          size="small"
                          sx={{
                            backgroundColor: alpha(tokens.emerald[500], isDark ? 0.15 : 0.1),
                            color: tokens.emerald[isDark ? 400 : 600],
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.75rem',
                          }}
                        />
                      );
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
        <DialogActions sx={{ p: 3, borderTop: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}` }}>
          <Button onClick={() => setRssDialogOpen(false)} sx={{ color: isDark ? tokens.slate[400] : tokens.slate[600] }}>
            Cancel
          </Button>
          <Button
            onClick={() => handleLaunchRssFetch(false)}
            disabled={loading !== null || selectedSources.length === 0}
            variant="outlined"
            sx={{
              borderColor: tokens.emerald[500],
              color: tokens.emerald[500],
              '&:hover': {
                borderColor: tokens.emerald[400],
                backgroundColor: alpha(tokens.emerald[500], 0.1),
              },
            }}
          >
            Fetch Selected ({selectedSources.length})
          </Button>
          <Button
            onClick={() => handleLaunchRssFetch(true)}
            disabled={loading !== null}
            variant="contained"
            sx={{
              background: `linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`,
              '&:hover': {
                background: `linear-gradient(135deg, ${tokens.emerald[400]} 0%, ${tokens.emerald[500]} 100%)`,
              },
            }}
          >
            Fetch All Sources
          </Button>
        </DialogActions>
      </Dialog>

      {/* Classification Dialog */}
      <Dialog
        open={classDialogOpen}
        onClose={() => setClassDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
            border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            borderRadius: 3,
          },
        }}
      >
        <DialogTitle
          sx={{
            borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
            fontWeight: 600,
          }}
        >
          Launch Article Classification
        </DialogTitle>
        <DialogContent sx={{ pt: 3 }}>
          {loadingPodcasts ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
              <CircularProgress sx={{ color: tokens.emerald[500] }} />
            </Box>
          ) : (
            <>
              <FormControl fullWidth sx={{ mt: 1, mb: 3 }}>
                <InputLabel>Select Podcast</InputLabel>
                <Select value={selectedPodcast} onChange={(e) => setSelectedPodcast(e.target.value as number)}>
                  {podcasts.map((podcast) => (
                    <MenuItem key={podcast.podcast_id} value={podcast.podcast_id}>
                      {podcast.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <FormControl fullWidth>
                <InputLabel>Article Limit</InputLabel>
                <Select value={classLimit} onChange={(e) => setClassLimit(e.target.value as number)}>
                  <MenuItem value={50}>50 articles</MenuItem>
                  <MenuItem value={100}>100 articles</MenuItem>
                  <MenuItem value={200}>200 articles</MenuItem>
                  <MenuItem value={500}>500 articles</MenuItem>
                </Select>
              </FormControl>
            </>
          )}
        </DialogContent>
        <DialogActions sx={{ p: 3, borderTop: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}` }}>
          <Button onClick={() => setClassDialogOpen(false)} sx={{ color: isDark ? tokens.slate[400] : tokens.slate[600] }}>
            Cancel
          </Button>
          <Button
            onClick={handleLaunchClassification}
            disabled={loading !== null || selectedPodcast === ''}
            variant="contained"
            sx={{
              background: `linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`,
              '&:hover': {
                background: `linear-gradient(135deg, ${tokens.emerald[400]} 0%, ${tokens.emerald[500]} 100%)`,
              },
            }}
          >
            Launch Classification
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default QuickActionsPanel;
