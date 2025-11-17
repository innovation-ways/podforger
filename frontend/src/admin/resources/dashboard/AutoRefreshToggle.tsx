/**
 * Auto Refresh Toggle Component
 *
 * Provides a dropdown to select auto-refresh interval:
 * - Off (no auto-refresh)
 * - 10s (10 seconds)
 * - 30s (30 seconds)
 * - 60s (60 seconds)
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

import React from 'react';
import { FormControl, InputLabel, Select, MenuItem } from '@mui/material';
import { RefreshInterval } from './types';

interface AutoRefreshToggleProps {
  value: RefreshInterval;
  onChange: (value: RefreshInterval) => void;
}

const AutoRefreshToggle: React.FC<AutoRefreshToggleProps> = ({ value, onChange }) => {
  const options: { value: RefreshInterval; label: string }[] = [
    { value: 'off', label: 'Off' },
    { value: '10s', label: '10 seconds' },
    { value: '30s', label: '30 seconds' },
    { value: '60s', label: '60 seconds' },
  ];

  return (
    <FormControl size="small" sx={{ minWidth: 150 }}>
      <InputLabel>Auto Refresh</InputLabel>
      <Select
        value={value}
        label="Auto Refresh"
        onChange={(e) => onChange(e.target.value as RefreshInterval)}
      >
        {options.map((option) => (
          <MenuItem key={option.value} value={option.value}>
            {option.label}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
};

export default AutoRefreshToggle;
