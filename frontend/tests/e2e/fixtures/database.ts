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
  description_llm?: string | null;
  landing_page_eligible?: boolean;
}

export interface TestEpisode {
  episode_id: number;
  podcast_id: number;
  title: string;
  status?: string;
  episode_number?: number;
  description?: string;
  audio_duration_seconds?: number;
}

export interface TestSegment {
  segment_id: number;
  episode_id: number;
  segment_order: number;
  segment_type: string;
  script_text: string;
  audio_duration_seconds?: number;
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
  private isDevMode: boolean = false;

  constructor() {
    // Force dev mode via environment variable for reliable dev testing
    const forceDevMode = process.env.E2E_DEV_MODE === 'true';

    // Try to read database URL from temp file created by global-setup
    const tempDir = join(__dirname, '..', '..', '..', '..', '.e2e-temp');
    const dbUrlFile = join(tempDir, 'database-url-sync');

    if (!forceDevMode && existsSync(dbUrlFile)) {
      // E2E mode: use Testcontainers database
      this.databaseUrl = readFileSync(dbUrlFile, 'utf-8').trim();
      this.validateDatabaseUrl(this.databaseUrl);
      this.isDevMode = false;
    } else if (forceDevMode) {
      // Explicit dev mode: use dev database (set via E2E_DEV_MODE=true)
      console.warn(
        '⚠️ E2E_DEV_MODE=true: Using dev database for testing.\n' +
        '   This is for development only. Production E2E tests use Testcontainers.'
      );
      this.databaseUrl = 'postgresql://podforger:podforger_dev@localhost:5432/podforger';
      this.isDevMode = true;
    } else {
      // CRITICAL ERROR: E2E mode but no database URL file
      // This prevents accidental connection to dev/prod database
      throw new Error(
        '\n🚨 CRITICAL E2E SETUP ERROR 🚨\n\n' +
        'E2E database URL file not found: ' + dbUrlFile + '\n\n' +
        'This usually means:\n' +
        '1. global-setup.ts did not run (missing Testcontainers database)\n' +
        '2. The .e2e-temp directory was not created\n' +
        '3. Database setup failed during global setup\n\n' +
        'To fix:\n' +
        '- Run full E2E tests: make e2e (includes global-setup)\n' +
        '- For dev testing: npx playwright test --config playwright-dev.config.ts\n' +
        '- Check global-setup.ts logs for errors\n\n' +
        '🛡️ SAFETY: Refusing to fall back to dev database to protect your data.\n'
      );
    }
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
   * Check if running in dev mode (against dev database)
   */
  public isRunningInDevMode(): boolean {
    return this.isDevMode;
  }

  /**
   * Create a verified user directly in database (bypasses email verification)
   * Note: tier is determined by subscription, not stored on users table
   * In dev mode, emails are prefixed with 'e2e-dev-' for easy cleanup
   */
  async createVerifiedUser(
    email: string,
    password: string,
    options: {
      firstName?: string;
      lastName?: string;
      tier?: string;
      role?: 'user' | 'admin';
    } = {}
  ): Promise<TestUser> {
    const { firstName = 'Test', lastName = 'User', tier = 'free', role = 'user' } = options;

    // In dev mode, prefix email to identify test users for cleanup
    const effectiveEmail = this.isDevMode && !email.startsWith('e2e-dev-')
      ? `e2e-dev-${email}`
      : email;

    // Hash password using bcrypt format (same as backend uses)
    // For E2E tests, we'll use a pre-computed hash for "password123"
    // In production, the backend would hash this properly
    const passwordHash = await this.hashPassword(password);

    // Check if user already exists (in dev mode, reuse existing test users)
    if (this.isDevMode) {
      const existing = await this.getUserByEmail(effectiveEmail);
      if (existing) {
        // Update role if needed
        if (role === 'admin') {
          await this.execute(`UPDATE users SET role = 'admin' WHERE email = $1`, [effectiveEmail]);
        }
        return { ...existing, tier };
      }
    }

    // Create user with all required columns explicitly set
    // IMPORTANT: All settings-related columns must be explicitly set to avoid NULL comparison issues
    // This includes timezone, country, and preferred_language
    const result = await this.query<TestUser>(
      `INSERT INTO users (
        email, hashed_password, first_name, last_name, role,
        is_verified, is_active, timezone, country, preferred_language, created_date, updated_date
      ) VALUES ($1, $2, $3, $4, $5, true, true, 'UTC', NULL, 'en', NOW(), NOW())
      RETURNING user_id, email, first_name, last_name`,
      [effectiveEmail, passwordHash, firstName, lastName, role]
    );

    const user = result[0];

    // Create user_preferences record with default values
    // This is required for the settings page to work correctly
    // NOTE: Using 'dark' as default theme so tests can verify switching to light/system themes
    await this.execute(
      `INSERT INTO user_preferences (
        user_id, theme, timezone,
        email_on_episode_complete, email_on_episode_error,
        email_on_podcast_invite, email_weekly_digest, email_marketing,
        created_date, updated_date
      ) VALUES ($1, 'dark', 'UTC', true, true, true, false, false, NOW(), NOW())
      ON CONFLICT (user_id) DO NOTHING`,
      [user.user_id]
    );

    // If tier is specified and not free, create a subscription record
    if (tier && tier !== 'free') {
      await this.setUserTier(effectiveEmail, tier);
    }

    // Return user with tier for test convenience
    return { ...user, tier };
  }

  /**
   * Create an unverified user directly in database (email_verified = false)
   * Use this to test email verification banner and related features
   */
  async createUnverifiedUser(
    email: string,
    password: string,
    options: {
      firstName?: string;
      lastName?: string;
      tier?: string;
      role?: 'user' | 'admin';
    } = {}
  ): Promise<TestUser> {
    const { firstName = 'Test', lastName = 'User', tier = 'free', role = 'user' } = options;

    // In dev mode, prefix email to identify test users for cleanup
    const effectiveEmail = this.isDevMode && !email.startsWith('e2e-dev-')
      ? `e2e-dev-${email}`
      : email;

    // Hash password using bcrypt format (same as backend uses)
    const passwordHash = await this.hashPassword(password);

    // Check if user already exists (in dev mode, reuse existing test users)
    if (this.isDevMode) {
      const existing = await this.getUserByEmail(effectiveEmail);
      if (existing) {
        // Update to unverified and update role if needed
        await this.execute(`UPDATE users SET is_verified = false WHERE email = $1`, [effectiveEmail]);
        if (role === 'admin') {
          await this.execute(`UPDATE users SET role = 'admin' WHERE email = $1`, [effectiveEmail]);
        }
        return { ...existing, tier, email_verified: false };
      }
    }

    // Create user with is_verified = false
    const result = await this.query<TestUser>(
      `INSERT INTO users (
        email, hashed_password, first_name, last_name, role,
        is_verified, is_active, timezone, country, preferred_language, created_date, updated_date
      ) VALUES ($1, $2, $3, $4, $5, false, true, 'UTC', NULL, 'en', NOW(), NOW())
      RETURNING user_id, email, first_name, last_name`,
      [effectiveEmail, passwordHash, firstName, lastName, role]
    );

    const user = result[0];

    // Create user_preferences record with default values
    await this.execute(
      `INSERT INTO user_preferences (
        user_id, theme, timezone,
        email_on_episode_complete, email_on_episode_error,
        email_on_podcast_invite, email_weekly_digest, email_marketing,
        created_date, updated_date
      ) VALUES ($1, 'dark', 'UTC', true, true, true, false, false, NOW(), NOW())
      ON CONFLICT (user_id) DO NOTHING`,
      [user.user_id]
    );

    // If tier is specified and not free, create a subscription record
    if (tier && tier !== 'free') {
      await this.setUserTier(effectiveEmail, tier);
    }

    // Return user with tier and email_verified for test convenience
    return { ...user, tier, email_verified: false };
  }

  /**
   * Hash password using bcrypt (compatible with backend)
   */
  private async hashPassword(password: string): Promise<string> {
    // Pre-computed bcrypt hashes for common test passwords
    // These are verified to work with Python's bcrypt library used by backend
    const commonPasswords: Record<string, string> = {
      // Hash verified: bcrypt.checkpw(b'password123', hash) == True
      password123:
        '$2b$12$BKZIe3P3JI1EMkW8uGNROOnuG53zDLjXawpmYI/JKNMUJiOP7r.5e',
    };

    if (commonPasswords[password]) {
      return commonPasswords[password];
    }

    // For custom passwords, throw an error - all E2E tests should use pre-verified passwords
    throw new Error(
      `E2E Test Error: Password "${password}" is not in commonPasswords list. ` +
      `Add a pre-computed bcrypt hash for this password, or use "password123".`
    );
  }

  /**
   * Get user by email
   * Note: tier is determined by subscription, not stored on users table
   */
  async getUserByEmail(email: string): Promise<TestUser | null> {
    const result = await this.query<TestUser>(
      `SELECT user_id, email, first_name, last_name, is_verified as email_verified
       FROM users WHERE email = $1`,
      [email]
    );
    if (!result[0]) return null;

    // Determine tier from subscription (if any)
    const subscriptions = await this.query<{ plan_name: string }>(
      `SELECT sp.name as plan_name
       FROM subscriptions s
       JOIN subscription_plans sp ON s.plan_id = sp.plan_id
       WHERE s.user_id = $1 AND s.status = 'active'
       LIMIT 1`,
      [result[0].user_id]
    );

    const tier = subscriptions.length > 0 ? subscriptions[0].plan_name : 'free';
    return { ...result[0], tier };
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
        `INSERT INTO subscriptions (user_id, plan_id, status, tier, stripe_customer_id, current_period_start, current_period_end, created_at, updated_at)
         VALUES ($1, $2, 'active', $3, $4, NOW(), NOW() + INTERVAL '30 days', NOW(), NOW())
         ON CONFLICT (user_id) DO UPDATE SET
           plan_id = $2,
           tier = $3,
           status = 'active',
           current_period_start = NOW(),
           current_period_end = NOW() + INTERVAL '30 days',
           updated_at = NOW()`,
        [user.user_id, plans[0].plan_id, tier, `cus_test_${user.user_id}`]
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
   * Creates entry in podcasts table and links via user_podcasts junction table
   */
  async createPodcast(
    userEmail: string,
    options: {
      title?: string;
      description?: string;
      status?: string;
      description_llm?: string | null;
      landing_page_eligible?: boolean;
      is_public?: boolean;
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
      description_llm = null,
      landing_page_eligible = false,
      is_public = false,
    } = options;

    console.log(`[DB] Creating podcast for user: ${userEmail} (user_id: ${user.user_id})`);

    // Insert into podcasts table (main podcast data)
    const result = await this.query<TestPodcast>(
      `INSERT INTO podcasts (
        user_id, title, description, status,
        language_code, description_llm, landing_page_eligible, is_public,
        created_date, updated_at
      ) VALUES ($1, $2, $3, $4, 'en', $5, $6, $7, NOW(), NOW())
      RETURNING podcast_id, user_id, title, description, status, description_llm, landing_page_eligible`,
      [user.user_id, title, description, status, description_llm, landing_page_eligible, is_public]
    );

    const podcast = result[0];
    console.log(`[DB] Created podcast: podcast_id=${podcast.podcast_id}, user_id=${podcast.user_id}`);

    // Create user_podcasts junction entry
    await this.execute(
      `INSERT INTO user_podcasts (user_id, podcast_id, role, created_date)
       VALUES ($1, $2, 'owner', NOW())
       ON CONFLICT (user_id, podcast_id) DO NOTHING`,
      [user.user_id, podcast.podcast_id]
    );
    console.log(`[DB] Created user_podcasts junction: user_id=${user.user_id}, podcast_id=${podcast.podcast_id}`);

    // Verify the junction was created
    const junctionCheck = await this.query<{ count: string }>(
      `SELECT COUNT(*) as count FROM user_podcasts WHERE user_id = $1 AND podcast_id = $2`,
      [user.user_id, podcast.podcast_id]
    );
    console.log(`[DB] Junction verification: ${junctionCheck[0]?.count} entries found`);

    return podcast;
  }

  /**
   * Get podcasts for a user
   */
  async getPodcastsByUser(userEmail: string): Promise<TestPodcast[]> {
    const user = await this.getUserByEmail(userEmail);
    if (!user) return [];

    return this.query<TestPodcast>(
      `SELECT p.podcast_id, p.user_id, p.title, p.description, p.status
       FROM podcasts p
       JOIN user_podcasts up ON p.podcast_id = up.podcast_id
       WHERE up.user_id = $1`,
      [user.user_id]
    );
  }

  // =========================================================
  // Episode Management
  // =========================================================

  /**
   * Create a test episode for a podcast
   * Supports optional description, audioDurationSeconds for more realistic test data
   */
  async createEpisode(
    podcastId: number,
    options: {
      title?: string;
      status?: string;
      episodeNumber?: number;
      description?: string;
      audioDurationSeconds?: number;
      is_public?: boolean;
    } = {}
  ): Promise<TestEpisode> {
    const {
      title = 'Test Episode',
      status = 'completed',
      episodeNumber,
      description,
      audioDurationSeconds,
      is_public = false,
    } = options;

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
        podcast_id, title, status, episode_number, description, audio_duration_seconds,
        is_public, created_date, updated_at
      ) VALUES ($1, $2, $3, $4, $5, $6, $7, NOW(), NOW())
      RETURNING episode_id, podcast_id, title, status, episode_number, description, audio_duration_seconds`,
      [podcastId, title, status, epNumber, description || null, audioDurationSeconds || null, is_public]
    );

    return insertResult[0];
  }

  /**
   * Create test segments for an episode
   * Creates a basic set of segments (intro, topic, outro) for testing
   */
  async createTestSegments(
    episodeId: number,
    options: {
      count?: number;
      withAudioDuration?: boolean;
    } = {}
  ): Promise<TestSegment[]> {
    const { count = 3, withAudioDuration = true } = options;
    const segments: TestSegment[] = [];

    const segmentTypes = ['intro', 'topic', 'topic', 'outro'];
    const segmentCount = Math.min(count, segmentTypes.length);

    for (let i = 0; i < segmentCount; i++) {
      const segmentType = segmentTypes[i] || 'topic';
      const duration = withAudioDuration ? 30 + Math.floor(Math.random() * 60) : null;

      const result = await this.query<TestSegment>(
        `INSERT INTO episode_segments (
          episode_id, segment_order, segment_type, script_text, audio_duration_seconds,
          status, created_date
        ) VALUES ($1, $2, $3, $4, $5, 'completed', NOW())
        RETURNING segment_id, episode_id, segment_order, segment_type, script_text, audio_duration_seconds`,
        [episodeId, i + 1, segmentType, `Test script for ${segmentType} segment`, duration]
      );

      if (result[0]) {
        segments.push(result[0]);
      }
    }

    return segments;
  }

  // =========================================================
  // Schedule Management
  // =========================================================

  /**
   * Create a test schedule for a podcast
   * Sets next_run to a time in the near future for proper frontend detection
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

    // Calculate next_run time (1 hour from now for active schedules)
    // This ensures the frontend component recognizes the schedule as valid
    const nextRun = is_active ? new Date(Date.now() + 60 * 60 * 1000) : null;

    // Use the correct scheduled_tasks table with payload_template for podcast_id
    const result = await this.query<TestSchedule>(
      `INSERT INTO scheduled_tasks (
        task_type, payload_template, cron_expression, description,
        is_active, user_timezone, next_run, created_date, updated_date
      ) VALUES ($1, $2, $3, $4, $5, $6, $7, NOW(), NOW())
      RETURNING schedule_id, task_type, cron_expression, description as name, is_active, user_timezone as timezone`,
      [
        'scheduled_episode_creation',
        JSON.stringify({ podcast_id: podcastId, schedule_id: '{schedule_id}' }),
        cron_expression,
        name,
        is_active,
        timezone,
        nextRun,
      ]
    );

    // Add podcast_id to the returned object for convenience
    const schedule = result[0];
    return { ...schedule, podcast_id: podcastId };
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
    const results = await this.query<TestSchedule & { payload_template: object }>(
      `SELECT schedule_id, task_type, cron_expression, description as name, is_active, user_timezone as timezone, payload_template
       FROM scheduled_tasks
       WHERE task_type IN ('scheduled_episode_creation', 'episode_generation')
         AND payload_template->>'podcast_id' = $1`,
      [String(podcastId)]
    );

    // Add podcast_id to each result for convenience
    return results.map((s) => ({ ...s, podcast_id: podcastId }));
  }

  // =========================================================
  // Feedback Management
  // =========================================================

  /**
   * Create a test feedback submission
   */
  async createFeedbackSubmission(options: {
    email: string;
    feedbackType?: string;
    message?: string;
    subject?: string;
    status?: string;
    userId?: string;
    ipAddress?: string;
  }): Promise<{
    feedback_id: number;
    email: string;
    feedback_type: string;
    status: string;
    message: string;
  }> {
    const {
      email,
      feedbackType = 'feedback',
      message = 'Test feedback message for E2E testing',
      subject = 'Test Subject',
      status = 'new',
      userId = null,
      ipAddress = '127.0.0.1',
    } = options;

    const result = await this.query<{
      feedback_id: number;
      email: string;
      feedback_type: string;
      status: string;
      message: string;
    }>(
      `INSERT INTO feedback_submissions (
        user_id, feedback_type, email, subject, message, status,
        ip_address, created_date, updated_date
      ) VALUES ($1, $2, $3, $4, $5, $6, $7, NOW(), NOW())
      RETURNING feedback_id, email, feedback_type, status, message`,
      [userId, feedbackType, email, subject, message, status, ipAddress]
    );

    return result[0];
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
   * Clean up all dev mode test users (prefixed with 'e2e-dev-')
   */
  async cleanupDevModeUsers(): Promise<number> {
    return this.cleanupTestUsers('e2e-dev-%');
  }

  /**
   * Reset database to clean state (for test isolation)
   * Warning: This deletes ALL user data except seed data
   */
  async resetToCleanState(): Promise<void> {
    // Delete all users except seed/demo users
    await this.execute(
      `DELETE FROM users WHERE email NOT LIKE '%@podforger.example.com'`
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
