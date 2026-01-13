/**
 * CasterCard Component Tests
 *
 * Tests for caster card in podcast creation wizard:
 * - Clicking card opens details popup
 * - Selection via dedicated button
 * - Audio play button with error handling
 * - Selection state styling
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, test, expect, beforeEach, afterEach } from 'vitest';
import { CasterCard } from '@/components/podcasts/wizard/CasterCard';
import { Toaster } from 'sonner';

// Mock framer-motion
vi.mock('framer-motion', () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
    button: ({ children, ...props }: any) => <button {...props}>{children}</button>,
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: ({ src, alt, ...props }: any) => <img src={src} alt={alt} {...props} />,
}));

// Mock casters API
vi.mock('@/lib/api/wizard-api', () => ({
  castersApi: {
    getAvatarUrl: (id: number) => `/api/v1/podcasts/casters/references/${id}/avatar`,
    // Voice sample uses Next.js proxy at /api/casters/:id/voice-sample (configured in next.config.ts rewrites)
    getVoiceSampleUrl: (id: number) => `/api/casters/${id}/voice-sample`,
  },
}));

const mockCaster = {
  casterRefId: 1,
  casterName: 'Alex Johnson',
  casterBio: 'Tech expert with over 10 years of experience in AI and machine learning.',
  personalityTraits: 'Enthusiastic, curious, and analytical',
  expertiseAreas: ['Artificial Intelligence', 'Machine Learning', 'Data Science'],
  avatarUrl: '/api/v1/casters/1/avatar',
  voiceSampleUrl: '/api/v1/casters/1/voice-sample',
  languageCode: 'en',
  voiceProvider: 'vibevoice',
  hasVoiceSample: true,  // Required for voice sample button to appear
};

// Helper to render with Toaster for toast messages
const renderWithToaster = (ui: React.ReactElement) => {
  return render(
    <>
      {ui}
      <Toaster />
    </>
  );
};

describe('CasterCard', () => {
  const mockOnSelect = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('Basic Rendering', () => {
    test('should render caster card with testid', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByTestId('caster-card-1')).toBeInTheDocument();
    });

    test('should display caster name', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('Alex Johnson')).toBeInTheDocument();
    });

    test('should display language code badge', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('en')).toBeInTheDocument();
    });

    test('should display personality traits preview', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText(/Enthusiastic, curious, and analytical/)).toBeInTheDocument();
    });

    test('should display expertise areas as tags', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('Artificial Intelligence')).toBeInTheDocument();
      expect(screen.getByText('Machine Learning')).toBeInTheDocument();
      expect(screen.getByText('Data Science')).toBeInTheDocument();
    });

    test('should show click for details hint', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('Click for details')).toBeInTheDocument();
    });
  });

  describe('Selection via Button', () => {
    test('should render selection button with testid', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByTestId('select-caster-1')).toBeInTheDocument();
    });

    test('should call onSelect when selection button clicked', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const selectButton = screen.getByTestId('select-caster-1');
      fireEvent.click(selectButton);

      expect(mockOnSelect).toHaveBeenCalledTimes(1);
    });

    test('should not call onSelect when selection button clicked and disabled', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          disabled={true}
          onSelect={mockOnSelect}
        />
      );

      const selectButton = screen.getByTestId('select-caster-1');
      fireEvent.click(selectButton);

      expect(mockOnSelect).not.toHaveBeenCalled();
    });

    test('should apply selected styling when selected', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={true}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      expect(card).toHaveClass('border-primary');
    });

    test('should have correct aria-label for selection button', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const selectButton = screen.getByTestId('select-caster-1');
      expect(selectButton).toHaveAttribute('aria-label', 'Select Alex Johnson as host');
    });

    test('should show deselect label when already selected', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={true}
          onSelect={mockOnSelect}
        />
      );

      const selectButton = screen.getByTestId('select-caster-1');
      expect(selectButton).toHaveAttribute('aria-label', 'Deselect Alex Johnson');
    });
  });

  describe('Details Popup (Clicking Card)', () => {
    test('should open popover when card is clicked', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        // Should show popover content
        const popoverContent = document.querySelector('[data-radix-popper-content-wrapper]');
        expect(popoverContent).toBeInTheDocument();
      });
    });

    test('should display full bio in popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText(/Tech expert with over 10 years/)).toBeInTheDocument();
      });
    });

    test('should display personality section in popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText('Personality')).toBeInTheDocument();
      });
    });

    test('should display expertise section in popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText('Expertise')).toBeInTheDocument();
      });
    });

    test('should display voice provider in popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText(/Voice: vibevoice/)).toBeInTheDocument();
      });
    });

    test('should not call onSelect when clicking card (popup opens instead)', () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      // onSelect should not be called when clicking card - use selection button
      expect(mockOnSelect).not.toHaveBeenCalled();
    });

    test('should have select button inside popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText('Select as host')).toBeInTheDocument();
      });
    });

    test('should show "Selected as host" in popover when already selected', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={true}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText('Selected as host')).toBeInTheDocument();
      });
    });
  });

  describe('Audio Play Button', () => {
    test('should render play button with testid when hovered and hasVoiceSample is true', () => {
      const casterWithVoiceSample = { ...mockCaster, hasVoiceSample: true };
      render(
        <CasterCard
          caster={casterWithVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Hover to show play button
      const card = screen.getByTestId('caster-card-1');
      fireEvent.mouseEnter(card);

      expect(screen.getByTestId('play-voice-1')).toBeInTheDocument();
    });

    test('should NOT render play button when hasVoiceSample is false', () => {
      const casterNoVoiceSample = { ...mockCaster, hasVoiceSample: false };
      render(
        <CasterCard
          caster={casterNoVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Hover to try to show play button
      const card = screen.getByTestId('caster-card-1');
      fireEvent.mouseEnter(card);

      // Play button should NOT be present
      expect(screen.queryByTestId('play-voice-1')).not.toBeInTheDocument();
    });

    test('should NOT render play button when hasVoiceSample is undefined', () => {
      const casterUndefinedVoiceSample = { ...mockCaster, hasVoiceSample: undefined };
      render(
        <CasterCard
          caster={casterUndefinedVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Hover to try to show play button
      const card = screen.getByTestId('caster-card-1');
      fireEvent.mouseEnter(card);

      // Play button should NOT be present (undefined treated as false)
      expect(screen.queryByTestId('play-voice-1')).not.toBeInTheDocument();
    });

    test('should show "No preview" when hasVoiceSample is false', () => {
      const casterNoVoiceSample = { ...mockCaster, hasVoiceSample: false };
      render(
        <CasterCard
          caster={casterNoVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('No preview')).toBeInTheDocument();
    });

    test('should show "Preview voice" when hasVoiceSample is true', () => {
      const casterWithVoiceSample = { ...mockCaster, hasVoiceSample: true };
      render(
        <CasterCard
          caster={casterWithVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('Preview voice')).toBeInTheDocument();
    });

    test('should render play button with testid when hovered', () => {
      const casterWithVoiceSample = { ...mockCaster, hasVoiceSample: true };
      render(
        <CasterCard
          caster={casterWithVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Hover to show play button
      const card = screen.getByTestId('caster-card-1');
      fireEvent.mouseEnter(card);

      expect(screen.getByTestId('play-voice-1')).toBeInTheDocument();
    });

    test('should have correct aria-label for play state', () => {
      const casterWithVoiceSample = { ...mockCaster, hasVoiceSample: true };
      render(
        <CasterCard
          caster={casterWithVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.mouseEnter(card);

      const playButton = screen.getByTestId('play-voice-1');
      expect(playButton).toHaveAttribute('aria-label', 'Play voice sample');
    });

    test('should not show play button when disabled even if hasVoiceSample is true', () => {
      const casterWithVoiceSample = { ...mockCaster, hasVoiceSample: true };
      render(
        <CasterCard
          caster={casterWithVoiceSample}
          mode="host"
          selected={false}
          disabled={true}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.mouseEnter(card);

      expect(screen.queryByTestId('play-voice-1')).not.toBeInTheDocument();
    });
  });

  describe('Voice Hint', () => {
    test('should show preview voice hint when hasVoiceSample is true', () => {
      const casterWithVoiceSample = { ...mockCaster, hasVoiceSample: true };
      render(
        <CasterCard
          caster={casterWithVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('Preview voice')).toBeInTheDocument();
    });

    test('should show "No preview" hint when hasVoiceSample is false', () => {
      const casterNoVoiceSample = { ...mockCaster, hasVoiceSample: false };
      render(
        <CasterCard
          caster={casterNoVoiceSample}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByText('No preview')).toBeInTheDocument();
    });
  });

  describe('Mode Styling', () => {
    test('should show host mode badge in popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText('host')).toBeInTheDocument();
      });
    });

    test('should show guest mode badge in popover', async () => {
      render(
        <CasterCard
          caster={mockCaster}
          mode="guest"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        expect(screen.getByText('guest')).toBeInTheDocument();
      });
    });
  });

  describe('Optional Fields', () => {
    test('should handle caster without bio', () => {
      const casterNoBio = { ...mockCaster, casterBio: undefined };

      render(
        <CasterCard
          caster={casterNoBio}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByTestId('caster-card-1')).toBeInTheDocument();
    });

    test('should handle caster without expertise areas', () => {
      const casterNoExpertise = { ...mockCaster, expertiseAreas: undefined };

      render(
        <CasterCard
          caster={casterNoExpertise}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      expect(screen.getByTestId('caster-card-1')).toBeInTheDocument();
    });

    test('should handle caster without voice provider', async () => {
      const casterNoProvider = { ...mockCaster, voiceProvider: undefined };

      render(
        <CasterCard
          caster={casterNoProvider}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      const card = screen.getByTestId('caster-card-1');
      fireEvent.click(card);

      await waitFor(() => {
        // Should not show voice provider section
        expect(screen.queryByText(/Voice:/)).not.toBeInTheDocument();
      });
    });
  });

  // F108: Profile Picture URL Tests
  describe('F108: Profile Picture URL Fix', () => {
    test('should use profilePic for avatar URL when available', () => {
      const casterWithProfilePic = {
        ...mockCaster,
        profilePic: 'technology-ai_alex_johnson.jpeg',
      };

      render(
        <CasterCard
          caster={casterWithProfilePic}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Avatar should use the profilePic path
      const avatar = screen.getByRole('img', { name: /Alex Johnson/i });
      expect(avatar).toHaveAttribute('src', '/assets/caster_pics/technology-ai_alex_johnson.jpeg');
    });

    test('should fall back to default avatar when profilePic is null', () => {
      const casterWithoutPic = {
        ...mockCaster,
        profilePic: null,
        avatarUrl: undefined,
      };

      render(
        <CasterCard
          caster={casterWithoutPic}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Avatar should use default
      const avatar = screen.getByRole('img', { name: /Alex Johnson/i });
      expect(avatar).toHaveAttribute('src', '/assets/default_caster_logo.png');
    });

    test('should fall back to default avatar when profilePic is undefined', () => {
      const casterNoPic = {
        ...mockCaster,
        profilePic: undefined,
        avatarUrl: undefined,
      };

      render(
        <CasterCard
          caster={casterNoPic}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Avatar should use default
      const avatar = screen.getByRole('img', { name: /Alex Johnson/i });
      expect(avatar).toHaveAttribute('src', '/assets/default_caster_logo.png');
    });

    test('should prefer profilePic over avatarUrl when both are present', () => {
      const casterWithBoth = {
        ...mockCaster,
        profilePic: 'technology-ai_alex_johnson.jpeg',
        avatarUrl: '/api/v1/casters/1/avatar',
      };

      render(
        <CasterCard
          caster={casterWithBoth}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Should use profilePic, not avatarUrl
      const avatar = screen.getByRole('img', { name: /Alex Johnson/i });
      expect(avatar).toHaveAttribute('src', '/assets/caster_pics/technology-ai_alex_johnson.jpeg');
    });

    test('should fall back to avatarUrl if profilePic is not present but avatarUrl is', () => {
      const casterWithAvatarUrl = {
        ...mockCaster,
        profilePic: undefined,
        avatarUrl: 'https://example.com/custom-avatar.png',
      };

      render(
        <CasterCard
          caster={casterWithAvatarUrl}
          mode="host"
          selected={false}
          onSelect={mockOnSelect}
        />
      );

      // Should use avatarUrl
      const avatar = screen.getByRole('img', { name: /Alex Johnson/i });
      expect(avatar).toHaveAttribute('src', 'https://example.com/custom-avatar.png');
    });
  });
});
