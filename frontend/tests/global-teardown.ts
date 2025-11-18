/**
 * Global teardown for Playwright E2E tests
 * Runs once after all tests
 */
export default async function globalTeardown() {
  console.log('🧹 Starting global test teardown...');

  // You can add global teardown tasks here:
  // - Clean up test database
  // - Remove test files
  // - etc.

  console.log('✅ Global test teardown complete');
}
