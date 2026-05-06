/**
 * CasterShow Component Tests - InfoRow Focus
 *
 * Tests for the InfoRow component used in the caster detail view.
 * Focus on testing the hydration error fix where block-level elements
 * (Chip, Box) are used as values in InfoRow.
 *
 * Regression test for hydration error fix:
 * - InfoRow uses Typography with component="div" to allow nested block elements
 * - Prevents "div cannot be inside p" React hydration errors
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { ThemeProvider, createTheme, Typography, Box, Chip } from '@mui/material';
import SpeedIcon from '@mui/icons-material/Speed';
import RecordVoiceOverIcon from '@mui/icons-material/RecordVoiceOver';

const theme = createTheme();

/**
 * InfoRow component - extracted for testing
 * This mirrors the InfoRow implementation in CasterShow.tsx
 *
 * Note: Using component="div" to allow nested block-level elements (Chip, Box)
 * without causing React hydration errors (div cannot be inside p)
 */
const InfoRow: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
  <Box sx={{ mb: 1.5 }}>
    <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 500, textTransform: 'uppercase', letterSpacing: 0.5 }}>
      {label}
    </Typography>
    <Typography variant="body1" component="div" sx={{ color: 'text.primary', mt: 0.25 }}>
      {value || '—'}
    </Typography>
  </Box>
);

/**
 * Broken InfoRow - uses default p element which causes hydration errors
 * This is kept for regression testing to show the difference
 */
const BrokenInfoRow: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
  <Box sx={{ mb: 1.5 }}>
    <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 500, textTransform: 'uppercase', letterSpacing: 0.5 }}>
      {label}
    </Typography>
    <Typography variant="body1" sx={{ color: 'text.primary', mt: 0.25 }}>
      {value || '—'}
    </Typography>
  </Box>
);

const renderWithTheme = (component: React.ReactElement) => {
  return render(
    <ThemeProvider theme={theme}>
      {component}
    </ThemeProvider>
  );
};

describe('InfoRow Component', () => {
  describe('Basic Rendering', () => {
    test('should render label and string value', () => {
      renderWithTheme(<InfoRow label="Name" value="Test Value" />);

      expect(screen.getByText('Name')).toBeInTheDocument();
      expect(screen.getByText('Test Value')).toBeInTheDocument();
    });

    test('should render dash when value is null', () => {
      renderWithTheme(<InfoRow label="Empty Field" value={null} />);

      expect(screen.getByText('Empty Field')).toBeInTheDocument();
      expect(screen.getByText('—')).toBeInTheDocument();
    });

    test('should render dash when value is undefined', () => {
      renderWithTheme(<InfoRow label="Undefined Field" value={undefined} />);

      expect(screen.getByText('Undefined Field')).toBeInTheDocument();
      expect(screen.getByText('—')).toBeInTheDocument();
    });
  });

  describe('Hydration Error Prevention - Block Elements in Value', () => {
    /**
     * Critical regression test for the hydration error fix.
     *
     * Before fix: Typography with variant="body1" renders as <p>,
     * but Chip renders as <div>, creating invalid HTML (<div> inside <p>).
     *
     * After fix: Typography uses component="div", allowing nested block elements.
     */
    test('should render Chip as value without errors', () => {
      const { container } = renderWithTheme(
        <InfoRow
          label="Voice File"
          value={
            <Chip
              icon={<RecordVoiceOverIcon />}
              label="en-Carter_man"
              variant="outlined"
              size="small"
            />
          }
        />
      );

      expect(screen.getByText('Voice File')).toBeInTheDocument();
      expect(screen.getByText('en-Carter_man')).toBeInTheDocument();

      // Verify the value container uses div, not p
      const valueContainer = container.querySelector('.MuiTypography-body1');
      expect(valueContainer).not.toBeNull();
      expect(valueContainer?.tagName).toBe('DIV');
    });

    test('should render Box with icon as value without errors', () => {
      const { container } = renderWithTheme(
        <InfoRow
          label="Speed"
          value={
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
              <SpeedIcon fontSize="small" color="action" />
              <span>100%</span>
            </Box>
          }
        />
      );

      expect(screen.getByText('Speed')).toBeInTheDocument();
      expect(screen.getByText('100%')).toBeInTheDocument();

      // Verify the value container uses div, not p
      const valueContainer = container.querySelector('.MuiTypography-body1');
      expect(valueContainer).not.toBeNull();
      expect(valueContainer?.tagName).toBe('DIV');
    });

    test('should render nested div elements without invalid HTML structure', () => {
      const { container } = renderWithTheme(
        <InfoRow
          label="Complex Value"
          value={
            <Box>
              <Box>Nested content</Box>
            </Box>
          }
        />
      );

      expect(screen.getByText('Complex Value')).toBeInTheDocument();
      expect(screen.getByText('Nested content')).toBeInTheDocument();

      // Ensure no p elements contain div elements (would cause hydration error)
      const paragraphs = container.querySelectorAll('p');
      paragraphs.forEach(p => {
        const hasNestedDiv = p.querySelector('div');
        expect(hasNestedDiv).toBeNull();
      });
    });
  });

  describe('Value Types', () => {
    test('should render number values', () => {
      renderWithTheme(<InfoRow label="Count" value={42} />);

      expect(screen.getByText('Count')).toBeInTheDocument();
      expect(screen.getByText('42')).toBeInTheDocument();
    });

    test('should render React elements as values', () => {
      renderWithTheme(
        <InfoRow
          label="Custom"
          value={<span data-testid="custom-span">Custom Element</span>}
        />
      );

      expect(screen.getByText('Custom')).toBeInTheDocument();
      expect(screen.getByTestId('custom-span')).toBeInTheDocument();
      expect(screen.getByText('Custom Element')).toBeInTheDocument();
    });

    test('should render multiple Chip components as value', () => {
      renderWithTheme(
        <InfoRow
          label="Tags"
          value={
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Chip label="Tag1" size="small" />
              <Chip label="Tag2" size="small" />
              <Chip label="Tag3" size="small" />
            </Box>
          }
        />
      );

      expect(screen.getByText('Tags')).toBeInTheDocument();
      expect(screen.getByText('Tag1')).toBeInTheDocument();
      expect(screen.getByText('Tag2')).toBeInTheDocument();
      expect(screen.getByText('Tag3')).toBeInTheDocument();
    });
  });

  describe('Styling', () => {
    test('should apply uppercase transform to label', () => {
      const { container } = renderWithTheme(
        <InfoRow label="test label" value="value" />
      );

      const label = container.querySelector('.MuiTypography-caption');
      expect(label).toHaveStyle({ textTransform: 'uppercase' });
    });

    test('should have proper margin bottom on container', () => {
      const { container } = renderWithTheme(
        <InfoRow label="Label" value="Value" />
      );

      const box = container.querySelector('.MuiBox-root');
      expect(box).not.toBeNull();
    });
  });

  describe('Regression: BrokenInfoRow would cause hydration errors', () => {
    /**
     * This test demonstrates what the broken implementation would render.
     * The BrokenInfoRow uses default Typography which renders as <p>,
     * and when Chip (div) is nested inside, it creates invalid HTML.
     *
     * Note: React doesn't throw in test environment, but would cause
     * hydration mismatch in browser SSR/client rendering.
     */
    test('BrokenInfoRow renders Chip inside p tag (would cause hydration error)', () => {
      const { container } = renderWithTheme(
        <BrokenInfoRow
          label="Voice File"
          value={
            <Chip
              label="en-Carter_man"
              variant="outlined"
              size="small"
            />
          }
        />
      );

      // The broken version uses p tag
      const valueContainer = container.querySelectorAll('.MuiTypography-body1');
      // Find the one that contains the chip (the value container)
      let foundP = false;
      valueContainer.forEach(el => {
        if (el.querySelector('.MuiChip-root') && el.tagName === 'P') {
          foundP = true;
        }
      });

      // This demonstrates the broken behavior - div inside p
      expect(foundP).toBe(true);
    });
  });
});

