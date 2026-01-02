/**
 * PodForger E2E Test Global Setup
 *
 * This file manages the complete E2E test environment lifecycle:
 * 1. Starts Testcontainers PostgreSQL (isolated from dev/prod)
 * 2. Runs Alembic migrations
 * 3. Seeds test data
 * 4. Starts the E2E Docker stack (frontend + backend)
 * 5. Waits for services to be healthy
 *
 * CRITICAL SAFETY: The database URL is validated to prevent
 * any connection to dev/prod databases.
 */

import { FullConfig } from '@playwright/test';
import { execSync, spawn, ChildProcess } from 'child_process';
import { writeFileSync, existsSync, mkdirSync, readFileSync } from 'fs';
import { join } from 'path';

// Store process references for cleanup
let dockerProcess: ChildProcess | null = null;

// Detect shell for cross-platform compatibility
const isWindows = process.platform === 'win32';
const shellOptions = isWindows ? { shell: true } : { shell: '/bin/bash' };

// ============================================================
// CRITICAL: Database URL Safety Validation
// ============================================================
const FORBIDDEN_DB_PATTERNS = [
  'podforger_dev',       // Dev database
  'podforger_prod',      // Production database
  'localhost:5432/',     // Default dev PostgreSQL port
  '127.0.0.1:5432/',     // Default dev PostgreSQL port
  'podforger-postgres',  // Dev container name
  'podforger:5432',      // Dev compose service
];

function validateDatabaseUrl(url: string): void {
  console.log('🔒 Validating database URL for safety...');

  for (const pattern of FORBIDDEN_DB_PATTERNS) {
    if (url.includes(pattern)) {
      throw new Error(
        `\n🚨 SAFETY VIOLATION: Database URL contains forbidden pattern "${pattern}"\n` +
        `E2E tests must NEVER connect to dev/prod database.\n` +
        `Expected: Testcontainers PostgreSQL with random port\n` +
        `Got: ${url}\n`
      );
    }
  }

  // Testcontainers uses random high ports (32768+)
  const portMatch = url.match(/:(\d+)\//);
  if (portMatch) {
    const port = parseInt(portMatch[1]);
    if (port === 5432) {
      throw new Error(
        `\n🚨 SAFETY VIOLATION: Port 5432 is the default PostgreSQL port.\n` +
        `E2E tests should use Testcontainers with random high port.\n` +
        `Got: ${url}\n`
      );
    }
    console.log(`✅ Database port ${port} is safe (not default 5432)`);
  }

  console.log('✅ Database URL validated - safe for E2E testing');
}

async function waitForHealthy(url: string, name: string, timeout: number): Promise<void> {
  console.log(`⏳ Waiting for ${name} to be healthy at ${url}...`);
  const start = Date.now();

  while (Date.now() - start < timeout) {
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 5000);

      const response = await fetch(url, { signal: controller.signal });
      clearTimeout(timeoutId);

      if (response.ok) {
        console.log(`✅ ${name} is healthy!`);
        return;
      }
    } catch {
      // Service not ready yet
    }
    await new Promise(resolve => setTimeout(resolve, 2000));
  }

  throw new Error(`❌ ${name} at ${url} not healthy after ${timeout}ms`);
}

