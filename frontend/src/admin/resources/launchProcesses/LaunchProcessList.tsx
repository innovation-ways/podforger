/**
 * Launch Processes - Command Center Interface
 *
 * Three action cards for launching admin tasks:
 * - RSS Feed Retrieval
 * - Article Classification
 * - Episode Generation
 *
 * Each card is fully clickable and opens its respective dialog.
 * Design: Bold, utilitarian aesthetic with emerald/sky accents.
 *
 * @version 2.0.0 - Redesigned with clickable cards
 */

'use client';

import React, { useState } from 'react';
import {
  Card,
  CardContent,
  Typography,
  Box,
  CircularProgress,
  alpha,
} from '@mui/material';
import { useNotify } from 'react-admin';
import RssFeedIcon from '@mui/icons-material/RssFeed';
import CategoryIcon from '@mui/icons-material/Category';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { tokens } from '../../theme';

import { UserPodcastSelectorDialog } from './UserPodcastSelectorDialog';
import { RSSSourceSelectorDialog } from './RSSSourceSelectorDialog';

// Action Card Component
interface ActionCardProps {
  icon: React.ReactNode;
  iconColor: string;
  iconBgGradient: string;
  title: string;
  description: string;
  subtext: string;
  onClick: () => void;
  disabled?: boolean;
  loading?: boolean;
}

const ActionCard: React.FC<ActionCardProps> = ({
  icon,
  iconColor,
  iconBgGradient,
  title,
  description,
  subtext,
  onClick,
  disabled = false,
  loading = false,
}) => {
  return (
    <Card
      onClick={disabled ? undefined : onClick}
      sx={{
        cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.6 : 1,
        position: 'relative',
        overflow: 'hidden',
        transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
        transform: 'translateY(0)',
        '&:hover': {
          transform: disabled ? 'none' : 'translateY(-4px)',
          boxShadow: disabled
            ? 'none'
            : (theme) =>
                theme.palette.mode === 'dark'
                  ? `0 12px 40px ${alpha(tokens.slate[950], 0.5)}, 0 0 0 1px ${alpha(iconColor, 0.3)}`
                  : `0 12px 40px ${alpha(tokens.slate[900], 0.15)}, 0 0 0 1px ${alpha(iconColor, 0.2)}`,
          '& .action-arrow': {
            transform: 'translateX(4px)',
            opacity: 1,
          },
          '& .icon-container': {
            transform: 'scale(1.05)',
          },
          '& .card-glow': {
            opacity: 1,
          },
        },
        '&:active': {
          transform: disabled ? 'none' : 'translateY(-2px) scale(0.99)',
        },
      }}
    >
      {/* Background glow effect on hover */}
      <Box
        className="card-glow"
        sx={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: '100%',
          background: (theme) =>
            theme.palette.mode === 'dark'
              ? `linear-gradient(135deg, ${alpha(iconColor, 0.08)} 0%, transparent 60%)`
              : `linear-gradient(135deg, ${alpha(iconColor, 0.06)} 0%, transparent 60%)`,
          opacity: 0,
          transition: 'opacity 0.3s ease',
          pointerEvents: 'none',
        }}
      />

      <CardContent sx={{ p: 3, position: 'relative' }}>
        <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 2.5 }}>
          {/* Icon Container */}
          <Box
            className="icon-container"
            sx={{
              width: 56,
              height: 56,
              borderRadius: 3,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: iconBgGradient,
              boxShadow: `0 8px 24px ${alpha(iconColor, 0.35)}`,
              flexShrink: 0,
              transition: 'transform 0.3s ease',
            }}
          >
            {loading ? (
              <CircularProgress size={28} sx={{ color: '#fff' }} />
            ) : (
              icon
            )}
          </Box>

          {/* Content */}
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.5 }}>
              <Typography
                variant="h6"
                sx={{
                  fontWeight: 600,
                  letterSpacing: '-0.02em',
                  fontSize: '1.1rem',
                }}
              >
                {title}
              </Typography>
              <ArrowForwardIcon
                className="action-arrow"
                sx={{
                  fontSize: 20,
                  color: iconColor,
                  opacity: 0.5,
                  transition: 'all 0.3s ease',
                }}
              />
            </Box>
            <Typography
              variant="body2"
              color="text.secondary"
              sx={{
                mb: 1.5,
                lineHeight: 1.5,
              }}
            >
              {description}
            </Typography>
            <Typography
              variant="caption"
              sx={{
                fontFamily: '"JetBrains Mono", monospace',
                letterSpacing: '0.05em',
                textTransform: 'uppercase',
                fontSize: '0.65rem',
                color: iconColor,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 0.5,
                px: 1,
                py: 0.5,
                borderRadius: 1,
                bgcolor: (theme) =>
                  theme.palette.mode === 'dark'
                    ? alpha(iconColor, 0.12)
                    : alpha(iconColor, 0.08),
              }}
            >
              {subtext}
            </Typography>
          </Box>
        </Box>
      </CardContent>

      {/* Bottom accent line */}
      <Box
        sx={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          height: 3,
          background: iconBgGradient,
          opacity: (theme) => (theme.palette.mode === 'dark' ? 0.6 : 0.4),
        }}
      />
    </Card>
  );
};

