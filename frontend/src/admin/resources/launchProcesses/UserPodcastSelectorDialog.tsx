/**
 * UserPodcastSelectorDialog - Elegant user/podcast selection for admin launch processes
 *
 * A split-panel dialog following the "Command Center" design system:
 * - Left panel: Users with active podcasts
 * - Right panel: Selected user's podcasts with episode counts
 * - Clean, data-focused aesthetic with emerald accents
 */

'use client';

import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Box,
  Typography,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  CircularProgress,
  IconButton,
  Chip,
  alpha,
} from '@mui/material';
import { useNotify } from 'react-admin';
import CloseIcon from '@mui/icons-material/Close';
import PersonIcon from '@mui/icons-material/Person';
import PodcastsIcon from '@mui/icons-material/Podcasts';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import { tokens } from '../../theme';

// Types
interface UserWithPodcasts {
  userId: number;
  firstName: string | null;
  lastName: string | null;
  email: string;
  activePodcastCount: number;
}

interface PodcastWithEpisodeCount {
  podcastId: number;
  title: string;
  episodeCount: number;
  isActive: boolean;
}

interface UserPodcastSelectorDialogProps {
  open: boolean;
  onClose: () => void;
  onSelect: (podcastId: number, podcastTitle: string) => void;
  title: string;
  actionLabel: string;
  showArticleLimit?: boolean;
  articleLimit?: number;
  onArticleLimitChange?: (limit: number) => void;
}

