/**
 * Test Fixtures and Data Factories
 *
 * Factory functions for creating test data with sensible defaults.
 * Use these to avoid repetitive test data setup.
 */

/**
 * Mock user factory
 *
 * @example
 * ```ts
 * const user = mockUser({ email: 'custom@example.com' })
 * const admin = mockUser({ isSuperuser: true })
 * ```
 */
export const mockUser = (overrides: Partial<User> = {}): User => ({
  id: 1,
  email: 'test@example.com',
  firstName: 'Test',
  lastName: 'User',
  isActive: true,
  isSuperuser: false,
  createdDate: '2025-01-01T00:00:00Z',
  updatedDate: '2025-01-01T00:00:00Z',
  ...overrides,
});

/**
 * Mock podcast factory
 *
 * @example
 * ```ts
 * const podcast = mockPodcast()
 * const inactive = mockPodcast({ isActive: false })
 * ```
 */
export const mockPodcast = (overrides: Partial<Podcast> = {}): Podcast => ({
  id: 1,
  userId: 1,
  title: 'Test Podcast',
  description: 'A test podcast description',
  language: 'en',
  coverImageUrl: '/images/podcast.jpg',
  isActive: true,
  episodeCount: 0,
  targetDurationMinutes: 15,
  episodeFrequency: 'manual',
  createdDate: '2025-01-01T00:00:00Z',
  updatedDate: '2025-01-01T00:00:00Z',
  ...overrides,
});

/**
 * Mock episode factory
 *
 * @example
 * ```ts
 * const episode = mockEpisode({ podcastId: 1 })
 * const completed = mockEpisode({ status: 'completed' })
 * ```
 */
export const mockEpisode = (overrides: Partial<Episode> = {}): Episode => ({
  id: 1,
  podcastId: 1,
  episodeNumber: 1,
  title: 'Episode 1',
  date: '2025-01-01',
  status: 'pending',
  audioFileUrl: null,
  duration: null,
  script: null,
  createdDate: '2025-01-01T00:00:00Z',
  updatedDate: '2025-01-01T00:00:00Z',
  ...overrides,
});

/**
 * Mock caster factory
 *
 * @example
 * ```ts
 * const caster = mockCaster({ name: 'Alex' })
 * ```
 */
export const mockCaster = (overrides: Partial<Caster> = {}): Caster => ({
  id: 1,
  name: 'Test Caster',
  voiceId: 'voice-1',
  avatarUrl: '/images/avatars/caster.jpg',
  personality: 'professional',
  isActive: true,
  ...overrides,
});

/**
 * Mock publication schedule factory
 *
 * @example
 * ```ts
 * const daily = mockPublicationSchedule({ frequency: 'daily' })
 * const weekly = mockPublicationSchedule({ frequency: 'weekly', dayOfWeek: 1 })
 * ```
 */
export const mockPublicationSchedule = (
  overrides: Partial<PublicationSchedule> = {}
): PublicationSchedule => ({
  timeOfDay: '09:00',
  timezone: 'America/New_York',
  ...overrides,
});

/**
 * Mock segment mix configuration factory
 *
 * @example
 * ```ts
 * const segmentMix = mockSegmentMix()
 * const custom = mockSegmentMix({
 *   segments: {
 *     newsSegment: { enabled: false, targetDuration: 0 }
 *   }
 * })
 * ```
 */
export const mockSegmentMix = (
  overrides: Partial<SegmentMixConfiguration> = {}
): SegmentMixConfiguration => ({
  totalTargetDuration: 15,
  segments: {
    introSegment: { enabled: true, targetDuration: 1 },
    newsSegment: { enabled: true, targetDuration: 5 },
    topicSegments: [
      { enabled: true, targetDuration: 7 },
    ],
    outroSegment: { enabled: true, targetDuration: 1 },
  },
  ...overrides,
});

/**
 * Mock content area factory
 */
export const mockContentArea = (overrides: Partial<ContentArea> = {}): ContentArea => ({
  id: 1,
  name: 'Technology',
  description: 'Technology news and updates',
  isActive: true,
  ...overrides,
});

/**
 * Mock scheduled task factory
 */
export const mockScheduledTask = (overrides: Partial<ScheduledTask> = {}): ScheduledTask => ({
  id: 1,
  name: 'Generate Episode',
  taskType: 'episode_generation',
  cronExpression: '0 9 * * *',
  isActive: true,
  payload: {},
  createdDate: '2025-01-01T00:00:00Z',
  updatedDate: '2025-01-01T00:00:00Z',
  ...overrides,
});

/**
 * Type definitions for fixtures
 * (These should match the actual types from the application)
 */

interface User {
  id: number;
  email: string;
  firstName: string;
  lastName: string;
  isActive: boolean;
  isSuperuser: boolean;
  createdDate: string;
  updatedDate: string;
}

interface Podcast {
  id: number;
  userId: number;
  title: string;
  description: string;
  language: string;
  coverImageUrl: string | null;
  isActive: boolean;
  episodeCount: number;
  targetDurationMinutes: number;
  episodeFrequency: string;
  createdDate: string;
  updatedDate: string;
}

interface Episode {
  id: number;
  podcastId: number;
  episodeNumber: number;
  title: string;
  date: string;
  status: string;
  audioFileUrl: string | null;
  duration: number | null;
  script: string | null;
  createdDate: string;
  updatedDate: string;
}

interface Caster {
  id: number;
  name: string;
  voiceId: string;
  avatarUrl: string | null;
  personality: string;
  isActive: boolean;
}

interface PublicationSchedule {
  timeOfDay: string;
  timezone: string;
  dayOfWeek?: number;
  days?: number[];
  dayOfMonth?: number;
}

interface SegmentMixConfiguration {
  totalTargetDuration: number;
  segments: {
    introSegment?: { enabled: boolean; targetDuration: number };
    newsSegment?: { enabled: boolean; targetDuration: number };
    topicSegments: { enabled: boolean; targetDuration: number }[];
    outroSegment?: { enabled: boolean; targetDuration: number };
  };
}

interface ContentArea {
  id: number;
  name: string;
  description: string;
  isActive: boolean;
}

interface ScheduledTask {
  id: number;
  name: string;
  taskType: string;
  cronExpression: string;
  isActive: boolean;
  payload: Record<string, any>;
  createdDate: string;
  updatedDate: string;
}