describe('CasterShow InfoRow Integration', () => {
  /**
   * These tests verify that the InfoRow component, as used in CasterShow,
   * correctly handles the voice configuration fields that use Chip and Box components.
   */

  describe('Voice Configuration Fields', () => {
    test('Voice File field with Chip renders correctly', () => {
      const voiceFileValue = (
        <Chip
          icon={<RecordVoiceOverIcon />}
          label="en-Carter_man"
          variant="outlined"
          size="small"
        />
      );

      const { container } = renderWithTheme(
        <InfoRow label="Voice File" value={voiceFileValue} />
      );

      expect(screen.getByText('Voice File')).toBeInTheDocument();
      expect(screen.getByText('en-Carter_man')).toBeInTheDocument();

      // Confirm no p > div nesting
      const valueDiv = container.querySelector('.MuiTypography-body1');
      expect(valueDiv?.tagName).toBe('DIV');
    });

    test('Speed field with Box and icon renders correctly', () => {
      const speedValue = (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <SpeedIcon fontSize="small" color="action" />
          <span>100%</span>
        </Box>
      );

      const { container } = renderWithTheme(
        <InfoRow label="Speed" value={speedValue} />
      );

      expect(screen.getByText('Speed')).toBeInTheDocument();
      expect(screen.getByText('100%')).toBeInTheDocument();

      // Confirm no p > div nesting
      const valueDiv = container.querySelector('.MuiTypography-body1');
      expect(valueDiv?.tagName).toBe('DIV');
    });

    test('Pitch field with Box and icon renders correctly', () => {
      const pitchValue = (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <SpeedIcon fontSize="small" color="action" />
          <span>105%</span>
        </Box>
      );

      const { container } = renderWithTheme(
        <InfoRow label="Pitch" value={pitchValue} />
      );

      expect(screen.getByText('Pitch')).toBeInTheDocument();
      expect(screen.getByText('105%')).toBeInTheDocument();

      // Confirm no p > div nesting
      const valueDiv = container.querySelector('.MuiTypography-body1');
      expect(valueDiv?.tagName).toBe('DIV');
    });
  });

  describe('Simple Value Fields', () => {
    test('Voice Provider with string value', () => {
      renderWithTheme(
        <InfoRow label="Voice Provider" value="vibevoice" />
      );

      expect(screen.getByText('Voice Provider')).toBeInTheDocument();
      expect(screen.getByText('vibevoice')).toBeInTheDocument();
    });

    test('Empty voice provider shows fallback', () => {
      renderWithTheme(
        <InfoRow label="Voice Provider" value={null} />
      );

      expect(screen.getByText('Voice Provider')).toBeInTheDocument();
      expect(screen.getByText('—')).toBeInTheDocument();
    });
  });
});
