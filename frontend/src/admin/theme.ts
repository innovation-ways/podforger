/**
 * PodForger Admin Theme - "Command Center" Design System
 *
 * A refined, utilitarian aesthetic for data-focused admin interfaces.
 * Typography: Sora (headings) + JetBrains Mono (data/code)
 * Palette: Deep slate with emerald accents
 */

import { defaultTheme } from 'react-admin';
import { createTheme, alpha } from '@mui/material/styles';

// Design tokens
const tokens = {
  // Slate palette (refined grays with blue undertone)
  slate: {
    50: '#f8fafc',
    100: '#f1f5f9',
    200: '#e2e8f0',
    300: '#cbd5e1',
    400: '#94a3b8',
    500: '#64748b',
    600: '#475569',
    700: '#334155',
    800: '#1e293b',
    900: '#0f172a',
    950: '#020617',
  },
  // Emerald accent (distinctive, avoids purple/blue clichés)
  emerald: {
    50: '#ecfdf5',
    100: '#d1fae5',
    200: '#a7f3d0',
    300: '#6ee7b7',
    400: '#34d399',
    500: '#10b981',
    600: '#059669',
    700: '#047857',
    800: '#065f46',
    900: '#064e3b',
  },
  // Amber for warnings/attention
  amber: {
    300: '#fcd34d',
    400: '#fbbf24',
    500: '#f59e0b',
    600: '#d97706',
    700: '#b45309',
  },
  // Rose for errors/critical
  rose: {
    300: '#fda4af',
    400: '#fb7185',
    500: '#f43f5e',
    600: '#e11d48',
    700: '#be123c',
  },
  // Sky for info/secondary
  sky: {
    300: '#7dd3fc',
    400: '#38bdf8',
    500: '#0ea5e9',
    600: '#0284c7',
    700: '#0369a1',
  },
  // Violet for feedback/support (F100)
  violet: {
    300: '#c4b5fd',
    400: '#a78bfa',
    500: '#8b5cf6',
    600: '#7c3aed',
    700: '#6d28d9',
  },
};

// Typography configuration
const typography = {
  fontFamily: [
    'Sora',
    '-apple-system',
    'BlinkMacSystemFont',
    '"Segoe UI"',
    'sans-serif',
  ].join(','),
  fontFamilyMono: '"JetBrains Mono", "Fira Code", monospace',
  h1: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 600,
    letterSpacing: '-0.025em',
  },
  h2: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 600,
    letterSpacing: '-0.02em',
  },
  h3: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 600,
    letterSpacing: '-0.015em',
  },
  h4: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 600,
    letterSpacing: '-0.01em',
  },
  h5: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 600,
  },
  h6: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 600,
  },
  body1: {
    fontFamily: 'Sora, sans-serif',
    lineHeight: 1.6,
  },
  body2: {
    fontFamily: 'Sora, sans-serif',
    lineHeight: 1.5,
  },
  button: {
    fontFamily: 'Sora, sans-serif',
    fontWeight: 500,
    textTransform: 'none' as const,
    letterSpacing: '0.01em',
  },
  caption: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: '0.75rem',
    letterSpacing: '0.02em',
  },
  overline: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: '0.7rem',
    letterSpacing: '0.1em',
    textTransform: 'uppercase' as const,
  },
};

