/**
 * Test Data Factories for E2E Tests
 *
 * Factories generate consistent test data with:
 * - Unique identifiers (using timestamps/counters)
 * - Sensible defaults
 * - Easy customization via options
 * - Parallel-safe data (unique emails per test)
 */

// Counter for generating unique IDs
let counter = 0;

// Random ID for this worker process (helps with parallel test isolation)
const workerId = Math.random().toString(36).substring(2, 8);

function nextId(): number {
  return ++counter;
}

function timestamp(): number {
  return Date.now();
}

/**
 * Generate a unique test email
 * Format: e2e-test-{workerId}-{timestamp}-{counter}@test.podforger.example.com
 * The workerId ensures uniqueness across parallel workers
 */
export function uniqueEmail(prefix: string = 'e2e-test'): string {
  return `${prefix}-${workerId}-${timestamp()}-${nextId()}@test.podforger.example.com`;
}

/**
 * Generate a unique username
 */
export function uniqueUsername(prefix: string = 'testuser'): string {
  return `${prefix}_${timestamp()}_${nextId()}`;
}

// =========================================================
// User Factory
// =========================================================

export interface UserFactoryOptions {
  email?: string;
  password?: string;
  firstName?: string;
  lastName?: string;
  tier?: 'free' | 'pro' | 'enterprise';
  emailVerified?: boolean;
}

export interface UserFactoryData {
  email: string;
  password: string;
  firstName: string;
  lastName: string;
  tier: string;
  emailVerified: boolean;
}

/**
 * Create user test data
 */
export function createUser(options: UserFactoryOptions = {}): UserFactoryData {
  return {
    email: options.email || uniqueEmail(),
    password: options.password || 'TestPassword123!',
    firstName: options.firstName || 'Test',
    lastName: options.lastName || 'User',
    tier: options.tier || 'free',
    emailVerified: options.emailVerified ?? true,
  };
}

/**
 * Create multiple users
 */
export function createUsers(
  count: number,
  options: UserFactoryOptions = {}
): UserFactoryData[] {
  return Array.from({ length: count }, () => createUser(options));
}

// =========================================================
// Podcast Factory
// =========================================================

export interface PodcastFactoryOptions {
  title?: string;
  description?: string;
  language?: string;
  status?: 'active' | 'paused' | 'archived';
  coverImageUrl?: string | null;
}

export interface PodcastFactoryData {
  title: string;
  description: string;
  language: string;
  status: string;
  coverImageUrl: string | null;
}

/**
 * Create podcast test data
 */
export function createPodcast(options: PodcastFactoryOptions = {}): PodcastFactoryData {
  const id = nextId();
  return {
    title: options.title || `Test Podcast ${id}`,
    description:
      options.description ||
      `A test podcast created for E2E testing. ID: ${id}`,
    language: options.language || 'en',
    status: options.status || 'active',
    coverImageUrl: options.coverImageUrl ?? null,
  };
}

/**
 * Create podcast with specific content area theme
 */
export function createThemedPodcast(
  theme: 'tech' | 'science' | 'business' | 'health' | 'entertainment'
): PodcastFactoryData {
  const themes = {
    tech: {
      title: 'Tech Talk Daily',
      description: 'Latest technology news and innovations',
    },
    science: {
      title: 'Science Explorer',
      description: 'Discoveries from the world of science',
    },
    business: {
      title: 'Business Insights',
      description: 'Market analysis and business trends',
    },
    health: {
      title: 'Health & Wellness',
      description: 'Tips for a healthier lifestyle',
    },
    entertainment: {
      title: 'Entertainment Weekly',
      description: 'Pop culture and entertainment news',
    },
  };

  return createPodcast(themes[theme]);
}

// =========================================================
// Episode Factory
// =========================================================

export interface EpisodeFactoryOptions {
  title?: string;
  status?: 'pending' | 'generating' | 'completed' | 'failed';
  episodeNumber?: number;
  durationSeconds?: number;
  publishDate?: Date | null;
}

export interface EpisodeFactoryData {
  title: string;
  status: string;
  episodeNumber: number;
  durationSeconds: number | null;
  publishDate: string | null;
}

/**
 * Create episode test data
 */
export function createEpisode(options: EpisodeFactoryOptions = {}): EpisodeFactoryData {
  const id = nextId();
  const episodeNumber = options.episodeNumber || id;

  return {
    title: options.title || `Episode ${episodeNumber}: Test Topic`,
    status: options.status || 'completed',
    episodeNumber,
    durationSeconds: options.durationSeconds ?? (options.status === 'completed' ? 600 : null),
    publishDate: options.publishDate
      ? options.publishDate.toISOString()
      : options.status === 'completed'
        ? new Date().toISOString()
        : null,
  };
}

/**
 * Create a series of episodes for a podcast
 */
export function createEpisodeSeries(
  count: number,
  options: Omit<EpisodeFactoryOptions, 'episodeNumber'> = {}
): EpisodeFactoryData[] {
  return Array.from({ length: count }, (_, i) =>
    createEpisode({
      ...options,
      episodeNumber: i + 1,
      title: options.title
        ? `${options.title} - Part ${i + 1}`
        : `Episode ${i + 1}: Test Topic`,
    })
  );
}

// =========================================================
// Schedule Factory
// =========================================================

export interface ScheduleFactoryOptions {
  cronExpression?: string;
  description?: string;
  isActive?: boolean;
  timezone?: string;
}

export interface ScheduleFactoryData {
  cronExpression: string;
  description: string;
  isActive: boolean;
  timezone: string;
}

