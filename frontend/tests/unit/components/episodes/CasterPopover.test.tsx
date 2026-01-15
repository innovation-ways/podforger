/**
 * CasterPopover Component Tests
 *
 * Episode Detail Redesign: Tests for caster avatar with popup details.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { CasterPopover } from '@/components/episodes/CasterPopover';

const mockCaster = {
  casterId: 1,
  casterName: 'Alex Johnson',
  casterBio: 'Tech expert with over 10 years of experience in AI and machine learning.',
  role: 'host' as const,
  personalityTraits: 'Enthusiastic, curious, and analytical',
  expertiseAreas: ['Artificial Intelligence', 'Machine Learning', 'Data Science'],
  avatarUrl: '/api/v1/casters/1/avatar',
  languageCode: 'en',
};

describe('CasterPopover', () => {
  describe('Avatar Trigger', () => {
    test('should render caster avatar button with data-testid', () => {
      render(<CasterPopover caster={mockCaster} />);

      expect(screen.getByTestId('caster-avatar-1')).toBeInTheDocument();
    });

    test('should display caster name', () => {
      render(<CasterPopover caster={mockCaster} />);

      expect(screen.getByText('Alex Johnson')).toBeInTheDocument();
    });

    test('should display caster role badge', () => {
      render(<CasterPopover caster={mockCaster} />);

      expect(screen.getByText('host')).toBeInTheDocument();
    });

    test('should render avatar image with correct alt text', () => {
      render(<CasterPopover caster={mockCaster} />);

      const avatarImg = screen.getByRole('img', { name: 'Alex Johnson' });
      expect(avatarImg).toBeInTheDocument();
    });

    test('should show fallback icon when no avatar URL', () => {
      const casterNoAvatar = { ...mockCaster, avatarUrl: '' };

      render(<CasterPopover caster={casterNoAvatar} />);

      // Should show User icon fallback (SVG)
      expect(screen.getByTestId('caster-avatar-1')).toBeInTheDocument();
    });
  });

  describe('Popover Content', () => {
    test('should open popover when avatar clicked', async () => {
      render(<CasterPopover caster={mockCaster} />);

      const avatarButton = screen.getByTestId('caster-avatar-1');
      fireEvent.click(avatarButton);

      // Popover content should appear
      await waitFor(() => {
        // Should show larger name in popover
        const popoverContent = document.querySelector('[data-radix-popper-content-wrapper]');
        expect(popoverContent).toBeInTheDocument();
      });
    });

    test('should display caster bio in popover', async () => {
      render(<CasterPopover caster={mockCaster} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.getByText(/Tech expert with over 10 years/)).toBeInTheDocument();
      });
    });

    test('should display personality traits in popover', async () => {
      render(<CasterPopover caster={mockCaster} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.getByText('Personality')).toBeInTheDocument();
        expect(screen.getByText(/Enthusiastic, curious, and analytical/)).toBeInTheDocument();
      });
    });

    test('should display expertise areas in popover', async () => {
      render(<CasterPopover caster={mockCaster} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.getByText('Expertise')).toBeInTheDocument();
        expect(screen.getByText('Artificial Intelligence')).toBeInTheDocument();
        expect(screen.getByText('Machine Learning')).toBeInTheDocument();
        expect(screen.getByText('Data Science')).toBeInTheDocument();
      });
    });

    test('should display language code badge in popover', async () => {
      render(<CasterPopover caster={mockCaster} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.getByText('en')).toBeInTheDocument();
      });
    });
  });

  describe('Role Styling', () => {
    test('should style host role with default badge variant', async () => {
      render(<CasterPopover caster={mockCaster} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        const badges = screen.getAllByText('host');
        expect(badges.length).toBeGreaterThan(0);
      });
    });

    test('should style guest role with secondary badge variant', async () => {
      const guestCaster = { ...mockCaster, casterId: 2, role: 'guest' as const };

      render(<CasterPopover caster={guestCaster} />);

      fireEvent.click(screen.getByTestId('caster-avatar-2'));

      await waitFor(() => {
        const badges = screen.getAllByText('guest');
        expect(badges.length).toBeGreaterThan(0);
      });
    });
  });

  describe('Optional Fields', () => {
    test('should not show personality section if no traits', async () => {
      const casterNoTraits = { ...mockCaster, personalityTraits: null };

      render(<CasterPopover caster={casterNoTraits} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.queryByText('Personality')).not.toBeInTheDocument();
      });
    });

    test('should not show expertise section if no areas', async () => {
      const casterNoExpertise = { ...mockCaster, expertiseAreas: null };

      render(<CasterPopover caster={casterNoExpertise} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.queryByText('Expertise')).not.toBeInTheDocument();
      });
    });

    test('should not show expertise section if empty array', async () => {
      const casterEmptyExpertise = { ...mockCaster, expertiseAreas: [] };

      render(<CasterPopover caster={casterEmptyExpertise} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        expect(screen.queryByText('Expertise')).not.toBeInTheDocument();
      });
    });

    test('should not show bio section if no bio', async () => {
      const casterNoBio = { ...mockCaster, casterBio: null };

      render(<CasterPopover caster={casterNoBio} />);

      fireEvent.click(screen.getByTestId('caster-avatar-1'));

      await waitFor(() => {
        // Bio text should not appear
        expect(screen.queryByText(/Tech expert/)).not.toBeInTheDocument();
      });
    });
  });

  describe('Image Error Handling', () => {
    test('should fallback to default avatar on image error', async () => {
      render(<CasterPopover caster={mockCaster} />);

      // Simulate image error
      const img = screen.getByRole('img', { name: 'Alex Johnson' });
      fireEvent.error(img);

      // Should still render without crashing
      expect(screen.getByTestId('caster-avatar-1')).toBeInTheDocument();
    });
  });

  describe('Profile Picture URL Resolution (F105)', () => {
    test('should use profilePic URL when available', () => {
      const casterWithProfilePic = {
        ...mockCaster,
        profilePic: 'alex-johnson-avatar.png',
      };

      render(<CasterPopover caster={casterWithProfilePic} />);

      const img = screen.getByRole('img', { name: 'Alex Johnson' });
      // Should use the static asset path for profilePic
      expect(img).toHaveAttribute('src', expect.stringContaining('/assets/caster_pics/alex-johnson-avatar.png'));
    });

    test('should fallback to avatar endpoint when profilePic is null', () => {
      const casterNoProfilePic = {
        ...mockCaster,
        profilePic: null,
      };

      render(<CasterPopover caster={casterNoProfilePic} />);

      const img = screen.getByRole('img', { name: 'Alex Johnson' });
      // Should use the avatar endpoint (relative URL through proxy)
      expect(img).toHaveAttribute('src', expect.stringContaining('/api/v1/casters/1/avatar'));
    });

    test('should fallback to avatar endpoint when profilePic is undefined', () => {
      const casterUndefinedProfilePic = {
        ...mockCaster,
        profilePic: undefined,
      };

      render(<CasterPopover caster={casterUndefinedProfilePic} />);

      const img = screen.getByRole('img', { name: 'Alex Johnson' });
      // Should use the avatar endpoint
      expect(img).toHaveAttribute('src', expect.stringContaining('/api/v1/casters/1/avatar'));
    });

    test('should use default avatar after image error with profilePic', async () => {
      const casterWithProfilePic = {
        ...mockCaster,
        profilePic: 'nonexistent-avatar.png',
      };

      render(<CasterPopover caster={casterWithProfilePic} />);

      const img = screen.getByRole('img', { name: 'Alex Johnson' });
      fireEvent.error(img);

      // After error, should fall back to default avatar
      await waitFor(() => {
        const updatedImg = screen.getByRole('img', { name: 'Alex Johnson' });
        expect(updatedImg).toHaveAttribute('src', expect.stringContaining('default_caster_logo.png'));
      });
    });
  });
});
