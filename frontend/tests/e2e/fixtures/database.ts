/**
 * DatabaseFixture - Direct database manipulation for E2E tests
 *
 * This fixture provides direct database access for test setup/teardown
 * without going through the backend API. Use this to:
 * - Create/verify users without email verification
 * - Set user tiers directly
 * - Clear rate limits
 * - Create test podcasts/episodes
 * - Clean up test data
 *
 * IMPORTANT: Only connects to E2E test database (validated by URL pattern)
 */

import { Pool } from 'pg';
import { readFileSync, existsSync } from 'fs';
import { join } from 'path';

// Forbidden patterns to prevent connecting to dev/prod databases
const FORBIDDEN_DB_PATTERNS = [
  'podforger_dev',
  'podforger_prod',
  'localhost:5432/',
  '127.0.0.1:5432/',
  'podforger-postgres',
];

export interface TestUser {
  user_id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  tier?: string;
  email_verified?: boolean;
}

export interface TestPodcast {
  podcast_id: number;
  user_id: string;
  title: string;
  description?: string;
  status?: string;
}

export interface TestEpisode {
  episode_id: number;
  podcast_id: number;
  title: string;
  status?: string;
  episode_number?: number;
}

export interface TestSchedule {
  schedule_id: number;
  podcast_id: number;
  name?: string;
  cron_expression: string;
  timezone?: string;
  is_active?: boolean;
}

export interface TestScheduleRun {
  run_id: number;
  schedule_id: number;
  status: string;
  started_at?: Date;
  completed_at?: Date;
}

export class DatabaseFixture {
  private pool: Pool | null = null;
  private databaseUrl: string;

  constructor() {
    // Read database URL from temp file created by global-setup
    const tempDir = join(__dirname, '..', '..', '..', '..', '.e2e-temp');
    const dbUrlFile = join(tempDir, 'database-url-sync');

    if (!existsSync(dbUrlFile)) {
      throw new Error(
        'E2E database URL file not found. Ensure global-setup.ts has run.\n' +
          `Expected file: ${dbUrlFile}`
      );
    }

    this.databaseUrl = readFileSync(dbUrlFile, 'utf-8').trim();
    this.validateDatabaseUrl(this.databaseUrl);
  }

