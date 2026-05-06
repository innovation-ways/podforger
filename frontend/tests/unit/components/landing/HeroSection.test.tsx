/**
 * HeroSection Unit Tests
 * Tests for soundwave animation visibility fix
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { HeroSection } from '@/components/landing/HeroSection';

// Mock Next.js Link
jest.mock('next/link', () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

describe('HeroSection', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders the hero section', () => {
    render(<HeroSection />);
    expect(screen.getByTestId('hero-section')).toBeInTheDocument();
  });

  it('renders the main headline', () => {
    render(<HeroSection />);
    expect(screen.getByText('Turn News Into')).toBeInTheDocument();
    expect(screen.getByText('Engaging Podcasts')).toBeInTheDocument();
  });

  describe('Layout Fixes - Soundwave Animation Visibility', () => {
    it('renders soundwave decorations with enhanced opacity', () => {
      const { container } = render(<HeroSection />);

      // Find elements with opacity-30 class (enhanced from opacity-10)
      const soundwaveContainers = container.querySelectorAll('.opacity-30');

      // Should have 2 soundwave decorations (left and right)
      expect(soundwaveContainers.length).toBeGreaterThanOrEqual(2);
    });

    it('soundwave containers are hidden on mobile', () => {
      const { container } = render(<HeroSection />);

      // Soundwave decorations should have hidden lg:block classes
      const soundwaveContainers = container.querySelectorAll('.opacity-30.hidden.lg\\:block');

      expect(soundwaveContainers.length).toBeGreaterThanOrEqual(2);
    });

    it('soundwave decorations are positioned correctly', () => {
      const { container } = render(<HeroSection />);

      // Find all absolute positioned elements with opacity-30
      const soundwaves = Array.from(container.querySelectorAll('.absolute.opacity-30'));

      // Should have soundwave elements
      expect(soundwaves.length).toBeGreaterThan(0);
    });

    it('soundwave bars have enhanced color visibility', () => {
      const { container } = render(<HeroSection />);

      // Soundwave bars should have bg-primary or dark:bg-primary/80
      const soundwaveBars = container.querySelectorAll('.bg-primary, [class*="dark:bg-primary"]');

      // Should have multiple bars (10 bars per soundwave visual)
      expect(soundwaveBars.length).toBeGreaterThan(0);
    });

    it('soundwave bars are rounded', () => {
      const { container } = render(<HeroSection />);

      // Soundwave bars should have rounded-full class
      const roundedBars = container.querySelectorAll('.rounded-full.bg-primary');

      expect(roundedBars.length).toBeGreaterThan(0);
    });
  });

  describe('CTA Buttons', () => {
    it('renders Start Creating Free button', () => {
      render(<HeroSection />);
      expect(screen.getByText('Start Creating Free')).toBeInTheDocument();
    });

    it('renders Listen to a Sample button', () => {
      render(<HeroSection />);
      expect(screen.getByTestId('audio-preview-button')).toBeInTheDocument();
    });
  });

  describe('Value Props', () => {
    it('renders all value propositions', () => {
      render(<HeroSection />);

      expect(screen.getByText('Personalized to your interests')).toBeInTheDocument();
      expect(screen.getByText('Scheduled delivery, your time')).toBeInTheDocument();
      expect(screen.getByText('Fresh content, always current')).toBeInTheDocument();
    });
  });
});
