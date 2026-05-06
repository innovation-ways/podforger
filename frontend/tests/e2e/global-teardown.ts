/**
 * PodForger E2E Test Global Teardown
 *
 * This file cleans up the E2E test environment:
 * 1. Stops the E2E Docker stack (frontend + backend)
 * 2. Removes the Testcontainers PostgreSQL container
 * 3. Cleans up temporary files
 *
 * IMPORTANT: This runs after ALL tests complete, not after each test.
 */

import { FullConfig } from '@playwright/test';
import { execSync } from 'child_process';
import { existsSync, readFileSync, rmSync } from 'fs';
import { join } from 'path';

// Detect shell for cross-platform compatibility
const isWindows = process.platform === 'win32';
const shellOptions = isWindows ? { shell: true as const } : { shell: '/bin/bash' as const };

export default async function globalTeardown(config: FullConfig) {
  console.log('\n' + '='.repeat(60));
  console.log('🧹 PodForger E2E Global Teardown Starting...');
  console.log('='.repeat(60) + '\n');

  const projectRoot = join(__dirname, '..', '..', '..');
  const tempDir = join(projectRoot, '.e2e-temp');

  let errors: string[] = [];

  // ================================================================
  // Step 1: Stop E2E Docker stack
  // ================================================================
  console.log('📦 Step 1: Stopping E2E Docker stack...');
  try {
    // Use dummy DATABASE_URL to allow docker-compose to parse the file
    execSync(
      `E2E_DATABASE_URL="postgresql://dummy:dummy@dummy:5432/dummy" ` +
      `docker-compose -f docker-compose.e2e.yml -p podforger-e2e down -v --remove-orphans`,
      { stdio: 'inherit', cwd: projectRoot, ...shellOptions }
    );
    console.log('✅ Docker stack stopped!');
  } catch (error) {
    const msg = `Failed to stop Docker stack: ${error}`;
    console.error(`⚠️ ${msg}`);
    errors.push(msg);
  }

  // ================================================================
  // Step 2: Remove PostgreSQL container
  // ================================================================
  console.log('\n📦 Step 2: Removing PostgreSQL container...');
  const containerIdFile = join(tempDir, 'postgres-container-id');

  if (existsSync(containerIdFile)) {
    try {
      const containerId = readFileSync(containerIdFile, 'utf-8').trim();
      console.log(`   Container ID: ${containerId}`);

      // Stop container if running
      try {
        execSync(`docker stop ${containerId}`, { stdio: 'pipe', timeout: 30000 });
        console.log('   ✓ Container stopped');
      } catch {
        // Container might already be stopped
      }

      // Remove container
      try {
        execSync(`docker rm -f ${containerId}`, { stdio: 'pipe', timeout: 30000 });
        console.log('   ✓ Container removed');
      } catch {
        // Container might already be removed
      }

      console.log('✅ PostgreSQL container cleaned up!');
    } catch (error) {
      const msg = `Failed to clean up PostgreSQL container: ${error}`;
      console.error(`⚠️ ${msg}`);
      errors.push(msg);
    }
  } else {
    console.log('   No container ID file found - skipping');
  }

  // ================================================================
  // Step 3: Clean up any orphaned E2E containers
  // ================================================================
  console.log('\n📦 Step 3: Cleaning up orphaned E2E containers...');
  try {
    // Find and remove any containers with e2e in their name
    const orphanedContainers = execSync(
      `docker ps -a --filter "name=podforger-e2e" --format "{{.ID}}"`,
      { encoding: 'utf-8' }
    ).trim();

    if (orphanedContainers) {
      const containerIds = orphanedContainers.split('\n').filter(Boolean);
      console.log(`   Found ${containerIds.length} orphaned container(s)`);

      for (const id of containerIds) {
        try {
          execSync(`docker rm -f ${id}`, { stdio: 'pipe', timeout: 30000 });
          console.log(`   ✓ Removed container ${id.substring(0, 12)}`);
        } catch {
          // Ignore errors for individual containers
        }
      }
    } else {
      console.log('   No orphaned containers found');
    }
    console.log('✅ Orphan cleanup complete!');
  } catch (error) {
    // Non-fatal - just log and continue
    console.log('   Could not check for orphaned containers');
  }

  // ================================================================
  // Step 4: Clean up E2E network if exists
  // ================================================================
  console.log('\n📦 Step 4: Cleaning up E2E network...');
  try {
    execSync(`docker network rm podforger-e2e-network 2>/dev/null || true`, {
      stdio: 'pipe',
    });
    console.log('✅ Network cleanup complete!');
  } catch {
    // Network might not exist or might be in use
    console.log('   Network already removed or in use');
  }

  // ================================================================
  // Step 5: Clean up temporary files
  // ================================================================
  console.log('\n📦 Step 5: Cleaning up temporary files...');
  if (existsSync(tempDir)) {
    try {
      rmSync(tempDir, { recursive: true, force: true });
      console.log(`✅ Removed ${tempDir}`);
    } catch (error) {
      const msg = `Failed to remove temp directory: ${error}`;
      console.error(`⚠️ ${msg}`);
      errors.push(msg);
    }
  } else {
    console.log('   No temp directory to clean up');
  }

  // ================================================================
  // Summary
  // ================================================================
  console.log('\n' + '='.repeat(60));
  if (errors.length === 0) {
    console.log('✅ E2E Global Teardown Complete!');
  } else {
    console.log('⚠️ E2E Global Teardown Complete with warnings:');
    errors.forEach((err, i) => console.log(`   ${i + 1}. ${err}`));
  }
  console.log('='.repeat(60) + '\n');
}