// Shared component overrides
const getComponentOverrides = (mode: 'light' | 'dark') => {
  const isDark = mode === 'dark';

  return {
    MuiCssBaseline: {
      styleOverrides: `
        /* Note: Fonts (Sora, JetBrains Mono) are loaded via <link> tags in app/admin/layout.tsx
           to avoid @import conflicts with MUI/emotion CSS injection order */

        :root {
          --font-mono: "JetBrains Mono", "Fira Code", monospace;
        }

        body {
          font-feature-settings: 'cv02', 'cv03', 'cv04', 'cv11';
        }

        /* Custom scrollbar */
        ::-webkit-scrollbar {
          width: 8px;
          height: 8px;
        }
        ::-webkit-scrollbar-track {
          background: ${isDark ? tokens.slate[900] : tokens.slate[100]};
        }
        ::-webkit-scrollbar-thumb {
          background: ${isDark ? tokens.slate[700] : tokens.slate[300]};
          border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
          background: ${isDark ? tokens.slate[600] : tokens.slate[400]};
        }
      `,
    },
    MuiAppBar: {
      styleOverrides: {
        root: {
          backgroundColor: isDark ? tokens.slate[950] : '#ffffff',
          backgroundImage: 'none',
          borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          boxShadow: 'none',
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          backgroundColor: isDark ? tokens.slate[950] : '#ffffff',
          backgroundImage: 'none',
          borderRight: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: 'none',
          borderRadius: 12,
        },
        elevation1: {
          boxShadow: isDark
            ? `0 1px 3px ${alpha(tokens.slate[950], 0.4)}, 0 1px 2px ${alpha(tokens.slate[950], 0.3)}`
            : `0 1px 3px ${alpha(tokens.slate[900], 0.1)}, 0 1px 2px ${alpha(tokens.slate[900], 0.06)}`,
        },
        elevation2: {
          boxShadow: isDark
            ? `0 4px 6px ${alpha(tokens.slate[950], 0.4)}, 0 2px 4px ${alpha(tokens.slate[950], 0.3)}`
            : `0 4px 6px ${alpha(tokens.slate[900], 0.1)}, 0 2px 4px ${alpha(tokens.slate[900], 0.06)}`,
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          borderRadius: 12,
          boxShadow: 'none',
          transition: 'border-color 0.2s ease, box-shadow 0.2s ease',
          '&:hover': {
            borderColor: isDark ? tokens.slate[700] : tokens.slate[300],
            boxShadow: isDark
              ? `0 0 0 1px ${alpha(tokens.emerald[500], 0.1)}`
              : `0 0 0 1px ${alpha(tokens.emerald[500], 0.1)}`,
          },
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          padding: '8px 16px',
          fontWeight: 500,
          transition: 'all 0.2s ease',
        },
        contained: {
          boxShadow: 'none',
          '&:hover': {
            boxShadow: `0 4px 12px ${alpha(tokens.emerald[500], 0.3)}`,
          },
        },
        containedPrimary: {
          background: `linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`,
          '&:hover': {
            background: `linear-gradient(135deg, ${tokens.emerald[400]} 0%, ${tokens.emerald[500]} 100%)`,
          },
        },
        outlined: {
          borderWidth: '1.5px',
          '&:hover': {
            borderWidth: '1.5px',
            backgroundColor: isDark ? alpha(tokens.slate[700], 0.5) : alpha(tokens.slate[100], 0.5),
          },
        },
      },
    },
    MuiIconButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          transition: 'all 0.2s ease',
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: '0.75rem',
          fontWeight: 500,
          borderRadius: 6,
        },
        filled: {
          backgroundColor: isDark ? tokens.slate[800] : tokens.slate[100],
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderBottom: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          padding: '16px',
        },
        head: {
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: '0.7rem',
          fontWeight: 600,
          letterSpacing: '0.08em',
          textTransform: 'uppercase',
          color: isDark ? tokens.slate[400] : tokens.slate[500],
          backgroundColor: isDark ? tokens.slate[900] : tokens.slate[50],
        },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: {
          transition: 'background-color 0.15s ease',
          '&:hover': {
            backgroundColor: isDark ? alpha(tokens.slate[800], 0.5) : alpha(tokens.slate[100], 0.5),
          },
        },
      },
    },
    MuiTextField: {
      styleOverrides: {
        root: {
          '& .MuiOutlinedInput-root': {
            borderRadius: 8,
            transition: 'all 0.2s ease',
            '& fieldset': {
              borderColor: isDark ? tokens.slate[700] : tokens.slate[300],
              borderWidth: '1.5px',
            },
            '&:hover fieldset': {
              borderColor: isDark ? tokens.slate[600] : tokens.slate[400],
            },
            '&.Mui-focused fieldset': {
              borderColor: tokens.emerald[500],
              borderWidth: '2px',
              boxShadow: `0 0 0 3px ${alpha(tokens.emerald[500], 0.15)}`,
            },
          },
        },
      },
    },
    MuiSelect: {
      styleOverrides: {
        root: {
          borderRadius: 8,
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          borderRadius: 16,
          border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        },
      },
    },
    MuiTabs: {
      styleOverrides: {
        root: {
          minHeight: 44,
        },
        indicator: {
          height: 3,
          borderRadius: '3px 3px 0 0',
          backgroundColor: tokens.emerald[500],
        },
      },
    },
    MuiTab: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          fontWeight: 500,
          fontSize: '0.875rem',
          minHeight: 44,
          padding: '12px 20px',
          '&.Mui-selected': {
            color: tokens.emerald[500],
          },
        },
      },
    },
    MuiTooltip: {
      styleOverrides: {
        tooltip: {
          backgroundColor: isDark ? tokens.slate[800] : tokens.slate[900],
          fontSize: '0.75rem',
          fontFamily: '"JetBrains Mono", monospace',
          borderRadius: 6,
          padding: '8px 12px',
        },
        arrow: {
          color: isDark ? tokens.slate[800] : tokens.slate[900],
        },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          margin: '2px 8px',
          padding: '10px 16px',
          transition: 'all 0.2s ease',
          '&.Mui-selected': {
            backgroundColor: isDark ? alpha(tokens.emerald[500], 0.15) : alpha(tokens.emerald[500], 0.1),
            color: tokens.emerald[isDark ? 400 : 600],
            '&:hover': {
              backgroundColor: isDark ? alpha(tokens.emerald[500], 0.2) : alpha(tokens.emerald[500], 0.15),
            },
            '& .MuiListItemIcon-root': {
              color: tokens.emerald[isDark ? 400 : 600],
            },
          },
          '&:hover': {
            backgroundColor: isDark ? alpha(tokens.slate[700], 0.5) : alpha(tokens.slate[100], 0.8),
          },
        },
      },
    },
    MuiListItemIcon: {
      styleOverrides: {
        root: {
          minWidth: 40,
          color: isDark ? tokens.slate[400] : tokens.slate[500],
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          fontFamily: 'Sora, sans-serif',
        },
        standardSuccess: {
          backgroundColor: isDark ? alpha(tokens.emerald[500], 0.15) : alpha(tokens.emerald[500], 0.1),
          color: tokens.emerald[isDark ? 300 : 700],
        },
        standardError: {
          backgroundColor: isDark ? alpha(tokens.rose[500], 0.15) : alpha(tokens.rose[500], 0.1),
          color: tokens.rose[isDark ? 300 : 700],
        },
        standardWarning: {
          backgroundColor: isDark ? alpha(tokens.amber[500], 0.15) : alpha(tokens.amber[500], 0.1),
          color: tokens.amber[isDark ? 300 : 700],
        },
        standardInfo: {
          backgroundColor: isDark ? alpha(tokens.sky[500], 0.15) : alpha(tokens.sky[500], 0.1),
          color: tokens.sky[isDark ? 300 : 700],
        },
      },
    },
    MuiLinearProgress: {
      styleOverrides: {
        root: {
          borderRadius: 4,
          backgroundColor: isDark ? tokens.slate[800] : tokens.slate[200],
        },
        bar: {
          borderRadius: 4,
          background: `linear-gradient(90deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[400]} 100%)`,
        },
      },
    },
    MuiCircularProgress: {
      styleOverrides: {
        root: {
          color: tokens.emerald[500],
        },
      },
    },
    MuiSwitch: {
      styleOverrides: {
        root: {
          width: 42,
          height: 26,
          padding: 0,
        },
        switchBase: {
          padding: 0,
          margin: 2,
          transitionDuration: '200ms',
          '&.Mui-checked': {
            transform: 'translateX(16px)',
            color: '#fff',
            '& + .MuiSwitch-track': {
              backgroundColor: tokens.emerald[500],
              opacity: 1,
              border: 0,
            },
          },
        },
        thumb: {
          boxSizing: 'border-box',
          width: 22,
          height: 22,
        },
        track: {
          borderRadius: 26 / 2,
          backgroundColor: isDark ? tokens.slate[700] : tokens.slate[300],
          opacity: 1,
          transition: 'background-color 0.2s ease',
        },
      },
    },
  };
};

