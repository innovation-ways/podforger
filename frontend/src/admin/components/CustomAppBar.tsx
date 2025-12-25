/**
 * Custom AppBar for PodForger Admin
 *
 * Clean header with theme toggle, search, and user actions.
 * Uses MUI AppBar directly for full control over rendered elements.
 */

'use client';

import { TitlePortal, useSidebarState } from 'react-admin';
import { useCallback } from 'react';
import { useTheme as useNextTheme } from 'next-themes';
import {
  AppBar as MuiAppBar,
  Toolbar,
  Box,
  IconButton,
  Tooltip,
  Chip,
  alpha,
  useTheme,
  useMediaQuery,
} from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import Brightness4Icon from '@mui/icons-material/DarkMode';
import Brightness7Icon from '@mui/icons-material/LightMode';
import RefreshIcon from '@mui/icons-material/Refresh';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import LogoutIcon from '@mui/icons-material/Logout';
import { tokens } from '../theme';

/**
 * Sidebar toggle button
 */
const SidebarToggleButton = () => {
  const [open, setOpen] = useSidebarState();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  return (
    <IconButton
      onClick={() => setOpen(!open)}
      sx={{
        color: isDark ? tokens.slate[400] : tokens.slate[600],
        mr: 1,
      }}
      aria-label={open ? 'Close menu' : 'Open menu'}
    >
      <MenuIcon />
    </IconButton>
  );
};

/**
 * Custom theme toggle button with refined styling
 * Uses next-themes for theme management to stay in sync with the app
 */
const ThemeToggleButton = () => {
  const { theme, setTheme, resolvedTheme } = useNextTheme();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const handleToggle = useCallback(() => {
    const currentTheme = resolvedTheme || theme;
    setTheme(currentTheme === 'light' ? 'dark' : 'light');
  }, [theme, resolvedTheme, setTheme]);

  const currentTheme = resolvedTheme || theme;

  return (
    <Tooltip title={`Switch to ${currentTheme === 'light' ? 'dark' : 'light'} mode`}>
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
        {currentTheme === 'light' ? (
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
 * Logout button for signing out of the admin panel
 * Uses NextAuth signout endpoint for proper session cleanup
 */
const LogoutButton = () => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const handleLogout = useCallback(() => {
    // Navigate to NextAuth signout endpoint with redirect to home
    window.location.href = '/api/auth/signout?callbackUrl=/';
  }, []);

  return (
    <Tooltip title="Sign out">
      <IconButton
        onClick={handleLogout}
        sx={{
          color: isDark ? tokens.slate[400] : tokens.slate[600],
          backgroundColor: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[100], 0.8),
          borderRadius: 2,
          p: 1,
          transition: 'all 0.2s ease',
          '&:hover': {
            backgroundColor: isDark ? alpha(tokens.rose[700], 0.3) : alpha(tokens.rose[300], 0.4),
            color: tokens.rose[isDark ? 400 : 600],
          },
        }}
        aria-label="Sign out"
      >
        <LogoutIcon sx={{ fontSize: 20 }} />
      </IconButton>
    </Tooltip>
  );
};

/**
 * Custom AppBar with full control - uses MUI AppBar directly
 * No duplicate icons from react-admin defaults
 */
export const CustomAppBar = () => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';
  const isSmall = useMediaQuery(muiTheme.breakpoints.down('sm'));

  return (
    <MuiAppBar
      position="fixed"
      sx={{
        backgroundColor: isDark ? tokens.slate[950] : '#ffffff',
        color: isDark ? tokens.slate[100] : tokens.slate[900],
        boxShadow: 'none',
        borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        zIndex: (theme) => theme.zIndex.drawer + 1,
      }}
    >
      <Toolbar
        sx={{
          minHeight: 64,
          px: 2,
        }}
      >
        {/* Sidebar toggle */}
        <SidebarToggleButton />

        {/* Title area - uses react-admin's TitlePortal */}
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
          {!isSmall && <StatusIndicator />}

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
            <Box
              sx={{
                ml: 0.75,
                pl: 0.75,
                borderLeft: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
              }}
            >
              <LogoutButton />
            </Box>
          </Box>
        </Box>
      </Toolbar>
    </MuiAppBar>
  );
};
