/**
 * Switch Component Unit Tests
 * Tests for dark mode visibility fix
 */

import React from 'react';
import { render } from '@testing-library/react';
import { Switch } from '@/components/ui/switch';

describe('Switch Component', () => {
  describe('Layout Fixes - Dark Mode Border Visibility', () => {
    it('renders with visible borders in dark mode', () => {
      const { container } = render(<Switch />);
      const switchElement = container.querySelector('[role="switch"]');

      // Switch should have visible borders in both light and dark modes
      expect(switchElement).toHaveClass('border-border/40');
      expect(switchElement).toHaveClass('dark:border-border/60');
    });

    it('has border styles for better visibility', () => {
      const { container } = render(<Switch />);
      const switchElement = container.querySelector('[role="switch"]');

      // Should have border-2 for visibility
      expect(switchElement).toHaveClass('border-2');
    });

    it('maintains original styling classes', () => {
      const { container } = render(<Switch />);
      const switchElement = container.querySelector('[role="switch"]');

      // Should maintain other essential classes
      expect(switchElement).toHaveClass('rounded-full');
      expect(switchElement).toHaveClass('transition-colors');
    });

    it('applies checked state styles correctly', () => {
      const { container } = render(<Switch checked={true} />);
      const switchElement = container.querySelector('[role="switch"]');

      expect(switchElement).toHaveClass('data-[state=checked]:bg-primary');
    });

    it('applies unchecked state styles correctly', () => {
      const { container } = render(<Switch checked={false} />);
      const switchElement = container.querySelector('[role="switch"]');

      expect(switchElement).toHaveClass('data-[state=unchecked]:bg-input');
    });
  });
});
