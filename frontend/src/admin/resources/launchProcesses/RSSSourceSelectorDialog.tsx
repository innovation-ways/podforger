/**
 * RSSSourceSelectorDialog - Elegant RSS source selection for admin launch processes
 *
 * A single-panel dialog following the "Command Center" design system:
 * - Clean data table with multi-select checkboxes
 * - Action buttons for fetch selected or fetch all
 * - Consistent styling with UserPodcastSelectorDialog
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
  CircularProgress,
  IconButton,
  Chip,
  Checkbox,
  alpha,
  Tooltip,
  Divider,
} from '@mui/material';
import { useNotify } from 'react-admin';
import CloseIcon from '@mui/icons-material/Close';
import RssFeedIcon from '@mui/icons-material/RssFeed';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import SelectAllIcon from '@mui/icons-material/SelectAll';
import DeselectIcon from '@mui/icons-material/Deselect';
import LinkIcon from '@mui/icons-material/Link';
import { tokens } from '../../theme';

// Types
interface RSSSource {
  rssId: number;
  rssName: string;
  feedUrl: string;
  isActive: boolean;
}

interface RSSSourceSelectorDialogProps {
  open: boolean;
  onClose: () => void;
  onFetch: (sourceIds: number[] | null, sourceCount: number) => void;
}

export const RSSSourceSelectorDialog: React.FC<RSSSourceSelectorDialogProps> = ({
  open,
  onClose,
  onFetch,
}) => {
  const notify = useNotify();

  // State
  const [sources, setSources] = useState<RSSSource[]>([]);
  const [selectedSourceIds, setSelectedSourceIds] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(false);

  // Load sources when dialog opens
  useEffect(() => {
    if (open) {
      loadSources();
      setSelectedSourceIds(new Set());
    }
  }, [open]);

  // F070: Authentication is handled via httpOnly session cookies
  const loadSources = async () => {
    setLoading(true);
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/launch-processes/rss-sources`, {
        credentials: 'include', // Send httpOnly session cookie
      });
      if (!response.ok) throw new Error('Failed to load RSS sources');
      const data = await response.json();
      setSources(data);
    } catch (error) {
      notify('Failed to load RSS sources', { type: 'error' });
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleToggleSource = (sourceId: number) => {
    const newSelected = new Set(selectedSourceIds);
    if (newSelected.has(sourceId)) {
      newSelected.delete(sourceId);
    } else {
      newSelected.add(sourceId);
    }
    setSelectedSourceIds(newSelected);
  };

  const handleSelectAll = () => {
    if (selectedSourceIds.size === sources.length) {
      setSelectedSourceIds(new Set());
    } else {
      setSelectedSourceIds(new Set(sources.map(s => s.rssId)));
    }
  };

  const handleFetchSelected = () => {
    const selectedIds = Array.from(selectedSourceIds);
    onFetch(selectedIds, selectedIds.length);
  };

  const handleFetchAll = () => {
    onFetch(null, sources.length);
  };

  const allSelected = sources.length > 0 && selectedSourceIds.size === sources.length;
  const someSelected = selectedSourceIds.size > 0 && selectedSourceIds.size < sources.length;

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          minHeight: '60vh',
          maxHeight: '80vh',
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
              background: `linear-gradient(135deg, ${tokens.sky[500]} 0%, ${tokens.sky[600]} 100%)`,
              boxShadow: `0 4px 12px ${alpha(tokens.sky[500], 0.3)}`,
            }}
          >
            <RssFeedIcon sx={{ color: '#fff', fontSize: 24 }} />
          </Box>
          <Box>
            <Typography variant="h6" sx={{ fontWeight: 600, letterSpacing: '-0.02em' }}>
              Launch RSS Feed Retrieval
            </Typography>
            <Typography
              variant="caption"
              sx={{
                color: 'text.secondary',
                fontFamily: '"JetBrains Mono", monospace',
                letterSpacing: '0.05em',
              }}
            >
              SELECT SOURCES → FETCH
            </Typography>
          </Box>
        </Box>
        <IconButton onClick={onClose} size="small">
          <CloseIcon />
        </IconButton>
      </DialogTitle>

      <DialogContent sx={{ p: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Toolbar */}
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
            <RssFeedIcon sx={{ color: 'text.secondary', fontSize: 20 }} />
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
              Active RSS Sources ({sources.length})
            </Typography>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Tooltip title={allSelected ? 'Deselect All' : 'Select All'}>
              <IconButton
                size="small"
                onClick={handleSelectAll}
                sx={{
                  color: allSelected ? tokens.sky[500] : 'text.secondary',
                }}
              >
                {allSelected ? <DeselectIcon /> : <SelectAllIcon />}
              </IconButton>
            </Tooltip>
            {selectedSourceIds.size > 0 && (
              <Chip
                label={`${selectedSourceIds.size} selected`}
                size="small"
                color="primary"
                sx={{
                  fontFamily: '"JetBrains Mono", monospace',
                  fontSize: '0.7rem',
                }}
              />
            )}
          </Box>
        </Box>

        {/* Table */}
        <TableContainer sx={{ flex: 1, overflow: 'auto' }}>
          {loading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', py: 8 }}>
              <CircularProgress size={32} />
            </Box>
          ) : sources.length === 0 ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', py: 8 }}>
              <Typography color="text.secondary">No active RSS sources found</Typography>
            </Box>
          ) : (
            <Table size="small" stickyHeader>
              <TableHead>
                <TableRow>
                  <TableCell padding="checkbox">
                    <Checkbox
                      indeterminate={someSelected}
                      checked={allSelected}
                      onChange={handleSelectAll}
                      sx={{
                        color: tokens.slate[500],
                        '&.Mui-checked': { color: tokens.sky[500] },
                        '&.MuiCheckbox-indeterminate': { color: tokens.sky[500] },
                      }}
                    />
                  </TableCell>
                  <TableCell>ID</TableCell>
                  <TableCell>Source Name</TableCell>
                  <TableCell>Feed URL</TableCell>
                  <TableCell align="center">Status</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {sources.map((source) => {
                  const isSelected = selectedSourceIds.has(source.rssId);
                  return (
                    <TableRow
                      key={source.rssId}
                      hover
                      onClick={() => handleToggleSource(source.rssId)}
                      selected={isSelected}
                      sx={{
                        cursor: 'pointer',
                        '&.Mui-selected': {
                          bgcolor: (theme) =>
                            theme.palette.mode === 'dark'
                              ? alpha(tokens.sky[500], 0.15)
                              : alpha(tokens.sky[500], 0.1),
                          '&:hover': {
                            bgcolor: (theme) =>
                              theme.palette.mode === 'dark'
                                ? alpha(tokens.sky[500], 0.2)
                                : alpha(tokens.sky[500], 0.15),
                          },
                        },
                      }}
                    >
                      <TableCell padding="checkbox">
                        <Checkbox
                          checked={isSelected}
                          sx={{
                            color: tokens.slate[500],
                            '&.Mui-checked': { color: tokens.sky[500] },
                          }}
                        />
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={source.rssId}
                          size="small"
                          sx={{
                            fontFamily: '"JetBrains Mono", monospace',
                            fontSize: '0.7rem',
                            height: 22,
                          }}
                        />
                      </TableCell>
                      <TableCell sx={{ fontWeight: 500 }}>
                        {source.rssName}
                      </TableCell>
                      <TableCell>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                          <LinkIcon sx={{ fontSize: 14, color: 'text.secondary' }} />
                          <Typography
                            sx={{
                              fontSize: '0.8rem',
                              color: 'text.secondary',
                              fontFamily: '"JetBrains Mono", monospace',
                              maxWidth: 300,
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                              whiteSpace: 'nowrap',
                            }}
                          >
                            {source.feedUrl}
                          </Typography>
                        </Box>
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
                  );
                })}
              </TableBody>
            </Table>
          )}
        </TableContainer>
      </DialogContent>

      {/* Footer */}
      <DialogActions
        sx={{
          p: 2.5,
          borderTop: (theme) => `1px solid ${theme.palette.divider}`,
          gap: 1.5,
          flexWrap: 'wrap',
        }}
      >
        <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
          {selectedSourceIds.size > 0 && (
            <>
              <Typography variant="body2" color="text.secondary">
                Selected:
              </Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', maxWidth: '50%' }}>
                {Array.from(selectedSourceIds).slice(0, 3).map((id) => {
                  const source = sources.find(s => s.rssId === id);
                  return (
                    <Chip
                      key={id}
                      label={source?.rssName || id}
                      size="small"
                      variant="outlined"
                      color="primary"
                      sx={{ fontSize: '0.7rem' }}
                    />
                  );
                })}
                {selectedSourceIds.size > 3 && (
                  <Chip
                    label={`+${selectedSourceIds.size - 3} more`}
                    size="small"
                    variant="outlined"
                    sx={{ fontSize: '0.7rem' }}
                  />
                )}
              </Box>
            </>
          )}
        </Box>
        <Button onClick={onClose} variant="outlined" color="inherit">
          Cancel
        </Button>
        <Divider orientation="vertical" flexItem sx={{ mx: 0.5 }} />
        <Button
          onClick={handleFetchSelected}
          variant="contained"
          color="primary"
          disabled={selectedSourceIds.size === 0}
          startIcon={<PlayArrowIcon />}
          sx={{
            minWidth: 140,
            boxShadow: selectedSourceIds.size > 0 ? `0 4px 12px ${alpha(tokens.emerald[500], 0.3)}` : 'none',
          }}
        >
          Fetch Selected ({selectedSourceIds.size})
        </Button>
        <Button
          onClick={handleFetchAll}
          variant="contained"
          color="secondary"
          disabled={sources.length === 0}
          startIcon={<PlayArrowIcon />}
          sx={{
            minWidth: 120,
            background: `linear-gradient(135deg, ${tokens.sky[500]} 0%, ${tokens.sky[600]} 100%)`,
            '&:hover': {
              background: `linear-gradient(135deg, ${tokens.sky[400]} 0%, ${tokens.sky[500]} 100%)`,
            },
            boxShadow: sources.length > 0 ? `0 4px 12px ${alpha(tokens.sky[500], 0.3)}` : 'none',
          }}
        >
          Fetch All ({sources.length})
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default RSSSourceSelectorDialog;
