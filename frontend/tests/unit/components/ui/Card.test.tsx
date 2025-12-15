/**
 * Unit Tests for Card Component Design System
 *
 * Tests the unified card design system to ensure consistent styling
 * across all variants. This prevents design regression where cards
 * might lose their Spotify-inspired green hover effects.
 *
 * @see components/ui/card.tsx
 */

import { render, screen } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
  cardVariants,
} from '@/components/ui/card';

describe('Card Component', () => {
  describe('Card Variants', () => {
    test('default variant has correct base classes', () => {
      render(
        <Card data-testid="card">
          <CardContent>Default Card</CardContent>
        </Card>
      );

      const card = screen.getByTestId('card');

      // Verify base classes
      expect(card).toHaveClass('bg-card');
      expect(card).toHaveClass('text-card-foreground');
      expect(card).toHaveClass('rounded-xl');
      expect(card).toHaveClass('border');
      expect(card).toHaveClass('transition-all');
      expect(card).toHaveClass('duration-300');
    });

    test('interactive variant has cursor-pointer class', () => {
      render(
        <Card variant="interactive" data-testid="card">
          <CardContent>Interactive Card</CardContent>
        </Card>
      );

      const card = screen.getByTestId('card');
      expect(card).toHaveClass('cursor-pointer');
    });

    test('elevated variant has elevated styling', () => {
      render(
        <Card variant="elevated" data-testid="card">
          <CardContent>Elevated Card</CardContent>
        </Card>
      );

      const card = screen.getByTestId('card');
      expect(card).toHaveClass('shadow-md');
    });

    test('ghost variant has transparent background', () => {
      render(
        <Card variant="ghost" data-testid="card">
          <CardContent>Ghost Card</CardContent>
        </Card>
      );

      const card = screen.getByTestId('card');
      expect(card).toHaveClass('bg-transparent');
      expect(card).toHaveClass('border-transparent');
    });
  });

  describe('cardVariants function', () => {
    test('generates correct classes for default variant', () => {
      const classes = cardVariants({ variant: 'default' });

      // Should include base styling
      expect(classes).toContain('bg-card');
      expect(classes).toContain('rounded-xl');
      expect(classes).toContain('transition-all');

      // Should include hover effects for primary color (green)
      expect(classes).toContain('hover:border-primary/30');
      expect(classes).toContain('hover:shadow-md');
    });

    test('generates correct classes for interactive variant', () => {
      const classes = cardVariants({ variant: 'interactive' });

      // Should include interactive-specific classes
      expect(classes).toContain('cursor-pointer');
      expect(classes).toContain('hover:border-primary/50');
      expect(classes).toContain('hover:-translate-y-0.5');
      expect(classes).toContain('hover:shadow-lg');
    });

    test('generates correct classes for elevated variant', () => {
      const classes = cardVariants({ variant: 'elevated' });

      expect(classes).toContain('shadow-md');
      expect(classes).toContain('border-primary/20');
      expect(classes).toContain('hover:border-primary/50');
      expect(classes).toContain('hover:-translate-y-1');
    });

    test('generates correct classes for ghost variant', () => {
      const classes = cardVariants({ variant: 'ghost' });

      expect(classes).toContain('bg-transparent');
      expect(classes).toContain('border-transparent');
      expect(classes).toContain('shadow-none');
      expect(classes).toContain('hover:bg-accent/50');
    });

    test('dark mode green glow effect is included', () => {
      const defaultClasses = cardVariants({ variant: 'default' });
      const interactiveClasses = cardVariants({ variant: 'interactive' });
      const elevatedClasses = cardVariants({ variant: 'elevated' });

      // Each variant should have dark mode green glow
      // The green color is rgba(29,185,84,x) - Spotify green
      expect(defaultClasses).toMatch(/dark:hover:shadow.*29,185,84/);
      expect(interactiveClasses).toMatch(/dark:hover:shadow.*29,185,84/);
      expect(elevatedClasses).toMatch(/dark:hover:shadow.*29,185,84/);
    });
  });

  describe('Card Sub-Components', () => {
    test('CardHeader renders with correct slot', () => {
      render(
        <Card>
          <CardHeader data-testid="header">Header</CardHeader>
        </Card>
      );

      const header = screen.getByTestId('header');
      expect(header).toHaveAttribute('data-slot', 'card-header');
      expect(header).toHaveClass('px-6');
    });

    test('CardTitle renders with correct slot', () => {
      render(
        <Card>
          <CardHeader>
            <CardTitle data-testid="title">Title</CardTitle>
          </CardHeader>
        </Card>
      );

      const title = screen.getByTestId('title');
      expect(title).toHaveAttribute('data-slot', 'card-title');
      expect(title).toHaveClass('font-semibold');
    });

    test('CardDescription renders with correct slot', () => {
      render(
        <Card>
          <CardHeader>
            <CardDescription data-testid="desc">Description</CardDescription>
          </CardHeader>
        </Card>
      );

      const desc = screen.getByTestId('desc');
      expect(desc).toHaveAttribute('data-slot', 'card-description');
      expect(desc).toHaveClass('text-muted-foreground');
    });

    test('CardContent renders with correct slot', () => {
      render(
        <Card>
          <CardContent data-testid="content">Content</CardContent>
        </Card>
      );

      const content = screen.getByTestId('content');
      expect(content).toHaveAttribute('data-slot', 'card-content');
      expect(content).toHaveClass('px-6');
    });

    test('CardFooter renders with correct slot', () => {
      render(
        <Card>
          <CardFooter data-testid="footer">Footer</CardFooter>
        </Card>
      );

      const footer = screen.getByTestId('footer');
      expect(footer).toHaveAttribute('data-slot', 'card-footer');
      expect(footer).toHaveClass('px-6');
    });
  });

  describe('Custom className support', () => {
    test('Card accepts custom className', () => {
      render(
        <Card className="custom-class" data-testid="card">
          Content
        </Card>
      );

      const card = screen.getByTestId('card');
      expect(card).toHaveClass('custom-class');
      // Should still have default classes
      expect(card).toHaveClass('bg-card');
    });

    test('CardContent accepts custom className', () => {
      render(
        <Card>
          <CardContent className="custom-content" data-testid="content">
            Content
          </CardContent>
        </Card>
      );

      const content = screen.getByTestId('content');
      expect(content).toHaveClass('custom-content');
      expect(content).toHaveClass('px-6');
    });
  });
});

describe('Design Consistency Requirements', () => {
  test('all variants use primary color for hover effects', () => {
    const variants = ['default', 'interactive', 'elevated'] as const;

    variants.forEach((variant) => {
      const classes = cardVariants({ variant });
      // Each variant should reference primary color in hover state
      expect(classes).toContain('hover:border-primary');
    });
  });

  test('transition-all and duration-300 are applied for smooth animations', () => {
    const variants = ['default', 'interactive', 'elevated', 'ghost'] as const;

    variants.forEach((variant) => {
      const classes = cardVariants({ variant });
      expect(classes).toContain('transition-all');
      expect(classes).toContain('duration-300');
    });
  });

  test('rounded-xl is consistent across all variants', () => {
    const variants = ['default', 'interactive', 'elevated', 'ghost'] as const;

    variants.forEach((variant) => {
      const classes = cardVariants({ variant });
      expect(classes).toContain('rounded-xl');
    });
  });
});
