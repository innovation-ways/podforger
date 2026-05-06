/**
 * Episode Generation Context
 *
 * F107: Manual Episode Generation Progress Feedback
 *
 * React Context that tracks active manual episode generation state
 * with sessionStorage persistence for page refresh survival.
 *
 * Features:
 * - Single episode tracking (only one manual generation at a time)
 * - SessionStorage persistence for page refresh survival
 * - Graceful error handling for storage errors
 */

'use client';

import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  type ReactNode,
} from 'react';

// ============================================================================
// Constants
// ============================================================================

const STORAGE_KEY = 'podforger_active_generation';

// ============================================================================
// Types
// ============================================================================

/**
 * Active generation tracking data
 */
export interface ActiveGeneration {
  /** Episode ID being generated */
  episodeId: number;
  /** Podcast ID the episode belongs to */
  podcastId: number;
  /** Podcast name for display */
  podcastName: string;
  /** Episode number for display */
  episodeNumber: number;
  /** Timestamp when generation was started (for duration tracking) */
  startedAt: number;
}

/**
 * Context type definition
 */
export interface EpisodeGenerationContextType {
  /** Current active generation or null if not tracking */
  activeGeneration: ActiveGeneration | null;
  /** Start tracking a new episode generation */
  startTracking: (
    episodeId: number,
    podcastId: number,
    podcastName: string,
    episodeNumber: number
  ) => void;
  /** Stop tracking (clear active generation) */
  stopTracking: () => void;
  /** Computed: true if currently tracking a generation */
  isTracking: boolean;
}

// ============================================================================
// Context
// ============================================================================

const EpisodeGenerationContext = createContext<EpisodeGenerationContextType | null>(
  null
);

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Safely get item from sessionStorage
 */
function getFromStorage(): ActiveGeneration | null {
  try {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    if (!stored) return null;

    const parsed = JSON.parse(stored);

    // Validate required fields
    if (
      typeof parsed.episodeId !== 'number' ||
      typeof parsed.podcastId !== 'number' ||
      typeof parsed.podcastName !== 'string' ||
      typeof parsed.episodeNumber !== 'number' ||
      typeof parsed.startedAt !== 'number'
    ) {
      return null;
    }

    return parsed as ActiveGeneration;
  } catch (error) {
    // Log error but don't throw - graceful degradation
    console.warn('Failed to read from sessionStorage:', error);
    return null;
  }
}

/**
 * Safely save item to sessionStorage
 */
function saveToStorage(data: ActiveGeneration): void {
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  } catch (error) {
    // Log error but don't throw - graceful degradation
    console.warn('Failed to save to sessionStorage:', error);
  }
}

/**
 * Safely remove item from sessionStorage
 */
function removeFromStorage(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
  } catch (error) {
    // Log error but don't throw - graceful degradation
    console.warn('Failed to remove from sessionStorage:', error);
  }
}

// ============================================================================
// Provider
// ============================================================================

interface EpisodeGenerationProviderProps {
  children: ReactNode;
}

/**
 * Episode Generation Provider
 *
 * Provides episode generation tracking context to children.
 * Automatically restores state from sessionStorage on mount.
 */
export function EpisodeGenerationProvider({
  children,
}: EpisodeGenerationProviderProps) {
  const [activeGeneration, setActiveGeneration] = useState<ActiveGeneration | null>(
    null
  );

  // Restore from sessionStorage on mount
  useEffect(() => {
    const restored = getFromStorage();
    if (restored) {
      setActiveGeneration(restored);
    }
  }, []);

  /**
   * Start tracking a new episode generation
   * Replaces any existing tracking (single episode only)
   */
  const startTracking = useCallback(
    (
      episodeId: number,
      podcastId: number,
      podcastName: string,
      episodeNumber: number
    ) => {
      const generation: ActiveGeneration = {
        episodeId,
        podcastId,
        podcastName,
        episodeNumber,
        startedAt: Date.now(),
      };

      setActiveGeneration(generation);
      saveToStorage(generation);
    },
    []
  );

  /**
   * Stop tracking (clear active generation)
   */
  const stopTracking = useCallback(() => {
    setActiveGeneration(null);
    removeFromStorage();
  }, []);

  // Compute isTracking from state
  const isTracking = activeGeneration !== null;

  const value: EpisodeGenerationContextType = {
    activeGeneration,
    startTracking,
    stopTracking,
    isTracking,
  };

  return (
    <EpisodeGenerationContext.Provider value={value}>
      {children}
    </EpisodeGenerationContext.Provider>
  );
}

// ============================================================================
// Hook
// ============================================================================

/**
 * Hook to access episode generation context
 *
 * @throws Error if used outside of EpisodeGenerationProvider
 */
export function useEpisodeGeneration(): EpisodeGenerationContextType {
  const context = useContext(EpisodeGenerationContext);

  if (context === null) {
    throw new Error(
      'useEpisodeGeneration must be used within an EpisodeGenerationProvider'
    );
  }

  return context;
}
