/**
 * VideoIntroSection Unit Tests
 *
 * Tests for the video introduction section on the landing page
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { VideoIntroSection } from '@/components/landing/VideoIntroSection';

// Mock HTMLMediaElement methods
Object.defineProperty(window.HTMLMediaElement.prototype, 'play', {
  configurable: true,
  value: vi.fn().mockResolvedValue(undefined),
});

Object.defineProperty(window.HTMLMediaElement.prototype, 'pause', {
  configurable: true,
  value: vi.fn(),
});

// Mock fullscreen API
Object.defineProperty(document, 'exitFullscreen', {
  configurable: true,
  value: vi.fn(),
});

Object.defineProperty(Element.prototype, 'requestFullscreen', {
  configurable: true,
  value: vi.fn(),
});

describe('VideoIntroSection', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders the video intro section', () => {
      render(<VideoIntroSection />);
      expect(screen.getByTestId('video-intro-section')).toBeInTheDocument();
    });

    it('renders the section heading', () => {
      render(<VideoIntroSection />);
      expect(screen.getByText(/See/)).toBeInTheDocument();
      expect(screen.getByText(/PodForger/)).toBeInTheDocument();
      expect(screen.getByText(/in Action/)).toBeInTheDocument();
    });

    it('renders the video introduction badge', () => {
      render(<VideoIntroSection />);
      expect(screen.getByText('Video Introduction')).toBeInTheDocument();
    });

    it('renders the description text', () => {
      render(<VideoIntroSection />);
      expect(
        screen.getByText(/Watch how easy it is to transform your favorite topics/)
      ).toBeInTheDocument();
    });

    it('renders the video element', () => {
      render(<VideoIntroSection />);
      const video = screen.getByLabelText('PodForger introduction video');
      expect(video).toBeInTheDocument();
      expect(video).toHaveAttribute('src', '/assets/podforger-intro.mp4');
    });

    it('renders feature hints below video', () => {
      render(<VideoIntroSection />);
      expect(screen.getByText('Quick Setup')).toBeInTheDocument();
      expect(screen.getByText('AI-Powered')).toBeInTheDocument();
      expect(screen.getByText('Listen Anywhere')).toBeInTheDocument();
    });
  });

  describe('Video Controls', () => {
    it('renders play button', () => {
      render(<VideoIntroSection />);
      const playButton = screen.getByRole('button', { name: /play video/i });
      expect(playButton).toBeInTheDocument();
    });

    it('renders mute button', () => {
      render(<VideoIntroSection />);
      const muteButton = screen.getByRole('button', { name: /unmute/i });
      expect(muteButton).toBeInTheDocument();
    });

    it('renders fullscreen button', () => {
      render(<VideoIntroSection />);
      const fullscreenButton = screen.getByRole('button', { name: /toggle fullscreen/i });
      expect(fullscreenButton).toBeInTheDocument();
    });

    it('renders progress bar', () => {
      render(<VideoIntroSection />);
      const progressBar = screen.getByRole('slider', { name: /video progress/i });
      expect(progressBar).toBeInTheDocument();
    });
  });

  describe('Play/Pause Functionality', () => {
    it('plays video when play button is clicked', async () => {
      render(<VideoIntroSection />);
      const playButton = screen.getByRole('button', { name: /play video/i });

      fireEvent.click(playButton);

      await waitFor(() => {
        expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled();
      });
    });

    it('pauses video when pause button is clicked', async () => {
      render(<VideoIntroSection />);
      const playButton = screen.getByRole('button', { name: /play video/i });

      // Play first
      fireEvent.click(playButton);

      await waitFor(() => {
        expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled();
      });

      // Find and click pause (use getAllByRole and get first one - the controls bar button)
      const pauseButtons = screen.getAllByRole('button', { name: /pause/i });
      fireEvent.click(pauseButtons[0]);

      expect(window.HTMLMediaElement.prototype.pause).toHaveBeenCalled();
    });
  });

  describe('Mute Functionality', () => {
    it('video starts muted', () => {
      render(<VideoIntroSection />);
      const video = screen.getByLabelText('PodForger introduction video') as HTMLVideoElement;
      expect(video.muted).toBe(true);
    });

    it('unmute button is shown initially', () => {
      render(<VideoIntroSection />);
      expect(screen.getByRole('button', { name: /unmute/i })).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('has proper aria-labelledby on section', () => {
      render(<VideoIntroSection />);
      const section = screen.getByTestId('video-intro-section');
      expect(section).toHaveAttribute('aria-labelledby', 'video-intro-heading');
    });

    it('heading has correct id for aria reference', () => {
      render(<VideoIntroSection />);
      const heading = screen.getByRole('heading', { level: 2 });
      expect(heading).toHaveAttribute('id', 'video-intro-heading');
    });

    it('video has aria-label', () => {
      render(<VideoIntroSection />);
      const video = screen.getByLabelText('PodForger introduction video');
      expect(video).toBeInTheDocument();
    });

    it('all control buttons have aria-labels', () => {
      render(<VideoIntroSection />);

      expect(screen.getByRole('button', { name: /play video/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /unmute/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /toggle fullscreen/i })).toBeInTheDocument();
    });

    it('progress bar has proper ARIA attributes', () => {
      render(<VideoIntroSection />);
      const progressBar = screen.getByRole('slider', { name: /video progress/i });

      expect(progressBar).toHaveAttribute('aria-valuemin', '0');
      expect(progressBar).toHaveAttribute('aria-valuemax', '100');
      expect(progressBar).toHaveAttribute('aria-valuenow');
    });
  });

  describe('Styling and Layout', () => {
    it('applies custom className when provided', () => {
      render(<VideoIntroSection className="custom-class" />);
      const section = screen.getByTestId('video-intro-section');
      expect(section).toHaveClass('custom-class');
    });

    it('has section-padding class for consistent spacing', () => {
      render(<VideoIntroSection />);
      const section = screen.getByTestId('video-intro-section');
      expect(section).toHaveClass('section-padding');
    });

    it('renders decorative sound wave elements', () => {
      const { container } = render(<VideoIntroSection />);
      // Sound wave decorations should exist (hidden on mobile)
      const soundWaves = container.querySelectorAll('.hidden.md\\:block');
      expect(soundWaves.length).toBeGreaterThanOrEqual(2);
    });

    it('video container has glass-elevated styling', () => {
      const { container } = render(<VideoIntroSection />);
      const glassContainer = container.querySelector('.glass-elevated');
      expect(glassContainer).toBeInTheDocument();
    });

    it('video has aspect-video ratio', () => {
      const { container } = render(<VideoIntroSection />);
      const aspectContainer = container.querySelector('.aspect-video');
      expect(aspectContainer).toBeInTheDocument();
    });
  });

  describe('Video Element Attributes', () => {
    it('video has playsInline attribute for mobile', () => {
      render(<VideoIntroSection />);
      const video = screen.getByLabelText('PodForger introduction video');
      expect(video).toHaveAttribute('playsinline');
    });

    it('video has preload metadata', () => {
      render(<VideoIntroSection />);
      const video = screen.getByLabelText('PodForger introduction video');
      expect(video).toHaveAttribute('preload', 'metadata');
    });

    it('video has correct source path', () => {
      render(<VideoIntroSection />);
      const video = screen.getByLabelText('PodForger introduction video');
      expect(video).toHaveAttribute('src', '/assets/podforger-intro.mp4');
    });
  });
});