export const UserPodcastSelectorDialog: React.FC<UserPodcastSelectorDialogProps> = ({
  open,
  onClose,
  onSelect,
  title,
  actionLabel,
  showArticleLimit = false,
  articleLimit = 100,
  onArticleLimitChange,
}) => {
  const notify = useNotify();

  // State
  const [users, setUsers] = useState<UserWithPodcasts[]>([]);
  const [podcasts, setPodcasts] = useState<PodcastWithEpisodeCount[]>([]);
  const [selectedUser, setSelectedUser] = useState<UserWithPodcasts | null>(null);
  const [selectedPodcast, setSelectedPodcast] = useState<PodcastWithEpisodeCount | null>(null);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [loadingPodcasts, setLoadingPodcasts] = useState(false);
  const [localArticleLimit, setLocalArticleLimit] = useState(articleLimit);

  // Load users when dialog opens
  useEffect(() => {
    if (open) {
      loadUsers();
      // Reset state
      setSelectedUser(null);
      setSelectedPodcast(null);
      setPodcasts([]);
      setLocalArticleLimit(articleLimit);
    }
  }, [open, articleLimit]);

  // Load podcasts when user is selected
  useEffect(() => {
    if (selectedUser) {
      loadPodcasts(selectedUser.userId);
      setSelectedPodcast(null);
    }
  }, [selectedUser]);

  // F070: Authentication is handled via httpOnly session cookies
  const loadUsers = async () => {
    setLoadingUsers(true);
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/launch-processes/users-with-podcasts`, {
        credentials: 'include', // Send httpOnly session cookie
      });
      if (!response.ok) throw new Error('Failed to load users');
      const data = await response.json();
      setUsers(data);
    } catch (error) {
      notify('Failed to load users', { type: 'error' });
      console.error(error);
    } finally {
      setLoadingUsers(false);
    }
  };

  const loadPodcasts = async (userId: number) => {
    setLoadingPodcasts(true);
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/launch-processes/users/${userId}/podcasts`, {
        credentials: 'include', // Send httpOnly session cookie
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

  const handleUserClick = (user: UserWithPodcasts) => {
    setSelectedUser(user);
  };

  const handlePodcastClick = (podcast: PodcastWithEpisodeCount) => {
    setSelectedPodcast(podcast);
  };

  const handleLaunch = () => {
    if (selectedPodcast) {
      if (showArticleLimit && onArticleLimitChange) {
        onArticleLimitChange(localArticleLimit);
      }
      onSelect(selectedPodcast.podcastId, selectedPodcast.title);
    }
  };

  const formatUserName = (user: UserWithPodcasts) => {
    if (user.firstName && user.lastName) {
      return `${user.firstName} ${user.lastName}`;
    }
    if (user.firstName) return user.firstName;
    if (user.lastName) return user.lastName;
    return 'Unknown';
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="lg"
      fullWidth
      PaperProps={{
        sx: {
          minHeight: '70vh',
          maxHeight: '85vh',
          background: (theme) =>
            theme.palette.mode === 'dark'
              ? `linear-gradient(180deg, ${tokens.slate[900]} 0%, ${tokens.slate[950]} 100%)`
              : `linear-gradient(180deg, #ffffff 0%, ${tokens.slate[50]} 100%)`,
        },
      }}
    >
      {/* Header */}
      <DialogTitle
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: (theme) => `1px solid ${theme.palette.divider}`,
          pb: 2,
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box
            sx={{
              width: 40,
              height: 40,
              borderRadius: 2,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: `linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`,
              boxShadow: `0 4px 12px ${alpha(tokens.emerald[500], 0.3)}`,
            }}
          >
            <PlayArrowIcon sx={{ color: '#fff', fontSize: 24 }} />
          </Box>
          <Box>
            <Typography variant="h6" sx={{ fontWeight: 600, letterSpacing: '-0.02em' }}>
              {title}
            </Typography>
            <Typography
              variant="caption"
              sx={{
                color: 'text.secondary',
                fontFamily: '"JetBrains Mono", monospace',
                letterSpacing: '0.05em',
              }}
            >
              SELECT USER → PODCAST → LAUNCH
            </Typography>
          </Box>
        </Box>
        <IconButton onClick={onClose} size="small">
          <CloseIcon />
        </IconButton>
      </DialogTitle>

      <DialogContent sx={{ p: 0, display: 'flex', overflow: 'hidden' }}>
        {/* Left Panel - Users */}
        <Box
          sx={{
            width: '45%',
            borderRight: (theme) => `1px solid ${theme.palette.divider}`,
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
          }}
        >
          <Box
            sx={{
              p: 2,
              borderBottom: (theme) => `1px solid ${theme.palette.divider}`,
              display: 'flex',
              alignItems: 'center',
              gap: 1,
              bgcolor: (theme) =>
                theme.palette.mode === 'dark'
                  ? alpha(tokens.slate[800], 0.5)
                  : alpha(tokens.slate[100], 0.5),
            }}
          >
            <PersonIcon sx={{ color: 'text.secondary', fontSize: 20 }} />
            <Typography
              variant="subtitle2"
              sx={{
                fontFamily: '"JetBrains Mono", monospace',
                letterSpacing: '0.05em',
                textTransform: 'uppercase',
                fontSize: '0.7rem',
                color: 'text.secondary',
              }}
            >
              Active Users ({users.length})
            </Typography>
          </Box>

          <TableContainer sx={{ flex: 1, overflow: 'auto' }}>
            {loadingUsers ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', py: 8 }}>
                <CircularProgress size={32} />
              </Box>
            ) : users.length === 0 ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', py: 8 }}>
                <Typography color="text.secondary">No users with active podcasts</Typography>
              </Box>
            ) : (
              <Table size="small" stickyHeader>
                <TableHead>
                  <TableRow>
                    <TableCell>ID</TableCell>
                    <TableCell>Name</TableCell>
                    <TableCell>Email</TableCell>
                    <TableCell align="center">Podcasts</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {users.map((user) => (
                    <TableRow
                      key={user.userId}
                      hover
                      onClick={() => handleUserClick(user)}
                      selected={selectedUser?.userId === user.userId}
                      sx={{
                        cursor: 'pointer',
                        '&.Mui-selected': {
                          bgcolor: (theme) =>
                            theme.palette.mode === 'dark'
                              ? alpha(tokens.emerald[500], 0.15)
                              : alpha(tokens.emerald[500], 0.1),
                          '&:hover': {
                            bgcolor: (theme) =>
                              theme.palette.mode === 'dark'
                                ? alpha(tokens.emerald[500], 0.2)
                                : alpha(tokens.emerald[500], 0.15),
                          },
                        },
                      }}
                    >
                      <TableCell>
                        <Chip
                          label={user.userId}
                          size="small"
                          sx={{
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.7rem',
                            height: 22,
                          }}
                        />
                      </TableCell>
                      <TableCell sx={{ fontWeight: 500 }}>
                        {formatUserName(user)}
                      </TableCell>
                      <TableCell sx={{ fontSize: '0.85rem', color: 'text.secondary' }}>
                        {user.email}
                      </TableCell>
                      <TableCell align="center">
                        <Chip
                          label={user.activePodcastCount}
                          size="small"
                          color="primary"
                          sx={{
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.7rem',
                            height: 22,
                            minWidth: 28,
                          }}
                        />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </TableContainer>
        </Box>

        {/* Right Panel - Podcasts */}
        <Box
          sx={{
            width: '55%',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
          }}
        >
          <Box
            sx={{
              p: 2,
              borderBottom: (theme) => `1px solid ${theme.palette.divider}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              bgcolor: (theme) =>
                theme.palette.mode === 'dark'
                  ? alpha(tokens.slate[800], 0.5)
                  : alpha(tokens.slate[100], 0.5),
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <PodcastsIcon sx={{ color: 'text.secondary', fontSize: 20 }} />
              <Typography
                variant="subtitle2"
                sx={{
                  fontFamily: '"JetBrains Mono", monospace',
                  letterSpacing: '0.05em',
                  textTransform: 'uppercase',
                  fontSize: '0.7rem',
                  color: 'text.secondary',
                }}
              >
                {selectedUser
                  ? `Podcasts for ${formatUserName(selectedUser)} (${podcasts.length})`
                  : 'Select a user'}
              </Typography>
            </Box>
            {showArticleLimit && (
              <TextField
                label="Article Limit"
                type="number"
                size="small"
                value={localArticleLimit}
                onChange={(e) => setLocalArticleLimit(parseInt(e.target.value) || 100)}
                inputProps={{ min: 1, max: 1000 }}
                sx={{ width: 130 }}
              />
            )}
          </Box>

          <TableContainer sx={{ flex: 1, overflow: 'auto' }}>
            {!selectedUser ? (
              <Box
                sx={{
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center',
                  alignItems: 'center',
                  height: '100%',
                  py: 8,
                  gap: 1,
                }}
              >
                <PersonIcon sx={{ fontSize: 48, color: 'text.disabled' }} />
                <Typography color="text.secondary">Select a user to view their podcasts</Typography>
              </Box>
            ) : loadingPodcasts ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', py: 8 }}>
                <CircularProgress size={32} />
              </Box>
            ) : podcasts.length === 0 ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', py: 8 }}>
                <Typography color="text.secondary">No active podcasts for this user</Typography>
              </Box>
            ) : (
              <Table size="small" stickyHeader>
                <TableHead>
                  <TableRow>
                    <TableCell>ID</TableCell>
                    <TableCell>Podcast Name</TableCell>
                    <TableCell align="center">Episodes</TableCell>
                    <TableCell align="center">Status</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {podcasts.map((podcast) => (
                    <TableRow
                      key={podcast.podcastId}
                      hover
                      onClick={() => handlePodcastClick(podcast)}
                      selected={selectedPodcast?.podcastId === podcast.podcastId}
                      sx={{
                        cursor: 'pointer',
                        '&.Mui-selected': {
                          bgcolor: (theme) =>
                            theme.palette.mode === 'dark'
                              ? alpha(tokens.emerald[500], 0.15)
                              : alpha(tokens.emerald[500], 0.1),
                          '&:hover': {
                            bgcolor: (theme) =>
                              theme.palette.mode === 'dark'
                                ? alpha(tokens.emerald[500], 0.2)
                                : alpha(tokens.emerald[500], 0.15),
                          },
                        },
                      }}
                    >
                      <TableCell>
                        <Chip
                          label={podcast.podcastId}
                          size="small"
                          sx={{
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.7rem',
                            height: 22,
                          }}
                        />
                      </TableCell>
                      <TableCell sx={{ fontWeight: 500 }}>
                        {podcast.title}
                      </TableCell>
                      <TableCell align="center">
                        <Chip
                          label={podcast.episodeCount}
                          size="small"
                          variant="outlined"
                          sx={{
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.7rem',
                            height: 22,
                            minWidth: 36,
                          }}
                        />
                      </TableCell>
                      <TableCell align="center">
                        <Chip
                          label="Active"
                          size="small"
                          color="success"
                          sx={{
                            fontSize: '0.65rem',
                            height: 20,
                          }}
                        />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </TableContainer>
        </Box>
      </DialogContent>

      {/* Footer */}
      <DialogActions
        sx={{
          p: 2.5,
          borderTop: (theme) => `1px solid ${theme.palette.divider}`,
          gap: 1.5,
        }}
      >
        <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
          {selectedPodcast && (
            <>
              <Typography variant="body2" color="text.secondary">
                Selected:
              </Typography>
              <Chip
                label={`${selectedPodcast.title} (ID: ${selectedPodcast.podcastId})`}
                color="primary"
                variant="outlined"
                size="small"
                sx={{ fontWeight: 500 }}
              />
            </>
          )}
        </Box>
        <Button onClick={onClose} variant="outlined" color="inherit">
          Cancel
        </Button>
        <Button
          onClick={handleLaunch}
          variant="contained"
          color="primary"
          disabled={!selectedPodcast}
          startIcon={<PlayArrowIcon />}
          sx={{
            minWidth: 160,
            boxShadow: selectedPodcast ? `0 4px 12px ${alpha(tokens.emerald[500], 0.3)}` : 'none',
          }}
        >
          {actionLabel}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default UserPodcastSelectorDialog;