export const LaunchProcessList = () => {
  const notify = useNotify();

  // RSS Dialog State
  const [rssDialogOpen, setRssDialogOpen] = useState(false);
  const [fetchingRSS, setFetchingRSS] = useState(false);

  // Classification Dialog State
  const [classificationDialogOpen, setClassificationDialogOpen] = useState(false);
  const [classLimit, setClassLimit] = useState(100);
  const [classifying, setClassifying] = useState(false);

  // Episode Generation Dialog State
  const [episodeDialogOpen, setEpisodeDialogOpen] = useState(false);
  const [generatingEpisode, setGeneratingEpisode] = useState(false);

  // F070: Authentication is handled via httpOnly session cookies
  // Launch RSS Feed Retrieval
  const handleRSSFetch = async (sourceIds: number[] | null, sourceCount: number) => {
    setRssDialogOpen(false);
    setFetchingRSS(true);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/launch-processes/rss-fetch`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // Send httpOnly session cookie
        body: JSON.stringify({
          sourceIds: sourceIds,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch RSS fetch');

      const data = await response.json();
      notify(
        sourceIds
          ? `Launched RSS fetch for ${sourceCount} selected sources`
          : `Launched RSS fetch for all ${sourceCount} active sources`,
        { type: 'success' }
      );
    } catch (error) {
      notify('Failed to launch RSS fetch', { type: 'error' });
      console.error(error);
    } finally {
      setFetchingRSS(false);
    }
  };

  // Launch Classification
  const handleLaunchClassification = async (podcastId: number, podcastTitle: string) => {
    setClassifying(true);
    setClassificationDialogOpen(false);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/launch-processes/classify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // Send httpOnly session cookie
        body: JSON.stringify({
          podcastId: podcastId,
          limit: classLimit,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch classification');

      const data = await response.json();
      notify(`Classification launched for "${podcastTitle}" with limit ${classLimit}`, { type: 'success' });
    } catch (error) {
      notify('Failed to launch classification', { type: 'error' });
      console.error(error);
    } finally {
      setClassifying(false);
    }
  };

  // Launch Episode Generation
  const handleLaunchEpisodeGeneration = async (podcastId: number, podcastTitle: string) => {
    setGeneratingEpisode(true);
    setEpisodeDialogOpen(false);

    const today = new Date().toISOString().split('T')[0];

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${apiUrl}/admin/launch-processes/generate-episode`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // Send httpOnly session cookie
        body: JSON.stringify({
          podcastId: podcastId,
          date: today,
        }),
      });

      if (!response.ok) throw new Error('Failed to launch episode generation');

      const data = await response.json();
      notify(`Episode generation launched for "${podcastTitle}" on ${today}`, { type: 'success' });
    } catch (error) {
      notify('Failed to launch episode generation', { type: 'error' });
      console.error(error);
    } finally {
      setGeneratingEpisode(false);
    }
  };

  return (
    <Box sx={{ padding: 3, maxWidth: 900 }}>
      {/* Header */}
      <Box sx={{ mb: 4 }}>
        <Typography
          variant="h4"
          sx={{
            fontWeight: 700,
            letterSpacing: '-0.03em',
            mb: 1,
            background: (theme) =>
              theme.palette.mode === 'dark'
                ? `linear-gradient(135deg, ${tokens.slate[100]} 0%, ${tokens.slate[300]} 100%)`
                : `linear-gradient(135deg, ${tokens.slate[900]} 0%, ${tokens.slate[700]} 100%)`,
            backgroundClip: 'text',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
          }}
        >
          Launch Processes
        </Typography>
        <Typography
          variant="body2"
          sx={{
            color: 'text.secondary',
            fontFamily: '"JetBrains Mono", monospace',
            letterSpacing: '0.02em',
            fontSize: '0.85rem',
          }}
        >
          Manually trigger background tasks for RSS feeds, classification, and episode generation
        </Typography>
      </Box>

      {/* Action Cards Grid */}
      <Box
        sx={{
          display: 'grid',
          gap: 2.5,
          gridTemplateColumns: '1fr',
        }}
      >
        {/* RSS Feed Retrieval Card */}
        <ActionCard
          icon={<RssFeedIcon sx={{ color: '#fff', fontSize: 28 }} />}
          iconColor={tokens.sky[500]}
          iconBgGradient={`linear-gradient(135deg, ${tokens.sky[500]} 0%, ${tokens.sky[600]} 100%)`}
          title="Launch RSS Feed Retrieval"
          description="Fetch the latest articles from RSS sources. Select specific sources or retrieve from all active feeds."
          subtext="Click to select sources"
          onClick={() => setRssDialogOpen(true)}
          loading={fetchingRSS}
          disabled={fetchingRSS}
        />

        {/* Classification Card */}
        <ActionCard
          icon={<CategoryIcon sx={{ color: '#fff', fontSize: 28 }} />}
          iconColor={tokens.amber[500]}
          iconBgGradient={`linear-gradient(135deg, ${tokens.amber[500]} 0%, ${tokens.amber[600]} 100%)`}
          title="Launch RSS Classification"
          description="Classify unprocessed articles for a selected podcast using AI-powered content analysis."
          subtext="Click to select podcast"
          onClick={() => setClassificationDialogOpen(true)}
          loading={classifying}
          disabled={classifying}
        />

        {/* Episode Generation Card */}
        <ActionCard
          icon={<PlayArrowIcon sx={{ color: '#fff', fontSize: 28 }} />}
          iconColor={tokens.emerald[500]}
          iconBgGradient={`linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`}
          title="Launch Episode Generation"
          description="Generate a new podcast episode for today's date using classified articles and TTS synthesis."
          subtext="Click to select podcast"
          onClick={() => setEpisodeDialogOpen(true)}
          loading={generatingEpisode}
          disabled={generatingEpisode}
        />
      </Box>

      {/* RSS Source Selector Dialog */}
      <RSSSourceSelectorDialog
        open={rssDialogOpen}
        onClose={() => setRssDialogOpen(false)}
        onFetch={handleRSSFetch}
      />

      {/* Classification Dialog */}
      <UserPodcastSelectorDialog
        open={classificationDialogOpen}
        onClose={() => setClassificationDialogOpen(false)}
        onSelect={handleLaunchClassification}
        title="Launch RSS Classification"
        actionLabel="Launch Classification"
        showArticleLimit={true}
        articleLimit={classLimit}
        onArticleLimitChange={setClassLimit}
      />

      {/* Episode Generation Dialog */}
      <UserPodcastSelectorDialog
        open={episodeDialogOpen}
        onClose={() => setEpisodeDialogOpen(false)}
        onSelect={handleLaunchEpisodeGeneration}
        title="Launch Episode Generation"
        actionLabel="Generate Episode"
        showArticleLimit={false}
      />
    </Box>
  );
};
