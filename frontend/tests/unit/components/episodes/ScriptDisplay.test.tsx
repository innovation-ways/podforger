/**
 * ScriptDisplay Component Tests
 *
 * F093: Episode Segment Enhancement
 * Tests for enhanced script display that replaces "Speaker X" with caster names.
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import { ScriptDisplay } from '@/components/episodes/ScriptDisplay';
import type { CasterInfo } from '@/lib/types/episode';

const mockCasters: Record<string, CasterInfo> = {
  '1': {
    casterId: 1,
    casterName: 'Jamie Parker',
    casterBio: 'Tech expert',
    role: 'host' as const,
    personalityTraits: 'Enthusiastic',
    expertiseAreas: ['AI', 'Technology'],
    avatarUrl: '/api/v1/casters/1/avatar',
    languageCode: 'en',
  },
  '2': {
    casterId: 2,
    casterName: 'Alex Sterling',
    casterBio: 'Science correspondent',
    role: 'guest' as const,
    personalityTraits: 'Analytical',
    expertiseAreas: ['Physics'],
    avatarUrl: '/api/v1/casters/2/avatar',
    languageCode: 'en',
  },
};

describe('ScriptDisplay', () => {
  describe('Basic Rendering', () => {
    test('should render script content', () => {
      render(
        <ScriptDisplay
          scriptText="Hello, welcome to the show."
          participatingCasters={[1]}
          casters={mockCasters}
        />
      );

      expect(screen.getByTestId('script-display')).toBeInTheDocument();
      expect(screen.getByText(/Hello, welcome to the show/)).toBeInTheDocument();
    });

    test('should render empty for empty script', () => {
      render(
        <ScriptDisplay
          scriptText=""
          participatingCasters={[1]}
          casters={mockCasters}
        />
      );

      expect(screen.getByTestId('script-display')).toBeInTheDocument();
      expect(screen.getByTestId('script-display').textContent).toBe('');
    });
  });

  describe('Speaker Replacement', () => {
    test('should replace Speaker 1 with first caster name', () => {
      render(
        <ScriptDisplay
          scriptText="Speaker 1: Hello everyone."
          participatingCasters={[1, 2]}
          casters={mockCasters}
        />
      );

      expect(screen.getByText(/Jamie Parker:/)).toBeInTheDocument();
      expect(screen.queryByText(/Speaker 1:/)).not.toBeInTheDocument();
    });

    test('should replace Speaker 2 with second caster name', () => {
      render(
        <ScriptDisplay
          scriptText="Speaker 2: Thanks for joining us."
          participatingCasters={[1, 2]}
          casters={mockCasters}
        />
      );

      expect(screen.getByText(/Alex Sterling:/)).toBeInTheDocument();
      expect(screen.queryByText(/Speaker 2:/)).not.toBeInTheDocument();
    });

    test('should replace multiple speakers in multi-line script', () => {
      const multiLineScript = `Speaker 1: Hello everyone.
Speaker 2: Thanks for joining us.
Speaker 1: Today we discuss AI.`;

      render(
        <ScriptDisplay
          scriptText={multiLineScript}
          participatingCasters={[1, 2]}
          casters={mockCasters}
        />
      );

      const jamieMatches = screen.getAllByText(/Jamie Parker:/);
      expect(jamieMatches.length).toBe(2);

      expect(screen.getByText(/Alex Sterling:/)).toBeInTheDocument();
    });

    test('should style caster names with text-primary and font-bold', () => {
      render(
        <ScriptDisplay
          scriptText="Speaker 1: Hello."
          participatingCasters={[1]}
          casters={mockCasters}
        />
      );

      const casterName = screen.getByText(/Jamie Parker:/);
      expect(casterName).toHaveClass('text-primary');
      expect(casterName).toHaveClass('font-bold');
    });
  });

  describe('Edge Cases', () => {
    test('should handle lines without speaker prefix', () => {
      render(
        <ScriptDisplay
          scriptText="This is a narration line without speaker."
          participatingCasters={[1]}
          casters={mockCasters}
        />
      );

      expect(screen.getByText(/This is a narration line/)).toBeInTheDocument();
    });

    test('should handle mixed lines with and without speakers', () => {
      const mixedScript = `Speaker 1: Hello everyone.
[Music plays]
Speaker 2: Thanks for listening.`;

      render(
        <ScriptDisplay
          scriptText={mixedScript}
          participatingCasters={[1, 2]}
          casters={mockCasters}
        />
      );

      expect(screen.getByText(/Jamie Parker:/)).toBeInTheDocument();
      expect(screen.getByText(/Music plays/)).toBeInTheDocument();
      expect(screen.getByText(/Alex Sterling:/)).toBeInTheDocument();
    });

    test('should keep original speaker label if caster not found', () => {
      render(
        <ScriptDisplay
          scriptText="Speaker 3: I'm a mystery speaker."
          participatingCasters={[1, 2]}
          casters={mockCasters}
        />
      );

      // Speaker 3 is not in the casters map (only 1 and 2)
      // Should keep "Speaker 3" as-is
      expect(screen.getByText(/Speaker 3:/)).toBeInTheDocument();
    });

    test('should handle null participatingCasters', () => {
      render(
        <ScriptDisplay
          scriptText="Speaker 1: Hello."
          participatingCasters={null}
          casters={mockCasters}
        />
      );

      // Should keep original speaker label
      expect(screen.getByText(/Speaker 1:/)).toBeInTheDocument();
    });

    test('should handle empty participatingCasters', () => {
      render(
        <ScriptDisplay
          scriptText="Speaker 1: Hello."
          participatingCasters={[]}
          casters={mockCasters}
        />
      );

      // Should keep original speaker label
      expect(screen.getByText(/Speaker 1:/)).toBeInTheDocument();
    });

    test('should handle empty lines', () => {
      const scriptWithEmptyLines = `Speaker 1: Hello.

Speaker 2: Hi there.`;

      render(
        <ScriptDisplay
          scriptText={scriptWithEmptyLines}
          participatingCasters={[1, 2]}
          casters={mockCasters}
        />
      );

      expect(screen.getByText(/Jamie Parker:/)).toBeInTheDocument();
      expect(screen.getByText(/Alex Sterling:/)).toBeInTheDocument();
    });

    test('should handle Speaker in middle of line (not replace)', () => {
      render(
        <ScriptDisplay
          scriptText="The Speaker 1 said something interesting."
          participatingCasters={[1]}
          casters={mockCasters}
        />
      );

      // "Speaker 1" in the middle should NOT be replaced
      expect(screen.getByText(/The Speaker 1 said/)).toBeInTheDocument();
    });
  });
});
