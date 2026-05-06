/**
 * DashboardHeader Component Tests
 *
 * Tests the displayName priority logic:
 * 1. firstName (from user profile) takes highest priority
 * 2. name (split to get first word) is fallback
 * 3. email username (capitalized) is final fallback
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { DashboardHeader } from '@/components/dashboard/DashboardHeader';

// ============================================================================
// Test Cases
// ============================================================================

describe('DashboardHeader', () => {
  describe('displayName priority logic', () => {
    it('should display firstName when available', () => {
      render(
        <DashboardHeader
          user={{
            firstName: 'Sérgio',
            name: 'Sérgio Gaspar',
            email: 'sergio.gaspar@example.com',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Sérgio'
      );
    });

    it('should display first word of name when firstName is null', () => {
      render(
        <DashboardHeader
          user={{
            firstName: null,
            name: 'John Doe',
            email: 'john.doe@example.com',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, John'
      );
    });

    it('should display first word of name when firstName is undefined', () => {
      render(
        <DashboardHeader
          user={{
            name: 'Jane Smith',
            email: 'jane.smith@example.com',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Jane'
      );
    });

    it('should display capitalized email username when both firstName and name are null', () => {
      render(
        <DashboardHeader
          user={{
            firstName: null,
            name: null,
            email: 'sergio.gaspar@example.com',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Sergio.gaspar'
      );
    });

    it('should display capitalized email username when both firstName and name are undefined', () => {
      render(
        <DashboardHeader
          user={{
            email: 'demo@podforger.dev',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Demo'
      );
    });

    it('should handle single-word name correctly', () => {
      render(
        <DashboardHeader
          user={{
            firstName: null,
            name: 'Admin',
            email: 'admin@example.com',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Admin'
      );
    });

    it('should prefer firstName over name even if both are present', () => {
      render(
        <DashboardHeader
          user={{
            firstName: 'Demo',
            name: 'Different Name',
            email: 'test@example.com',
          }}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Demo'
      );
    });

    it('should handle empty string firstName by falling back to name', () => {
      render(
        <DashboardHeader
          user={{
            firstName: '',
            name: 'Fallback Name',
            email: 'test@example.com',
          }}
        />
      );

      // Empty string is falsy, so it should fall back to name
      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        'Hello, Fallback'
      );
    });
  });

  describe('rendering', () => {
    it('should render the dashboard subtitle', () => {
      render(
        <DashboardHeader
          user={{
            firstName: 'Test',
            email: 'test@example.com',
          }}
        />
      );

      expect(
        screen.getByText("Here's your Podforger dashboard.")
      ).toBeInTheDocument();
    });

    it('should have data-testid attribute', () => {
      render(
        <DashboardHeader
          user={{
            firstName: 'Test',
            email: 'test@example.com',
          }}
        />
      );

      expect(screen.getByTestId('dashboard-header')).toBeInTheDocument();
    });

    it('should apply custom className', () => {
      render(
        <DashboardHeader
          user={{
            firstName: 'Test',
            email: 'test@example.com',
          }}
          className="custom-class"
        />
      );

      const header = screen.getByTestId('dashboard-header');
      expect(header).toHaveClass('custom-class');
    });
  });
});
