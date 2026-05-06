/**
 * DatabaseFixture - DEV MODE
 *
 * This fixture provides database access for tests running against the dev stack.
 * All test data is prefixed with 'e2e-dev-' for easy identification and cleanup.
 *
 * IMPORTANT: This is for DEV MODE ONLY. For isolated E2E tests, use the
 * regular database.ts fixture with Testcontainers.
 */

import { Pool } from 'pg';

// Prefix for all dev-mode test data
const DEV_TEST_PREFIX = 'e2e-dev-';

export interface TestUser {
  user_id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  tier?: string;
  email_verified?: boolean;
}

export class DevDatabaseFixture {
  private pool: Pool | null = null;

  constructor() {
    // Connect to dev database
    this.pool = new Pool({
      host: 'localhost',
      port: 5432,
      user: 'podforger',
      password: 'podforger',
      database: 'podforger',
      max: 5,
      idleTimeoutMillis: 30000,
      connectionTimeoutMillis: 10000,
    });
  }

  async connect(): Promise<void> {
    // Test connection
    const client = await this.pool!.connect();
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
    const result = await this.pool!.query(sql, params);
    return result.rows as T[];
  }

  private async execute(sql: string, params?: unknown[]): Promise<number> {
    const result = await this.pool!.query(sql, params);
    return result.rowCount || 0;
  }

  /**
   * Create a verified user in dev database (prefixed for cleanup)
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

    // Ensure email has dev prefix for cleanup
    const devEmail = email.startsWith(DEV_TEST_PREFIX) ? email : `${DEV_TEST_PREFIX}${email}`;

    // Pre-computed bcrypt hash for 'password123'
    const passwordHash = '$2b$12$BKZIe3P3JI1EMkW8uGNROOnuG53zDLjXawpmYI/JKNMUJiOP7r.5e';

    // Check if user already exists
    const existing = await this.query<TestUser>(
      `SELECT user_id, email, first_name, last_name FROM users WHERE email = $1`,
      [devEmail]
    );

    if (existing.length > 0) {
      return { ...existing[0], tier };
    }

    // Create user
    const result = await this.query<TestUser>(
      `INSERT INTO users (
        email, hashed_password, first_name, last_name,
        is_verified, is_active, created_date, updated_date
      ) VALUES ($1, $2, $3, $4, true, true, NOW(), NOW())
      RETURNING user_id, email, first_name, last_name`,
      [devEmail, passwordHash, firstName, lastName]
    );

    return { ...result[0], tier };
  }

  /**
   * Get user by email
   */
  async getUserByEmail(email: string): Promise<TestUser | null> {
    const devEmail = email.startsWith(DEV_TEST_PREFIX) ? email : `${DEV_TEST_PREFIX}${email}`;
    const result = await this.query<TestUser>(
      `SELECT user_id, email, first_name, last_name FROM users WHERE email = $1`,
      [devEmail]
    );
    return result[0] || null;
  }

  /**
   * Delete a dev test user
   */
  async deleteUser(email: string): Promise<void> {
    const devEmail = email.startsWith(DEV_TEST_PREFIX) ? email : `${DEV_TEST_PREFIX}${email}`;
    const user = await this.getUserByEmail(devEmail);
    if (!user) return;

    // Delete in correct order
    await this.execute(`DELETE FROM user_notifications WHERE user_id = $1`, [user.user_id]);
    await this.execute(`DELETE FROM feedback_submissions WHERE user_id = $1`, [user.user_id]);
    await this.execute(`DELETE FROM user_podcast_subscriptions WHERE user_id = $1`, [user.user_id]);
    await this.execute(`DELETE FROM user_podcasts WHERE user_id = $1`, [user.user_id]);
    await this.execute(`DELETE FROM users WHERE user_id = $1`, [user.user_id]);
  }

  /**
   * Clean up ALL dev test data (users with DEV_TEST_PREFIX)
   */
  async cleanupDevTestData(): Promise<number> {
    const users = await this.query<{ email: string }>(
      `SELECT email FROM users WHERE email LIKE $1`,
      [`${DEV_TEST_PREFIX}%`]
    );

    for (const user of users) {
      await this.deleteUser(user.email);
    }

    return users.length;
  }
}

// Singleton
let _devInstance: DevDatabaseFixture | null = null;

export function getDevDatabaseFixture(): DevDatabaseFixture {
  if (!_devInstance) {
    _devInstance = new DevDatabaseFixture();
  }
  return _devInstance;
}

export async function closeDevDatabaseFixture(): Promise<void> {
  if (_devInstance) {
    await _devInstance.disconnect();
    _devInstance = null;
  }
}

export { DEV_TEST_PREFIX };
