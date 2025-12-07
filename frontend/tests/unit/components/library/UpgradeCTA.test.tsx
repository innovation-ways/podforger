/**
 * 🔴 RED PHASE: UpgradeCTA Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the upgrade call-to-action (Free users)
 */

import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { UpgradeCTA } from '@/components/library/UpgradeCTA';

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href, ...props }: { children: React.ReactNode; href: string }) => (
    React.createElement('a', { href, ...props }, children)
  ),
}));

// ============================================================================
// Tests
// ============================================================================

describe('UpgradeCTA', () => {
  // ============================================================================
  // Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render unlock heading', () => {
      render(<UpgradeCTA />);
      expect(screen.getByText(/Unlock Podcast Analytics/i)).toBeInTheDocument();
    });

    it('should render description text', () => {
      render(<UpgradeCTA />);
      expect(
        screen.getByText(/Upgrade to Pro to see subscriber counts/i)
      ).toBeInTheDocument();
    });

    it('should render crown icon', () => {
      const { container } = render(<UpgradeCTA />);
      // Crown icon should be present (lucide-react Crown icon)
      const svg = container.querySelector('svg');
      expect(svg).toBeInTheDocument();
    });

    it('should render upgrade button', () => {
      render(<UpgradeCTA />);
      expect(screen.getByRole('link', { name: /upgrade to pro/i })).toBeInTheDocument();
    });

    it('should link to pricing page', () => {
      render(<UpgradeCTA />);
      const link = screen.getByRole('link', { name: /upgrade to pro/i });
      expect(link).toHaveAttribute('href', '/pricing');
    });
  });

  // ============================================================================
  // Feature List Tests
  // ============================================================================

  describe('Feature List', () => {
    it('should show Subscriber Count feature', () => {
      render(<UpgradeCTA />);
      expect(screen.getByText(/Subscriber Count/i)).toBeInTheDocument();
    });

    it('should show Play Statistics feature', () => {
      render(<UpgradeCTA />);
      expect(screen.getByText(/Play Statistics/i)).toBeInTheDocument();
    });

    it('should show Publish Publicly feature', () => {
      render(<UpgradeCTA />);
      expect(screen.getByText(/Publish Publicly/i)).toBeInTheDocument();
    });

    it('should render feature icons', () => {
      const { container } = render(<UpgradeCTA />);
      // Should have multiple SVG icons for features
      const icons = container.querySelectorAll('svg');
      expect(icons.length).toBeGreaterThan(1);
    });
  });

  // ============================================================================
  // Styling Tests
  // ============================================================================

  describe('Styling', () => {
    it('should have dashed border styling', () => {
      const { container } = render(<UpgradeCTA />);
      const card = container.querySelector('[class*="border-dashed"]');
      expect(card).toBeInTheDocument();
    });

    it('should center content', () => {
      render(<UpgradeCTA />);
      // Title should be centered
      const title = screen.getByText(/Unlock Podcast Analytics/i);
      expect(title.closest('[class*="text-center"]')).toBeTruthy();
    });
  });

  // ============================================================================
  // Accessibility Tests
  // ============================================================================

  describe('Accessibility', () => {
    it('should have proper heading structure', () => {
      render(<UpgradeCTA />);
      const heading = screen.getByRole('heading', { name: /Unlock Podcast Analytics/i });
      expect(heading).toBeInTheDocument();
    });

    it('should have accessible link', () => {
      render(<UpgradeCTA />);
      const link = screen.getByRole('link', { name: /upgrade to pro/i });
      expect(link).toBeInTheDocument();
    });
  });
});