// Dark Theme (Default for admin)
// Use createTheme with proper deep merge to override react-admin defaults
export const darkTheme = createTheme(
  createTheme(defaultTheme),
  {
    palette: {
      mode: 'dark',
      primary: {
        main: tokens.emerald[500],
        light: tokens.emerald[400],
        dark: tokens.emerald[600],
        contrastText: '#ffffff',
      },
      secondary: {
        main: tokens.sky[500],
        light: tokens.sky[400],
        dark: tokens.sky[600],
        contrastText: '#ffffff',
      },
      error: {
        main: tokens.rose[500],
        light: tokens.rose[400],
        dark: tokens.rose[600],
      },
      warning: {
        main: tokens.amber[500],
        light: tokens.amber[400],
        dark: tokens.amber[600],
      },
      info: {
        main: tokens.sky[500],
        light: tokens.sky[400],
        dark: tokens.sky[600],
      },
      success: {
        main: tokens.emerald[500],
        light: tokens.emerald[400],
        dark: tokens.emerald[600],
      },
      background: {
        default: tokens.slate[950],
        paper: tokens.slate[900],
      },
      text: {
        primary: tokens.slate[100],
        secondary: tokens.slate[400],
      },
      divider: tokens.slate[800],
    },
    typography,
    shape: {
      borderRadius: 8,
    },
    components: getComponentOverrides('dark'),
  }
);

// Light Theme
// Use createTheme with proper deep merge to override react-admin defaults
export const lightTheme = createTheme(
  createTheme(defaultTheme),
  {
    palette: {
      mode: 'light',
      primary: {
        main: tokens.emerald[600],
        light: tokens.emerald[500],
        dark: tokens.emerald[700],
        contrastText: '#ffffff',
      },
      secondary: {
        main: tokens.sky[600],
        light: tokens.sky[500],
        dark: tokens.sky[700],
        contrastText: '#ffffff',
      },
      error: {
        main: tokens.rose[600],
        light: tokens.rose[500],
        dark: tokens.rose[700],
      },
      warning: {
        main: tokens.amber[600],
        light: tokens.amber[500],
        dark: tokens.amber[700],
      },
      info: {
        main: tokens.sky[600],
        light: tokens.sky[500],
        dark: tokens.sky[700],
      },
      success: {
        main: tokens.emerald[600],
        light: tokens.emerald[500],
        dark: tokens.emerald[700],
      },
      background: {
        default: tokens.slate[50],
        paper: '#ffffff',
      },
      text: {
        primary: tokens.slate[900],
        secondary: tokens.slate[600],
      },
      divider: tokens.slate[200],
    },
    typography,
    shape: {
      borderRadius: 8,
    },
    components: getComponentOverrides('light'),
  }
);

// Export tokens for use in custom components
export { tokens };

// Legacy export for backward compatibility
export const theme = darkTheme;
