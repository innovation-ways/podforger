/**
 * Custom AppBar for React-Admin
 * Shows notification hint when theme toggle is clicked
 */

'use client';

import { AppBar, useTheme } from 'react-admin';
import { useState, useCallback } from 'react';
import { Alert, Snackbar, IconButton, Tooltip } from '@mui/material';
import Brightness4Icon from '@mui/icons-material/Brightness4';
import Brightness7Icon from '@mui/icons-material/Brightness7';

/**
 * Custom theme toggle button that shows hint when clicked
 */
const CustomToggleThemeButton = () => {
  const [theme, setTheme] = useTheme();
  const [showHint, setShowHint] = useState(false);

  const handleToggle = useCallback(() => {
    // Toggle theme
    setTheme(theme === 'light' ? 'dark' : 'light');
    // Show hint notification
    setShowHint(true);
  }, [theme, setTheme]);

  const handleClose = useCallback(() => {
    setShowHint(false);
  }, []);

  return (
    <>
      <Tooltip title="Toggle theme">
        <IconButton
          color="inherit"
          onClick={handleToggle}
          aria-label="Toggle theme"
        >
          {theme === 'light' ? <Brightness4Icon /> : <Brightness7Icon />}
        </IconButton>
      </Tooltip>
      <Snackbar
        open={showHint}
        autoHideDuration={5000}
        onClose={handleClose}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert onClose={handleClose} severity="info" sx={{ width: '100%' }}>
          If you want to save the change to your visual settings, please use the PodForger main website
        </Alert>
      </Snackbar>
    </>
  );
};

/**
 * Custom AppBar with theme toggle hint
 */
export const CustomAppBar = () => {
  return (
    <AppBar>
      <CustomToggleThemeButton />
    </AppBar>
  );
};