/**
 * Create schedule test data
 */
export function createSchedule(options: ScheduleFactoryOptions = {}): ScheduleFactoryData {
  return {
    cronExpression: options.cronExpression || '0 9 * * *', // Daily at 9 AM
    description: options.description || 'Daily episode generation',
    isActive: options.isActive ?? true,
    timezone: options.timezone || 'UTC',
  };
}

/**
 * Create common schedule presets
 */
export const schedulePresets = {
  daily: (): ScheduleFactoryData =>
    createSchedule({
      cronExpression: '0 9 * * *',
      description: 'Daily at 9:00 AM',
    }),
  weekdays: (): ScheduleFactoryData =>
    createSchedule({
      cronExpression: '0 9 * * 1-5',
      description: 'Weekdays at 9:00 AM',
    }),
  weekly: (): ScheduleFactoryData =>
    createSchedule({
      cronExpression: '0 9 * * 1',
      description: 'Every Monday at 9:00 AM',
    }),
  biweekly: (): ScheduleFactoryData =>
    createSchedule({
      cronExpression: '0 9 1,15 * *',
      description: '1st and 15th of each month',
    }),
};

// =========================================================
// Feedback Factory
// =========================================================

export interface FeedbackFactoryOptions {
  type?: 'bug' | 'feature' | 'question' | 'other';
  message?: string;
  rating?: number;
  page?: string;
}

export interface FeedbackFactoryData {
  type: string;
  message: string;
  rating: number | null;
  page: string;
}

/**
 * Create feedback test data
 */
export function createFeedback(options: FeedbackFactoryOptions = {}): FeedbackFactoryData {
  const types = {
    bug: 'I found an issue with the audio player not loading correctly.',
    feature: 'It would be great to have transcript export functionality.',
    question: 'How do I change the voice settings for my podcast?',
    other: 'General feedback about the platform.',
  };

  const type = options.type || 'feature';

  return {
    type,
    message: options.message || types[type],
    rating: options.rating ?? null,
    page: options.page || '/dashboard',
  };
}

// =========================================================
// Notification Factory
// =========================================================

export interface NotificationFactoryOptions {
  type?:
    | 'episode_completed'
    | 'episode_failed'
    | 'schedule_paused'
    | 'quota_warning'
    | 'system';
  title?: string;
  message?: string;
  isRead?: boolean;
}

export interface NotificationFactoryData {
  type: string;
  title: string;
  message: string;
  isRead: boolean;
}

/**
 * Create notification test data
 */
export function createNotification(
  options: NotificationFactoryOptions = {}
): NotificationFactoryData {
  const type = options.type || 'episode_completed';

  const defaults: Record<string, { title: string; message: string }> = {
    episode_completed: {
      title: 'Episode Ready',
      message: 'Your episode has been generated successfully.',
    },
    episode_failed: {
      title: 'Episode Generation Failed',
      message: 'There was an error generating your episode.',
    },
    schedule_paused: {
      title: 'Schedule Paused',
      message: 'Your schedule was paused due to quota limits.',
    },
    quota_warning: {
      title: 'Quota Warning',
      message: "You've used 80% of your monthly quota.",
    },
    system: {
      title: 'System Notice',
      message: 'Scheduled maintenance this weekend.',
    },
  };

  return {
    type,
    title: options.title || defaults[type].title,
    message: options.message || defaults[type].message,
    isRead: options.isRead ?? false,
  };
}

// =========================================================
// Content Area Factory
// =========================================================

export interface ContentAreaFactoryData {
  id: number;
  name: string;
  slug: string;
}

/**
 * Standard content areas available in PodForger
 */
export const contentAreas: ContentAreaFactoryData[] = [
  { id: 1, name: 'Technology', slug: 'technology' },
  { id: 2, name: 'Science', slug: 'science' },
  { id: 3, name: 'Business', slug: 'business' },
  { id: 4, name: 'Health', slug: 'health' },
  { id: 5, name: 'Entertainment', slug: 'entertainment' },
  { id: 6, name: 'Sports', slug: 'sports' },
  { id: 7, name: 'Politics', slug: 'politics' },
  { id: 8, name: 'World News', slug: 'world-news' },
];

/**
 * Get content areas by slugs
 */
export function getContentAreas(slugs: string[]): ContentAreaFactoryData[] {
  return contentAreas.filter((area) => slugs.includes(area.slug));
}

// =========================================================
// Test Scenario Builders
// =========================================================

/**
 * Build a complete test scenario with user, podcast, and episodes
 */
export function buildPodcastScenario(options: {
  userOptions?: UserFactoryOptions;
  podcastOptions?: PodcastFactoryOptions;
  episodeCount?: number;
}): {
  user: UserFactoryData;
  podcast: PodcastFactoryData;
  episodes: EpisodeFactoryData[];
} {
  return {
    user: createUser(options.userOptions),
    podcast: createPodcast(options.podcastOptions),
    episodes: createEpisodeSeries(options.episodeCount || 3),
  };
}

/**
 * Build a pro user scenario with subscriptions
 */
export function buildProUserScenario(): {
  user: UserFactoryData;
  podcasts: PodcastFactoryData[];
} {
  return {
    user: createUser({ tier: 'pro' }),
    podcasts: [
      createThemedPodcast('tech'),
      createThemedPodcast('business'),
      createThemedPodcast('science'),
    ],
  };
}

/**
 * Reset the factory counters (for test isolation)
 */
export function resetFactories(): void {
  counter = 0;
}