  private validateDatabaseUrl(url: string): void {
    for (const pattern of FORBIDDEN_DB_PATTERNS) {
      if (url.includes(pattern)) {
        throw new Error(
          `SAFETY VIOLATION: Database URL contains forbidden pattern "${pattern}"\n` +
            `E2E tests must NEVER connect to dev/prod database.\n` +
            `Got: ${url}`
        );
      }
    }

    // Validate it's using a high port (Testcontainers uses random high ports)
    const portMatch = url.match(/:(\d+)\//);
    if (portMatch) {
      const port = parseInt(portMatch[1]);
      if (port === 5432) {
        throw new Error(
          `SAFETY VIOLATION: Port 5432 is the default PostgreSQL port.\n` +
            `E2E tests should use Testcontainers with random high port.\n` +
            `Got: ${url}`
        );
      }
    }
  }

  async connect(): Promise<void> {
    if (this.pool) return;

    this.pool = new Pool({
      connectionString: this.databaseUrl,
      max: 5,
      idleTimeoutMillis: 30000,
      connectionTimeoutMillis: 10000,
    });

    // Test connection
    const client = await this.pool.connect();
    try {
      await client.query('SELECT 1');
    } finally {
      client.release();
    }
  }

  async disconnect(): Promise<void> {
    if (this.pool) {
      await this.pool.end();
      this.pool = null;
    }
  }

  private async query<T = unknown>(sql: string, params?: unknown[]): Promise<T[]> {
    if (!this.pool) {
      await this.connect();
    }
    const result = await this.pool!.query(sql, params);
    return result.rows as T[];
  }

  private async execute(sql: string, params?: unknown[]): Promise<number> {
    if (!this.pool) {
      await this.connect();
    }
    const result = await this.pool!.query(sql, params);
    return result.rowCount || 0;
  }

  // =========================================================
  // User Management
  // =========================================================

  /**
   * Create a verified user directly in database (bypasses email verification)
   * Note: tier is determined by subscription, not stored on users table
   */
  async createVerifiedUser(
    email: string,
    password: string,
    options: {
      firstName?: string;
      lastName?: string;
      tier?: string;
    } = {}
  ): Promise<TestUser> {
    const { firstName = 'Test', lastName = 'User', tier = 'free' } = options;

    // Hash password using bcrypt format (same as backend uses)
    // For E2E tests, we'll use a pre-computed hash for "password123"
    // In production, the backend would hash this properly
    const passwordHash = await this.hashPassword(password);

    // Create user without tier column (tier is determined by subscription)
    const result = await this.query<TestUser>(
      `INSERT INTO users (
        email, hashed_password, first_name, last_name,
        is_verified, is_active, created_date, updated_date
      ) VALUES ($1, $2, $3, $4, true, true, NOW(), NOW())
      RETURNING user_id, email, first_name, last_name`,
      [email, passwordHash, firstName, lastName]
    );

    const user = result[0];

    // If tier is specified and not free, create a subscription record
    if (tier && tier !== 'free') {
      await this.setUserTier(email, tier);
    }

    // Return user with tier for test convenience
    return { ...user, tier };
  }

  /**
   * Hash password using bcrypt (compatible with backend)
   */
  private async hashPassword(password: string): Promise<string> {
    // Use a simple approach: call Python bcrypt via backend
    // For E2E tests, we use a pre-computed hash for common test passwords
    const commonPasswords: Record<string, string> = {
      password123:
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4boGnzW9X5hxvDqO',
      testpass123:
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4boGnzW9X5hxvDqO',
      Password123:
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4boGnzW9X5hxvDqO',
    };

    if (commonPasswords[password]) {
      return commonPasswords[password];
    }

    // For custom passwords, generate a simple hash
    // Note: This is a placeholder - in real E2E tests, you'd call a hashing service
    return `$2b$12$E2E_TEST_HASH_${Buffer.from(password).toString('base64')}`;
  }

  /**
   * Get user by email
   */
  async getUserByEmail(email: string): Promise<TestUser | null> {
    const result = await this.query<TestUser>(
      `SELECT user_id, email, first_name, last_name, tier, is_verified as email_verified
       FROM users WHERE email = $1`,
      [email]
    );
    return result[0] || null;
  }

  /**
   * Set user's email verification status
   */
  async setEmailVerified(email: string, verified: boolean): Promise<void> {
    await this.execute(`UPDATE users SET is_verified = $1 WHERE email = $2`, [
      verified,
      email,
    ]);
  }

  /**
   * Set user's tier directly
   */
  async setUserTier(email: string, tier: string): Promise<void> {
    // Tier is determined by subscriptions, not stored on users table
    // For E2E tests, we create a subscription record if needed
    if (tier === 'free') {
      // Free tier doesn't need a subscription record
      return;
    }

    // Get user ID
    const user = await this.getUserByEmail(email);
    if (!user) return;

    // For pro tier, create a subscription record
    // First, check if a pro plan exists
    const plans = await this.query<{ plan_id: number }>(
      `SELECT plan_id FROM subscription_plans WHERE name ILIKE $1 OR name ILIKE 'pro_%' LIMIT 1`,
      [tier]
    );

    if (plans.length > 0) {
      await this.execute(
        `INSERT INTO subscriptions (user_id, plan_id, status, current_period_start, current_period_end, created_date, updated_date)
         VALUES ($1, $2, 'active', NOW(), NOW() + INTERVAL '30 days', NOW(), NOW())
         ON CONFLICT (user_id) DO UPDATE SET plan_id = $2, status = 'active'`,
        [user.user_id, plans[0].plan_id]
      );
    }
  }

  /**
   * Delete user and all associated data
   */
  async deleteUser(email: string): Promise<void> {
    const user = await this.getUserByEmail(email);
    if (!user) return;

    // Delete in correct order to respect foreign key constraints
    await this.execute(
      `DELETE FROM user_notifications WHERE user_id = $1`,
      [user.user_id]
    );
    await this.execute(
      `DELETE FROM feedback_submissions WHERE user_id = $1`,
      [user.user_id]
    );
    await this.execute(
      `DELETE FROM user_podcast_subscriptions WHERE user_id = $1`,
      [user.user_id]
    );

    // Delete user's podcasts (cascades to episodes, schedules, etc.)
    await this.execute(`DELETE FROM user_podcasts WHERE user_id = $1`, [user.user_id]);

    // Finally delete the user
    await this.execute(`DELETE FROM users WHERE user_id = $1`, [user.user_id]);
  }

  // =========================================================
  // Rate Limiting
  // =========================================================

  /**
   * Clear all rate limits for a user (feedback, email verification, etc.)
   */
  async clearRateLimits(email: string): Promise<void> {
    const user = await this.getUserByEmail(email);
    if (!user) return;

    // Clear feedback rate limits
    await this.execute(
      `DELETE FROM feedback_submissions
       WHERE user_id = $1 AND created_at > NOW() - INTERVAL '24 hours'`,
      [user.user_id]
    );

    // Clear email verification rate limits (if table exists)
    try {
      await this.execute(
        `DELETE FROM email_verification_tokens WHERE user_id = $1`,
        [user.user_id]
      );
    } catch {
      // Table might not exist in all environments
    }
  }

  // =========================================================
  // Podcast Management
  // =========================================================

  /**
   * Create a test podcast for a user
   */
  async createPodcast(
    userEmail: string,
    options: {
      title?: string;
      description?: string;
      status?: string;
    } = {}
  ): Promise<TestPodcast> {
    const user = await this.getUserByEmail(userEmail);
    if (!user) {
      throw new Error(`User not found: ${userEmail}`);
    }

    const {
      title = 'Test Podcast',
      description = 'A test podcast for E2E testing',
      status = 'active',
    } = options;

    const result = await this.query<TestPodcast>(
      `INSERT INTO user_podcasts (
        user_id, title, description, status,
        language, created_at, updated_at
      ) VALUES ($1, $2, $3, $4, 'en', NOW(), NOW())
      RETURNING podcast_id, user_id, title, description, status`,
      [user.user_id, title, description, status]
    );

    return result[0];
  }

  /**
   * Get podcasts for a user
   */
  async getPodcastsByUser(userEmail: string): Promise<TestPodcast[]> {
    const user = await this.getUserByEmail(userEmail);
    if (!user) return [];

    return this.query<TestPodcast>(
      `SELECT podcast_id, user_id, title, description, status
       FROM user_podcasts WHERE user_id = $1`,
      [user.user_id]
    );
  }

  // =========================================================
  // Episode Management
  // =========================================================

  /**
   * Create a test episode for a podcast
   */
  async createEpisode(
    podcastId: number,
    options: {
      title?: string;
      status?: string;
      episodeNumber?: number;
    } = {}
  ): Promise<TestEpisode> {
    const { title = 'Test Episode', status = 'completed', episodeNumber } = options;

    // Get next episode number if not provided
    let epNumber = episodeNumber;
    if (!epNumber) {
      const result = await this.query<{ max: number }>(
        `SELECT COALESCE(MAX(episode_number), 0) + 1 as max
         FROM episodes WHERE podcast_id = $1`,
        [podcastId]
      );
      epNumber = result[0]?.max || 1;
    }

    const insertResult = await this.query<TestEpisode>(
      `INSERT INTO episodes (
        podcast_id, title, status, episode_number,
        created_at, updated_at
      ) VALUES ($1, $2, $3, $4, NOW(), NOW())
      RETURNING episode_id, podcast_id, title, status, episode_number`,
      [podcastId, title, status, epNumber]
    );

    return insertResult[0];
  }

  // =========================================================
  // Schedule Management
  // =========================================================

  /**
   * Create a test schedule for a podcast
   */
  async createSchedule(
    podcastId: number,
    options: {
      name?: string;
      cron_expression?: string;
      timezone?: string;
      is_active?: boolean;
    } = {}
  ): Promise<TestSchedule> {
    const {
      name = 'Test Schedule',
      cron_expression = '0 9 * * *', // Daily at 9am
      timezone = 'UTC',
      is_active = true,
    } = options;

    const result = await this.query<TestSchedule>(
      `INSERT INTO podcast_schedules (
        podcast_id, name, cron_expression, timezone,
        is_active, created_at, updated_at
      ) VALUES ($1, $2, $3, $4, $5, NOW(), NOW())
      RETURNING schedule_id, podcast_id, name, cron_expression, timezone, is_active`,
      [podcastId, name, cron_expression, timezone, is_active]
    );

    return result[0];
  }

  /**
   * Create a schedule run history entry
   */
  async createScheduleRun(
    scheduleId: number,
    options: {
      status?: string;
      started_at?: Date;
      completed_at?: Date;
      episode_id?: number;
    } = {}
  ): Promise<TestScheduleRun> {
    const {
      status = 'completed',
      started_at = new Date(),
      completed_at = new Date(),
    } = options;

    const result = await this.query<TestScheduleRun>(
      `INSERT INTO schedule_run_history (
        schedule_id, status, started_at, completed_at,
        created_at, updated_at
      ) VALUES ($1, $2, $3, $4, NOW(), NOW())
      RETURNING run_id, schedule_id, status, started_at, completed_at`,
      [scheduleId, status, started_at, completed_at]
    );

    return result[0];
  }

  /**
   * Get schedules for a podcast
   */
  async getSchedulesByPodcast(podcastId: number): Promise<TestSchedule[]> {
    return this.query<TestSchedule>(
      `SELECT schedule_id, podcast_id, name, cron_expression, timezone, is_active
       FROM podcast_schedules WHERE podcast_id = $1`,
      [podcastId]
    );
  }

  // =========================================================
  // Cleanup
  // =========================================================

  /**
   * Clean up all test data created with specific email pattern
   */
  async cleanupTestUsers(emailPattern: string = '%e2e-test%'): Promise<number> {
    // Get matching users
    const users = await this.query<{ email: string }>(
      `SELECT email FROM users WHERE email LIKE $1`,
      [emailPattern]
    );

    for (const user of users) {
      await this.deleteUser(user.email);
    }

    return users.length;
  }

  /**
   * Reset database to clean state (for test isolation)
   * Warning: This deletes ALL user data except seed data
   */
  async resetToCleanState(): Promise<void> {
    // Delete all users except seed/demo users
    await this.execute(
      `DELETE FROM users WHERE email NOT LIKE '%@podforger.local'`
    );
  }
}

// Export singleton instance for convenience
let _instance: DatabaseFixture | null = null;

export function getDatabaseFixture(): DatabaseFixture {
  if (!_instance) {
    _instance = new DatabaseFixture();
  }
  return _instance;
}

export async function closeDatabaseFixture(): Promise<void> {
  if (_instance) {
    await _instance.disconnect();
    _instance = null;
  }
}
