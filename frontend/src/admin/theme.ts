/**
 * React-Admin Theme Customization
 * Material-UI theme matching PodForger branding with light and dark modes
 */

import { defaultTheme } from 'react-admin';
import { createTheme } from '@mui/material/styles';

const sharedTypography = {
  fontFamily: [
    'Inter',
    '-apple-system',
    'BlinkMacSystemFont',
    '"Segoe UI"',
    'Roboto',
    '"Helvetica Neue"',
    'Arial',
    'sans-serif',
  ].join(','),
};

// Light Theme (Day Mode)
export const lightTheme = createTheme({
  ...defaultTheme,
  palette: {
    mode: 'light',
    primary: {
      main: '#6366f1', // Purple - matches main app
      light: '#818cf8',
      dark: '#4f46e5',
      contrastText: '#ffffff',
    },
    secondary: {
      main: '#3b82f6', // Blue - matches main app
      light: '#60a5fa',
      dark: '#2563eb',
      contrastText: '#ffffff',
    },
    background: {
      default: '#f9fafb', // gray-50 - matches main app
      paper: '#ffffff',
    },
    text: {
      primary: 'rgba(0, 0, 0, 0.87)',
      secondary: 'rgba(0, 0, 0, 0.6)',
    },
  },
  typography: sharedTypography,
  components: {
    MuiAppBar: {
      styleOverrides: {
        root: {
          backgroundColor: '#6366f1', // Match primary purple
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: 'none', // Remove default gradient
        },
      },
    },
  },
});

// Dark Theme (Night Mode)
export const darkTheme = createTheme({
  ...defaultTheme,
  palette: {
    mode: 'dark',
    primary: {
      main: '#818cf8', // Lighter purple for dark mode
      light: '#a5b4fc',
      dark: '#6366f1',
      contrastText: '#0f172a',
    },
    secondary: {
      main: '#60a5fa', // Lighter blue for dark mode
      light: '#93c5fd',
      dark: '#3b82f6',
      contrastText: '#0f172a',
    },
    background: {
      default: '#111827', // gray-900 - matches main app
      paper: '#1e293b', // Slightly lighter slate for cards
    },
    text: {
      primary: '#f1f5f9', // Light text
      secondary: '#cbd5e1', // Medium light text
    },
  },
  typography: sharedTypography,
  components: {
    MuiAppBar: {
      styleOverrides: {
        root: {
          backgroundColor: '#1e293b', // Dark slate for app bar
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: 'none', // Remove default gradient
          backgroundColor: '#1e293b', // Dark slate
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderBottom: '1px solid rgba(255, 255, 255, 0.1)', // Subtle borders
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          backgroundColor: '#1e293b', // Dark slate for cards
        },
      },
    },
  },
});

// Legacy export for backward compatibility
export const theme = lightTheme;
