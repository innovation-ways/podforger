/**
 * EpisodeGenerationContext Unit Tests
 *
 * F107: Manual Episode Generation Progress Feedback
 *
 * Tests for the context that tracks active manual episode generation
 * with sessionStorage persistence.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, act, renderHook } from '@testing-library/react';
import React from 'react';

// Import will be created after tests are written
import {
  EpisodeGenerationProvider,
  useEpisodeGeneration,
  type ActiveGeneration,
} from '@/lib/contexts/EpisodeGenerationContext';

// ============================================================================
// Mock sessionStorage
// ============================================================================

const mockSessionStorage = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: vi.fn((key: string) => store[key] || null),
    setItem: vi.fn((key: string, value: string) => {
      store[key] = value;
    }),
    removeItem: vi.fn((key: string) => {
      delete store[key];
    }),
    clear: vi.fn(() => {
      store = {};
    }),
    get length() {
      return Object.keys(store).length;
    },
    key: vi.fn((index: number) => Object.keys(store)[index] || null),
  };
})();

Object.defineProperty(window, 'sessionStorage', {
  value: mockSessionStorage,
});

// ============================================================================
// Test Data
// ============================================================================

const mockActiveGeneration: ActiveGeneration = {
  episodeId: 123,
  podcastId: 456,
  podcastName: 'Test Podcast',
  episodeNumber: 5,
  startedAt: Date.now(),
};

// ============================================================================
// Test Wrapper
// ============================================================================

const TestWrapper = ({ children }: { children: React.ReactNode }) => (
  <EpisodeGenerationProvider>{children}</EpisodeGenerationProvider>
);

// ============================================================================
// Tests
// ============================================================================

describe('EpisodeGenerationContext', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockSessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  // ==========================================================================
  // Initial State Tests
  // ==========================================================================

  describe('initial state', () => {
    it('should have null activeGeneration initially', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.activeGeneration).toBeNull();
    });

    it('should have isTracking as false initially', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.isTracking).toBe(false);
    });
  });

  // ==========================================================================
  // startTracking Tests
  // ==========================================================================

  describe('startTracking', () => {
    it('should set activeGeneration with provided data', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(
          mockActiveGeneration.episodeId,
          mockActiveGeneration.podcastId,
          mockActiveGeneration.podcastName,
          mockActiveGeneration.episodeNumber
        );
      });

      expect(result.current.activeGeneration).not.toBeNull();
      expect(result.current.activeGeneration?.episodeId).toBe(123);
      expect(result.current.activeGeneration?.podcastId).toBe(456);
      expect(result.current.activeGeneration?.podcastName).toBe('Test Podcast');
      expect(result.current.activeGeneration?.episodeNumber).toBe(5);
    });

    it('should set isTracking to true', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      expect(result.current.isTracking).toBe(true);
    });

    it('should save to sessionStorage', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
        'podforger_active_generation',
        expect.any(String)
      );

      // Verify saved data structure
      const savedData = JSON.parse(
        mockSessionStorage.setItem.mock.calls[0][1]
      );
      expect(savedData.episodeId).toBe(123);
      expect(savedData.podcastId).toBe(456);
      expect(savedData.podcastName).toBe('Test Podcast');
      expect(savedData.episodeNumber).toBe(5);
      expect(savedData.startedAt).toBeDefined();
    });

    it('should include startedAt timestamp', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      const beforeStart = Date.now();

      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      const afterStart = Date.now();

      expect(result.current.activeGeneration?.startedAt).toBeGreaterThanOrEqual(beforeStart);
      expect(result.current.activeGeneration?.startedAt).toBeLessThanOrEqual(afterStart);
    });

    it('should replace existing tracking when called again', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(123, 456, 'First Podcast', 1);
      });

      act(() => {
        result.current.startTracking(789, 101, 'Second Podcast', 2);
      });

      expect(result.current.activeGeneration?.episodeId).toBe(789);
      expect(result.current.activeGeneration?.podcastName).toBe('Second Podcast');
    });
  });

  // ==========================================================================
  // stopTracking Tests
  // ==========================================================================

  describe('stopTracking', () => {
    it('should clear activeGeneration', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      expect(result.current.activeGeneration).not.toBeNull();

      act(() => {
        result.current.stopTracking();
      });

      expect(result.current.activeGeneration).toBeNull();
    });

    it('should set isTracking to false', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      expect(result.current.isTracking).toBe(true);

      act(() => {
        result.current.stopTracking();
      });

      expect(result.current.isTracking).toBe(false);
    });

    it('should remove from sessionStorage', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      act(() => {
        result.current.stopTracking();
      });

      expect(mockSessionStorage.removeItem).toHaveBeenCalledWith(
        'podforger_active_generation'
      );
    });

    it('should be safe to call when not tracking', () => {
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.isTracking).toBe(false);

      // Should not throw
      act(() => {
        result.current.stopTracking();
      });

      expect(result.current.isTracking).toBe(false);
    });
  });

  // ==========================================================================
  // SessionStorage Restoration Tests
  // ==========================================================================

  describe('sessionStorage restoration', () => {
    it('should restore activeGeneration from sessionStorage on mount', () => {
      const savedData: ActiveGeneration = {
        episodeId: 999,
        podcastId: 888,
        podcastName: 'Restored Podcast',
        episodeNumber: 10,
        startedAt: Date.now() - 60000, // 1 minute ago
      };

      mockSessionStorage.getItem.mockReturnValueOnce(JSON.stringify(savedData));

      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.activeGeneration).not.toBeNull();
      expect(result.current.activeGeneration?.episodeId).toBe(999);
      expect(result.current.activeGeneration?.podcastName).toBe('Restored Podcast');
      expect(result.current.isTracking).toBe(true);
    });

    it('should handle invalid sessionStorage data gracefully', () => {
      mockSessionStorage.getItem.mockReturnValueOnce('invalid json{{{');

      // Should not throw
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.activeGeneration).toBeNull();
      expect(result.current.isTracking).toBe(false);
    });

    it('should handle missing required fields gracefully', () => {
      // Missing episodeId
      mockSessionStorage.getItem.mockReturnValueOnce(
        JSON.stringify({ podcastName: 'Test' })
      );

      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.activeGeneration).toBeNull();
    });

    it('should handle sessionStorage errors gracefully', () => {
      mockSessionStorage.getItem.mockImplementationOnce(() => {
        throw new Error('SessionStorage not available');
      });

      // Should not throw
      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      expect(result.current.activeGeneration).toBeNull();
      expect(result.current.isTracking).toBe(false);
    });

    it('should handle sessionStorage setItem errors gracefully', () => {
      mockSessionStorage.setItem.mockImplementationOnce(() => {
        throw new Error('Storage quota exceeded');
      });

      const { result } = renderHook(() => useEpisodeGeneration(), {
        wrapper: TestWrapper,
      });

      // Should not throw, and state should still be set
      act(() => {
        result.current.startTracking(123, 456, 'Test Podcast', 5);
      });

      expect(result.current.activeGeneration).not.toBeNull();
      expect(result.current.isTracking).toBe(true);
    });
  });

  // ==========================================================================
  // Provider Tests
  // ==========================================================================

  describe('provider', () => {
    it('should provide context to children', () => {
      const TestConsumer = () => {
        const { isTracking, startTracking } = useEpisodeGeneration();
        return (
          <div>
            <span data-testid="tracking">{isTracking.toString()}</span>
            <button onClick={() => startTracking(1, 2, 'Test', 3)}>Start</button>
          </div>
        );
      };

      render(
        <EpisodeGenerationProvider>
          <TestConsumer />
        </EpisodeGenerationProvider>
      );

      expect(screen.getByTestId('tracking')).toHaveTextContent('false');
    });

    it('should throw error when used outside provider', () => {
      // Suppress console.error for this test
      const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

      const TestConsumer = () => {
        useEpisodeGeneration();
        return null;
      };

      expect(() => render(<TestConsumer />)).toThrow(
        'useEpisodeGeneration must be used within an EpisodeGenerationProvider'
      );

      consoleSpy.mockRestore();
    });

    it('should allow multiple consumers to access the same state', () => {
      const Consumer1 = () => {
        const { activeGeneration } = useEpisodeGeneration();
        return (
          <span data-testid="consumer1">
            {activeGeneration?.episodeId || 'none'}
          </span>
        );
      };

      const Consumer2 = () => {
        const { startTracking } = useEpisodeGeneration();
        return (
          <button onClick={() => startTracking(123, 456, 'Test', 1)}>
            Start
          </button>
        );
      };

      render(
        <EpisodeGenerationProvider>
          <Consumer1 />
          <Consumer2 />
        </EpisodeGenerationProvider>
      );

      expect(screen.getByTestId('consumer1')).toHaveTextContent('none');

      act(() => {
        screen.getByRole('button').click();
      });

      expect(screen.getByTestId('consumer1')).toHaveTextContent('123');
    });
  });
});
