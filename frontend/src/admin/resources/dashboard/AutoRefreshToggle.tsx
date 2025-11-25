/**
 * Auto Refresh Toggle Component
 *
 * Refined toggle for selecting auto-refresh interval with clean styling.
 */

import React from 'react';
import { Box, Typography, ToggleButton, ToggleButtonGroup, alpha, useTheme } from '@mui/material';
import { Refresh } from '@mui/icons-material';
import { RefreshInterval } from './types';
import { tokens } from '../../theme';

interface AutoRefreshToggleProps {
  value: RefreshInterval;
  onChange: (value: RefreshInterval) => void;
}

const AutoRefreshToggle: React.FC<AutoRefreshToggleProps> = ({ value, onChange }) => {
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';

  const options: { value: RefreshInterval; label: string }[] = [
    { value: 'off', label: 'Off' },
    { value: '10s', label: '10s' },
    { value: '30s', label: '30s' },
    { value: '60s', label: '60s' },
  ];

  return (
    <Box
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1.5,
        backgroundColor: isDark ? tokens.slate[900] : '#ffffff',
        border: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
        borderRadius: 2,
        px: 2,
        py: 1,
      }}
    >
      <Refresh
        sx={{
          fontSize: 18,
          color: value !== 'off' ? tokens.emerald[500] : isDark ? tokens.slate[500] : tokens.slate[400],
          animation: value !== 'off' ? 'spin 2s linear infinite' : 'none',
          '@keyframes spin': {
            '0%': { transform: 'rotate(0deg)' },
            '100%': { transform: 'rotate(360deg)' },
          },
        }}
      />
      <Typography
        sx={{
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: '0.7rem',
          fontWeight: 500,
          color: isDark ? tokens.slate[400] : tokens.slate[500],
          letterSpacing: '0.05em',
          textTransform: 'uppercase',
        }}
      >
        Refresh
      </Typography>
      <ToggleButtonGroup
        value={value}
        exclusive
        onChange={(_, newValue) => {
          if (newValue !== null) {
            onChange(newValue);
          }
        }}
        size="small"
        sx={{
          '& .MuiToggleButton-root': {
            border: 'none',
            borderRadius: '6px !important',
            px: 1.5,
            py: 0.5,
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: '0.7rem',
            fontWeight: 500,
            color: isDark ? tokens.slate[400] : tokens.slate[500],
            backgroundColor: 'transparent',
            transition: 'all 0.2s ease',
            '&:hover': {
              backgroundColor: isDark ? alpha(tokens.slate[700], 0.5) : alpha(tokens.slate[100], 0.8),
            },
            '&.Mui-selected': {
              backgroundColor: alpha(tokens.emerald[500], isDark ? 0.15 : 0.1),
              color: tokens.emerald[isDark ? 400 : 600],
              '&:hover': {
                backgroundColor: alpha(tokens.emerald[500], isDark ? 0.2 : 0.15),
              },
            },
          },
        }}
      >
        {options.map((option) => (
          <ToggleButton key={option.value} value={option.value}>
            {option.label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
    </Box>
  );
};

export default AutoRefreshToggle;
