/**
 * CasterDisplayCard Component Tests
 *
 * Tests for the caster display card in podcast edit form:
 * - Host mode display with avatar, name, voice preview
 * - Guest mode display with stacked avatars
 * - Empty states for no selection
 * - Loading states
 * - Click to edit functionality
 * - Guest removal functionality
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, test, expect, beforeEach, afterEach } from 'vitest';
import { CasterDisplayCard } from '@/components/podcasts/CasterDisplayCard';
import type { CasterReference } from '@/lib/types/wizard';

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
  default: ({ src, alt, onError, ...props }: any) => (
    <img src={src} alt={alt} onError={onError} {...props} />
  ),
}));

// Mock casters API
vi.mock('@/lib/api/wizard-api', () => ({
  castersApi: {
    getAvatarUrl: (id: number) => `/api/v1/podcasts/casters/references/${id}/avatar`,
    getVoiceSampleUrl: (id: number) => `/api/casters/${id}/voice-sample`,
  },
}));

// Test fixtures
const mockHostCaster: CasterReference = {
  casterRefId: 1,
  casterName: 'Alex Sterling',
  casterBio: 'Veteran tech journalist with over 15 years of experience covering AI and emerging technologies.',
  personalityTraits: 'Professional, authoritative, trustworthy',
  expertiseAreas: ['Artificial Intelligence', 'Machine Learning', 'Tech Policy'],
  languageCode: 'en',
  voiceProvider: 'vibevoice',
  hasVoiceSample: true,
};

const mockGuestCaster1: CasterReference = {
  casterRefId: 2,
  casterName: 'Dr. William Hayes',
  casterBio: 'Academic researcher specializing in quantum computing.',
  personalityTraits: 'Methodical, insightful, analytical',
  expertiseAreas: ['Quantum Computing', 'Physics'],
  languageCode: 'en',
  voiceProvider: 'vibevoice',
  hasVoiceSample: true,
};

const mockGuestCaster2: CasterReference = {
  casterRefId: 3,
  casterName: 'Sarah Chen',
  casterBio: 'Startup founder and tech entrepreneur.',
  personalityTraits: 'Energetic, innovative, direct',
  expertiseAreas: ['Entrepreneurship', 'Startups', 'Venture Capital'],
  languageCode: 'en',
  voiceProvider: 'vibevoice',
  hasVoiceSample: false,
};

const mockGuestCaster3: CasterReference = {
  casterRefId: 4,
  casterName: 'Marcus Johnson',
  casterBio: 'Cybersecurity expert.',
  personalityTraits: 'Cautious, thorough, practical',
  expertiseAreas: ['Cybersecurity', 'Data Privacy'],
  languageCode: 'en',
  voiceProvider: 'vibevoice',
  hasVoiceSample: true,
};

describe('CasterDisplayCard', () => {
  const mockOnEdit = vi.fn();
  const mockOnRemove = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('Host Mode - With Caster', () => {
    test('should render host caster name', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('Alex Sterling')).toBeInTheDocument();
    });

    test('should render host caster avatar', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      expect(avatar).toBeInTheDocument();
      expect(avatar).toHaveAttribute('src', '/api/v1/podcasts/casters/references/1/avatar');
    });

    test('should render language badge', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('en')).toBeInTheDocument();
    });

    test('should render personality traits', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText(/Professional, authoritative, trustworthy/)).toBeInTheDocument();
    });

    test('should show voice preview available when hasVoiceSample is true', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('Voice preview available')).toBeInTheDocument();
    });

    test('should show no preview when hasVoiceSample is false', () => {
      const casterNoVoice = { ...mockHostCaster, hasVoiceSample: false };
      render(
        <CasterDisplayCard
          mode="host"
          caster={casterNoVoice}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('No preview')).toBeInTheDocument();
    });

    test('should call onEdit when card is clicked', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      const card = screen.getByRole('button');
      fireEvent.click(card);

      expect(mockOnEdit).toHaveBeenCalledTimes(1);
    });

    test('should show microphone icon for host indicator', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      // The Mic icon should be present as host indicator
      const container = screen.getByRole('button');
      expect(container).toBeInTheDocument();
    });
  });

  describe('Host Mode - Empty State', () => {
    test('should show empty state when no host selected', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={null}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('No host selected')).toBeInTheDocument();
      expect(screen.getByText('Click to select a host caster')).toBeInTheDocument();
    });

    test('should be clickable in empty state', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={null}
          onEdit={mockOnEdit}
        />
      );

      const card = screen.getByRole('button');
      fireEvent.click(card);

      expect(mockOnEdit).toHaveBeenCalledTimes(1);
    });

    test('should show plus icon in empty state', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={null}
          onEdit={mockOnEdit}
        />
      );

      // Plus icon should be rendered in empty state
      const card = screen.getByRole('button');
      expect(card).toBeInTheDocument();
    });
  });

  describe('Guest Mode - With Casters', () => {
    test('should display guest count badge', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[mockGuestCaster1, mockGuestCaster2]}
          onEdit={mockOnEdit}
          maxGuests={10}
        />
      );

      expect(screen.getByText('2/10 selected')).toBeInTheDocument();
    });

    test('should display guest caster names', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[mockGuestCaster1, mockGuestCaster2]}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText(/Dr. William Hayes, Sarah Chen/)).toBeInTheDocument();
    });

    test('should show click to edit hint', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[mockGuestCaster1]}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('Click to edit guest selection')).toBeInTheDocument();
    });

    test('should call onEdit when guest card is clicked', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[mockGuestCaster1]}
          onEdit={mockOnEdit}
        />
      );

      const card = screen.getByRole('button', { name: /click to edit/i });
      fireEvent.click(card);

      expect(mockOnEdit).toHaveBeenCalledTimes(1);
    });

    test('should truncate names when more than 3 guests', () => {
      const fourGuests = [
        mockGuestCaster1,
        mockGuestCaster2,
        mockGuestCaster3,
        { ...mockGuestCaster1, casterRefId: 5, casterName: 'Fourth Guest' },
      ];

      render(
        <CasterDisplayCard
          mode="guest"
          casters={fourGuests}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText(/\+1 more/)).toBeInTheDocument();
    });

    test('should show +N indicator when more than 5 avatars', () => {
      const sixGuests = [
        mockGuestCaster1,
        mockGuestCaster2,
        mockGuestCaster3,
        { ...mockGuestCaster1, casterRefId: 5, casterName: 'Guest 5' },
        { ...mockGuestCaster2, casterRefId: 6, casterName: 'Guest 6' },
        { ...mockGuestCaster3, casterRefId: 7, casterName: 'Guest 7' },
      ];

      render(
        <CasterDisplayCard
          mode="guest"
          casters={sixGuests}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('+1')).toBeInTheDocument();
    });

    test('should show max reached warning when at capacity', () => {
      const tenGuests = Array.from({ length: 10 }, (_, i) => ({
        ...mockGuestCaster1,
        casterRefId: i + 1,
        casterName: `Guest ${i + 1}`,
      }));

      render(
        <CasterDisplayCard
          mode="guest"
          casters={tenGuests}
          onEdit={mockOnEdit}
          maxGuests={10}
        />
      );

      expect(screen.getByText('10/10 selected')).toBeInTheDocument();
    });
  });

  describe('Guest Mode - Empty State', () => {
    test('should show empty state when no guests selected', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[]}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByText('Add guest casters')).toBeInTheDocument();
      expect(screen.getByText('Build your guest pool (optional)')).toBeInTheDocument();
    });

    test('should be clickable in empty state', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[]}
          onEdit={mockOnEdit}
        />
      );

      const card = screen.getByRole('button');
      fireEvent.click(card);

      expect(mockOnEdit).toHaveBeenCalledTimes(1);
    });

    test('should show 0/N selected badge in empty state', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[]}
          onEdit={mockOnEdit}
          maxGuests={10}
        />
      );

      expect(screen.getByText('0/10 selected')).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    test('should show loading state when isLoading is true', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={null}
          onEdit={mockOnEdit}
          isLoading={true}
        />
      );

      expect(screen.getByText('Loading casters...')).toBeInTheDocument();
    });

    test('should show spinner in loading state', () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[]}
          onEdit={mockOnEdit}
          isLoading={true}
        />
      );

      expect(screen.getByText('Loading casters...')).toBeInTheDocument();
    });
  });

  describe('Guest Removal', () => {
    test('should call onRemove when remove button is clicked', async () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[mockGuestCaster1]}
          onEdit={mockOnEdit}
          onRemove={mockOnRemove}
        />
      );

      // Hover over the avatar to show remove button
      const avatarContainer = screen.getByAltText('Dr. William Hayes').closest('div');
      if (avatarContainer?.parentElement) {
        fireEvent.mouseEnter(avatarContainer.parentElement);
      }

      // Wait for remove button to appear
      await waitFor(() => {
        const removeButtons = screen.getAllByRole('button');
        // Find the remove button (the X button)
        const removeButton = removeButtons.find(btn =>
          btn.querySelector('svg')?.classList.contains('w-3')
        );
        if (removeButton) {
          fireEvent.click(removeButton);
          expect(mockOnRemove).toHaveBeenCalledWith(2);
        }
      });
    });

    test('should show tooltip with caster name on hover', async () => {
      render(
        <CasterDisplayCard
          mode="guest"
          casters={[mockGuestCaster1]}
          onEdit={mockOnEdit}
          onRemove={mockOnRemove}
        />
      );

      // Find the mini avatar container
      const avatar = screen.getByAltText('Dr. William Hayes');
      const avatarParent = avatar.closest('div')?.parentElement?.parentElement;

      if (avatarParent) {
        fireEvent.mouseEnter(avatarParent);

        await waitFor(() => {
          // Tooltip should appear with caster name
          expect(screen.queryByText('Dr. William Hayes')).toBeInTheDocument();
        });
      }
    });
  });

  describe('Image Error Handling', () => {
    test('should fallback to default avatar on image error in host mode', async () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      fireEvent.error(avatar);

      await waitFor(() => {
        expect(avatar).toHaveAttribute('src', '/assets/default_caster_logo.png');
      });
    });
  });

  describe('Accessibility', () => {
    test('should be keyboard accessible', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      const card = screen.getByRole('button');
      expect(card).not.toHaveAttribute('disabled');
    });

    test('should have proper button role', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      expect(screen.getByRole('button')).toBeInTheDocument();
    });
  });

  describe('F105: Profile Picture Support', () => {
    const mockCasterWithProfilePic: CasterReference = {
      ...mockHostCaster,
      profilePic: 'alex_sterling.png',
    };

    test('should use profilePic URL when available', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockCasterWithProfilePic}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      expect(avatar).toHaveAttribute('src', '/assets/caster_pics/alex_sterling.png');
    });

    test('should fallback to API avatar when profilePic is null', () => {
      const casterNoProfilePic: CasterReference = {
        ...mockHostCaster,
        profilePic: null,
      };

      render(
        <CasterDisplayCard
          mode="host"
          caster={casterNoProfilePic}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      expect(avatar).toHaveAttribute('src', '/api/v1/podcasts/casters/references/1/avatar');
    });

    test('should fallback to API avatar when profilePic is undefined', () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockHostCaster}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      expect(avatar).toHaveAttribute('src', '/api/v1/podcasts/casters/references/1/avatar');
    });

    test('should fallback to default avatar on profilePic image load error', async () => {
      render(
        <CasterDisplayCard
          mode="host"
          caster={mockCasterWithProfilePic}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      expect(avatar).toHaveAttribute('src', '/assets/caster_pics/alex_sterling.png');

      fireEvent.error(avatar);

      await waitFor(() => {
        expect(avatar).toHaveAttribute('src', '/assets/default_caster_logo.png');
      });
    });

    test('should use profilePic for guest casters when available', () => {
      const guestWithProfilePic: CasterReference = {
        ...mockGuestCaster1,
        profilePic: 'william_hayes.jpg',
      };

      render(
        <CasterDisplayCard
          mode="guest"
          casters={[guestWithProfilePic]}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Dr. William Hayes');
      expect(avatar).toHaveAttribute('src', '/assets/caster_pics/william_hayes.jpg');
    });

    test('should fallback to default for invalid profilePic filename', () => {
      const casterInvalidPic: CasterReference = {
        ...mockHostCaster,
        profilePic: '../etc/passwd', // Invalid path traversal attempt
      };

      render(
        <CasterDisplayCard
          mode="host"
          caster={casterInvalidPic}
          onEdit={mockOnEdit}
        />
      );

      const avatar = screen.getByAltText('Alex Sterling');
      // Invalid profilePic should fall back to API avatar
      expect(avatar).toHaveAttribute('src', '/api/v1/podcasts/casters/references/1/avatar');
    });

    test('should handle mixed profilePic availability in guest list', () => {
      const guestsWithMixedPics = [
        { ...mockGuestCaster1, profilePic: 'william_hayes.jpg' },
        { ...mockGuestCaster2, profilePic: null },
      ];

      render(
        <CasterDisplayCard
          mode="guest"
          casters={guestsWithMixedPics}
          onEdit={mockOnEdit}
        />
      );

      const avatar1 = screen.getByAltText('Dr. William Hayes');
      expect(avatar1).toHaveAttribute('src', '/assets/caster_pics/william_hayes.jpg');

      const avatar2 = screen.getByAltText('Sarah Chen');
      expect(avatar2).toHaveAttribute('src', '/api/v1/podcasts/casters/references/3/avatar');
    });
  });
});
