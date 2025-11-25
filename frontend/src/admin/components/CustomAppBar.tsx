/**
 * Custom AppBar for PodForger Admin
 *
 * Clean header with theme toggle, search, and user actions.
 * Refined styling with subtle interactions.
 */

'use client';

import { AppBar, TitlePortal, useTheme as useRATheme, Logout, UserMenu } from 'react-admin';
import { useState, useCallback } from 'react';
import {
  Box,
  IconButton,
  Tooltip,
  Typography,
  Chip,
  alpha,
  useTheme,
} from '@mui/material';
import Brightness4Icon from '@mui/icons-material/DarkMode';
import Brightness7Icon from '@mui/icons-material/LightMode';
import RefreshIcon from '@mui/icons-material/Refresh';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import { tokens } from '../theme';

/**
 * Custom theme toggle button with refined styling
 */
const ThemeToggleButton = () => {
  const [theme, setTheme] = useRATheme();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const handleToggle = useCallback(() => {
    setTheme(theme === 'light' ? 'dark' : 'light');
  }, [theme, setTheme]);

  return (
    <Tooltip title={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}>
      <IconButton
        onClick={handleToggle}
        sx={{
          color: isDark ? tokens.slate[400] : tokens.slate[600],
          backgroundColor: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[100], 0.8),
          borderRadius: 2,
          p: 1,
          transition: 'all 0.2s ease',
          '&:hover': {
            backgroundColor: isDark ? tokens.slate[800] : tokens.slate[200],
            color: tokens.emerald[500],
          },
        }}
        aria-label="Toggle theme"
      >
        {theme === 'light' ? (
          <Brightness4Icon sx={{ fontSize: 20 }} />
        ) : (
          <Brightness7Icon sx={{ fontSize: 20 }} />
        )}
      </IconButton>
    </Tooltip>
  );
};

/**
 * Refresh button for manual data refresh
 */
const RefreshButton = () => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const handleRefresh = useCallback(() => {
    window.location.reload();
  }, []);

  return (
    <Tooltip title="Refresh data">
      <IconButton
        onClick={handleRefresh}
        sx={{
          color: isDark ? tokens.slate[400] : tokens.slate[600],
          backgroundColor: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[100], 0.8),
          borderRadius: 2,
          p: 1,
          transition: 'all 0.2s ease',
          '&:hover': {
            backgroundColor: isDark ? tokens.slate[800] : tokens.slate[200],
            color: tokens.emerald[500],
          },
        }}
        aria-label="Refresh"
      >
        <RefreshIcon sx={{ fontSize: 20 }} />
      </IconButton>
    </Tooltip>
  );
};

/**
 * Link to main app
 */
const MainAppLink = () => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  return (
    <Tooltip title="Go to main app">
      <IconButton
        href="/"
        target="_blank"
        sx={{
          color: isDark ? tokens.slate[400] : tokens.slate[600],
          backgroundColor: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[100], 0.8),
          borderRadius: 2,
          p: 1,
          transition: 'all 0.2s ease',
          '&:hover': {
            backgroundColor: isDark ? tokens.slate[800] : tokens.slate[200],
            color: tokens.emerald[500],
          },
        }}
        aria-label="Go to main app"
      >
        <OpenInNewIcon sx={{ fontSize: 20 }} />
      </IconButton>
    </Tooltip>
  );
};

/**
 * Status indicator showing system health
 */
const StatusIndicator = () => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  return (
    <Chip
      size="small"
      label="Online"
      sx={{
        height: 24,
        backgroundColor: isDark ? alpha(tokens.emerald[500], 0.15) : alpha(tokens.emerald[500], 0.1),
        color: tokens.emerald[isDark ? 400 : 600],
        fontFamily: '"JetBrains Mono", monospace',
        fontSize: '0.7rem',
        fontWeight: 500,
        border: `1px solid ${alpha(tokens.emerald[500], 0.3)}`,
        '& .MuiChip-label': {
          px: 1.5,
        },
        '&::before': {
          content: '""',
          width: 6,
          height: 6,
          borderRadius: '50%',
          backgroundColor: tokens.emerald[500],
          marginLeft: 1,
          marginRight: -0.5,
          animation: 'pulse 2s ease-in-out infinite',
        },
        '@keyframes pulse': {
          '0%, 100%': {
            opacity: 1,
          },
          '50%': {
            opacity: 0.5,
          },
        },
      }}
    />
  );
};

/**
 * Custom AppBar with refined styling
 */
export const CustomAppBar = () => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  return (
    <AppBar
      sx={{
        backgroundColor: isDark ? tokens.slate[950] : '#ffffff',
        color: isDark ? tokens.slate[100] : tokens.slate[900],
        boxShadow: 'none',
        borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        '& .RaAppBar-toolbar': {
          minHeight: 64,
          px: 2,
        },
      }}
    >
      <TitlePortal />

      {/* Spacer */}
      <Box sx={{ flexGrow: 1 }} />

      {/* Right side actions */}
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          gap: 1.5,
        }}
      >
        <StatusIndicator />

        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            gap: 0.75,
            ml: 1,
          }}
        >
          <MainAppLink />
          <RefreshButton />
          <ThemeToggleButton />
        </Box>

        <Box
          sx={{
            ml: 1,
            pl: 1.5,
            borderLeft: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          }}
        >
          <UserMenu>
            <Logout />
          </UserMenu>
        </Box>
      </Box>
    </AppBar>
  );
};