export default async function globalSetup(config: FullConfig) {
  console.log('\n' + '='.repeat(60));
  console.log('🚀 PodForger E2E Global Setup Starting...');
  console.log('='.repeat(60) + '\n');

  const projectRoot = join(__dirname, '..', '..', '..');
  const backendDir = join(projectRoot, 'backend');

  // Ensure temp directory exists
  const tempDir = join(projectRoot, '.e2e-temp');
  if (!existsSync(tempDir)) {
    mkdirSync(tempDir, { recursive: true });
  }

  try {
    // ================================================================
    // Step 1: Start Testcontainers PostgreSQL
    // ================================================================
    console.log('\n📦 Step 1: Starting PostgreSQL container via Testcontainers...');

    // We'll use a simple approach: start postgres container directly
    // This is simpler than using testcontainers npm package
    const containerName = `podforger-e2e-postgres-${Date.now()}`;
    const dbPassword = 'e2e_test_password';
    const dbName = 'podforger_e2e';
    const dbUser = 'podforger_e2e';

    // Start PostgreSQL container with random port
    execSync(
      `docker run -d --name ${containerName} ` +
      `-e POSTGRES_USER=${dbUser} ` +
      `-e POSTGRES_PASSWORD=${dbPassword} ` +
      `-e POSTGRES_DB=${dbName} ` +
      `-p 0:5432 ` +  // Random port mapping
      `--health-cmd="pg_isready -U ${dbUser} -d ${dbName}" ` +
      `--health-interval=2s ` +
      `--health-timeout=5s ` +
      `--health-retries=10 ` +
      `postgres:15-alpine`,
      { stdio: 'inherit' }
    );

    // Get the mapped port
    const portOutput = execSync(
      `docker port ${containerName} 5432`,
      { encoding: 'utf-8' }
    ).trim();
    // Extract just the port number (handle "0.0.0.0:32791" or ":::32791")
    const portMatch = portOutput.match(/:(\d+)/);
    if (!portMatch) {
      throw new Error(`Failed to extract port from: ${portOutput}`);
    }
    const mappedPort = portMatch[1];
    console.log(`✅ PostgreSQL container started on port ${mappedPort}`);

    // Wait for PostgreSQL to be healthy
    console.log('⏳ Waiting for PostgreSQL to be ready...');
    let attempts = 0;
    const maxAttempts = 30;
    while (attempts < maxAttempts) {
      try {
        execSync(`docker exec ${containerName} pg_isready -U ${dbUser} -d ${dbName}`, {
          stdio: 'pipe',
        });
        break;
      } catch {
        attempts++;
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
    }

    if (attempts >= maxAttempts) {
      throw new Error('PostgreSQL container failed to become healthy');
    }
    console.log('✅ PostgreSQL is ready!');

    // Build the database URLs
    // For host operations (migrations, direct access): use localhost
    const hostDatabaseUrl = `postgresql+asyncpg://${dbUser}:${dbPassword}@localhost:${mappedPort}/${dbName}`;
    const hostSyncDatabaseUrl = `postgresql://${dbUser}:${dbPassword}@localhost:${mappedPort}/${dbName}`;

    // For Docker containers: use host.docker.internal to reach host machine
    const dockerDatabaseUrl = `postgresql+asyncpg://${dbUser}:${dbPassword}@host.docker.internal:${mappedPort}/${dbName}`;

    // Validate the database URL
    validateDatabaseUrl(hostDatabaseUrl);

    // Store container info for cleanup
    writeFileSync(join(tempDir, 'postgres-container-id'), containerName);
    writeFileSync(join(tempDir, 'database-url'), hostDatabaseUrl);
    writeFileSync(join(tempDir, 'database-url-sync'), hostSyncDatabaseUrl);
    writeFileSync(join(tempDir, 'docker-database-url'), dockerDatabaseUrl);

    // Set environment variables for subsequent steps
    process.env.E2E_DATABASE_URL = dockerDatabaseUrl; // Docker containers use this
    process.env.E2E_HOST_DATABASE_URL = hostDatabaseUrl; // Host processes use this
    process.env.E2E_POSTGRES_CONTAINER_ID = containerName;

    // ================================================================
    // Step 2: Run Alembic migrations
    // ================================================================
    console.log('\n🔄 Step 2: Running database migrations...');
    // Use the backend's virtual environment for alembic
    // Note: Migrations run on the host, so we use hostDatabaseUrl (localhost)
    const venvActivate = process.platform === 'win32'
      ? `${backendDir}\\.venv\\Scripts\\activate &&`
      : `source "${backendDir}/.venv/bin/activate" &&`;
    execSync(
      `cd "${backendDir}" && ${venvActivate} DATABASE_URL="${hostDatabaseUrl}" alembic upgrade head`,
      { stdio: 'inherit', ...shellOptions }
    );
    console.log('✅ Migrations complete!');

    // ================================================================
    // Step 3: Run E2E seed data
    // ================================================================
    console.log('\n🌱 Step 3: Seeding E2E test data...');
    try {
      // Seed runs on the host, so use hostDatabaseUrl (localhost)
      execSync(
        `cd "${backendDir}" && ${venvActivate} DATABASE_URL="${hostDatabaseUrl}" python -m app.seeds.e2e_seed`,
        { stdio: 'inherit', ...shellOptions }
      );
      console.log('✅ Seed data inserted!');
    } catch (error) {
      console.log('⚠️ E2E seed script not found or failed - using base migrations only');
      // Not fatal - the migrations should include base seed data
    }

    // ================================================================
    // Step 4: Start E2E Docker stack
    // ================================================================
    console.log('\n🐳 Step 4: Starting E2E Docker stack (frontend + backend)...');

    // Start the E2E stack WITHOUT rebuilding (much faster!)
    // Images should be pre-built via `make e2e-build` or will use existing images
    // This reduces startup time from ~4 minutes to ~10 seconds
    // Note: Docker containers use host.docker.internal to reach the host's PostgreSQL
    console.log('ℹ️  Using existing Docker images (run `make e2e-build` to rebuild)');
    execSync(
      `cd "${projectRoot}" && E2E_DATABASE_URL="${dockerDatabaseUrl}" ` +
      `docker-compose -f docker-compose.e2e.yml -p podforger-e2e up -d`,
      { stdio: 'inherit' }
    );
    console.log('✅ Docker stack started!');

    // ================================================================
    // Step 5: Wait for services to be healthy
    // ================================================================
    console.log('\n⏳ Step 5: Waiting for services to be healthy...');

    await waitForHealthy('http://localhost:8088/health', 'Backend', 120000);
    await waitForHealthy('http://localhost:3033', 'Frontend', 120000);

    console.log('\n' + '='.repeat(60));
    console.log('✅ E2E Global Setup Complete!');
    console.log('='.repeat(60));
    console.log(`
📍 E2E Test Environment:
   Frontend: http://localhost:3033
   Backend:  http://localhost:8088
   Database: PostgreSQL on port ${mappedPort} (Testcontainers)

🔒 Safety: Database URL validated - isolated from dev/prod
`);

  } catch (error) {
    console.error('\n❌ E2E Global Setup Failed:', error);

    // Attempt cleanup on failure
    console.log('🧹 Attempting cleanup after failure...');

    // Clean up E2E Docker stack (use dummy URL to allow docker-compose down)
    try {
      execSync(
        `E2E_DATABASE_URL="postgresql://dummy:dummy@dummy:5432/dummy" ` +
        `docker-compose -f docker-compose.e2e.yml -p podforger-e2e down -v --remove-orphans 2>/dev/null || true`,
        { stdio: 'pipe', cwd: projectRoot, ...shellOptions }
      );
    } catch {}

    // Clean up PostgreSQL container
    const containerIdFile = join(tempDir, 'postgres-container-id');
    if (existsSync(containerIdFile)) {
      try {
        const containerId = readFileSync(containerIdFile, 'utf-8').trim();
        execSync(`docker rm -f ${containerId} 2>/dev/null || true`, { stdio: 'pipe' });
      } catch {}
    }

    throw error;
  }
}
